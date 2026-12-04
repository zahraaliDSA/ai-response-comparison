import json
import os
import sqlite3
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
from experiments import PRESETS, CATEGORIES, DIMENSIONS, demos, new_experiment, evaluate, position_counts
from models import MODELS, compare, MAX_OUTPUT, TEMPERATURE, PRICING_DATE
from storage import save, history

st.set_page_config(page_title='AI Response Comparison Tool', layout='wide', initial_sidebar_state='collapsed')
st.markdown(f'<style>{Path(__file__).with_name("style.css").read_text()}</style>', unsafe_allow_html=True)


def setting(name, default=''):
    if name in os.environ:
        return os.environ[name]
    try:
        return st.secrets.get(name, default)
    except (FileNotFoundError, KeyError):
        return default


def enabled(value):
    return str(value).lower() in ('true', '1', 'yes')


def model_name(model):
    return MODELS[model][0] if model in MODELS else model


def section(number, label):
    st.markdown(f'<div class="kicker">{number} / {label}</div>', unsafe_allow_html=True)


def metrics(response):
    seconds, tokens, cost = (response.get(k) for k in ('seconds', 'total_tokens', 'cost_usd'))
    a, b, c = st.columns(3)
    a.metric('Time', f'{seconds:.2f} s' if seconds is not None else 'N/A')
    b.metric('Tokens', f'{tokens:,}' if tokens is not None else 'N/A')
    c.metric('Est. USD', f'${cost:.6f}' if cost is not None else 'N/A')
    if response.get('input_tokens') is not None or response.get('output_tokens') is not None:
        st.caption(f"Input: {response.get('input_tokens')} | Output (incl. reasoning): {response.get('output_tokens')}")
    if response.get('finish_reason'):
        st.caption(f"Finish: {response['finish_reason']}")


def response_pair(record, reveal):
    for i, col in enumerate(st.columns(2)):
        r = record['responses'][i]
        side = 'AB'[i]
        with col.container(border=True):
            st.caption(f'RESPONSE {side}')
            if reveal:
                st.subheader(model_name(r['model']))
            else:
                st.subheader(f'Answer {side}')
            with st.container(height=320):
                st.markdown(r['text'], unsafe_allow_html=False)
            if reveal:
                metrics(r)
            else:
                st.caption('Hidden until you vote.')


def vote(record):
    section('03', 'Evaluation')
    st.subheader('Which answer do you prefer?')
    st.caption('Rate each answer from 1 to 5. Skip anything you\'re unsure about.')
    with st.form('vote_' + record['id']):
        choice = st.radio('Your preference', ['A', 'B', 'Tie', 'Neither'], horizontal=True, index=None)
        ratings = {}
        for side, col in zip('AB', st.columns(2)):
            with col:
                st.markdown(f'**Answer {side}**')
                ratings[side] = {}
                for dimension in DIMENSIONS:
                    ratings[side][dimension] = st.selectbox(dimension, [None, 1, 2, 3, 4, 5],
                        format_func=lambda x: 'Not assessed' if x is None else str(x), key=f'{record["id"]}_{side}_{dimension}')
        submitted = st.form_submit_button('Save vote and reveal models' if record['blind'] else 'Save vote', type='primary')
    if submitted:
        if choice is None:
            st.warning('Choose a preference first.')
        else:
            try:
                rated = evaluate(record, choice, ratings)
                save(rated)
                st.session_state.current = rated
                st.rerun()
            except sqlite3.Error:
                st.error('Could not save the evaluation. Please try again.')


def comparison():
    keys = {'gemini': setting('GEMINI_API_KEY'), 'groq': setting('GROQ_API_KEY')}
    live = enabled(setting('LIVE_ENABLED', False)) and any(keys.values())
    mode = st.radio('Mode', ['Demo', 'Live'], horizontal=True, index=0, help='Demo uses saved answers. No API key needed.')
    section('01', 'Prompt')
    if mode == 'Demo':
        st.caption('Demo mode: these answers were saved earlier.')
        cases = demos()
        case = st.selectbox('Choose an archived prompt', cases, format_func=lambda c: c['title'])
        st.text_area('What would you like to ask?', case['prompt'], disabled=True, height=110, key='demo_' + case['title'])
        st.caption('You can only use saved prompts here. Some metrics may be missing.')
        blind = st.toggle('Blind comparison', value=True, key='demo_blind')
        if st.button('Compare models', type='primary', key='demo_run'):
            st.session_state.current = new_experiment(case['prompt'], case['category'], case['responses'], blind, 'demo', case['source'], case.get('settings'))
    else:
        if not live:
            st.info('Live mode is off. See the README to set up free API keys, or try the demo.')
        st.caption('Your prompt is sent to the API providers. Saved comparisons are visible on this host. Avoid private information.')
        preset = st.selectbox('Preset prompts', ['Custom'] + list(PRESETS), key='preset')
        if st.session_state.get('last_preset') != preset:
            st.session_state.prompt = PRESETS.get(preset, '')
            st.session_state.last_preset = preset
        prompt = st.text_area('What would you like to ask?', key='prompt', height=125, max_chars=4000)
        category = st.selectbox('Task category', CATEGORIES, index=CATEGORIES.index(preset), key='category_' + preset)
        c1, c2 = st.columns(2)
        ids = list(MODELS)
        m1 = c1.selectbox('Model 1', ids, format_func=model_name)
        m2 = c2.selectbox('Model 2', ids, index=1, format_func=model_name)
        blind = st.toggle('Blind comparison', value=True, key='live_blind')
        st.caption(f'Output limit: {MAX_OUTPUT:,} tokens per model. Cost is an estimate at standard rates, not a charge.')
        confirmed = st.checkbox('I\'m using free API keys with billing turned off.')
        if st.button('Compare models', type='primary', disabled=not live or not confirmed, key='live_run'):
            if not prompt.strip() or m1 == m2:
                st.warning('Enter a prompt and choose two different models.')
            elif any(not keys.get(MODELS[m][1]) for m in (m1,m2)):
                st.warning('Missing an API key for one of the models.')
            else:
                st.session_state.current = None
                with st.spinner('Getting answers...'):
                    results, errors = compare(prompt, [m1, m2], keys)
                if errors:
                    for error in errors:
                        st.error(error)
                    st.caption('Nothing saved. Try again later or use the demo.')
                else:
                    st.session_state.current = new_experiment(prompt, category, results, blind, 'live', settings={'temperature': TEMPERATURE, 'max_output_tokens': MAX_OUTPUT, 'pricing_date': PRICING_DATE})
    record = st.session_state.get('current')
    if not record or record['mode'] != mode.lower():
        return
    section('02', 'Responses')
    st.caption(f"{record['mode'].upper()} · {record['category']} · {'Blind' if record['blind'] else 'Open'}")
    st.markdown('**Prompt used**')
    st.write(record['prompt'])
    reveal = not record['blind'] or record['preference'] is not None
    response_pair(record, reveal)
    if reveal:
        st.caption('Time includes the API request. Cost is estimated in USD. N/A means the data is missing.')
        if record.get('source'):
            st.caption(record['source'])
    if record['preference'] is None:
        vote(record)
    else:
        preference = record['preference']
        if preference in 'AB':
            preference = model_name(record['responses']['AB'.index(preference)]['model'])
        st.success(f"Saved. Preference: {preference}.")
        st.dataframe(pd.DataFrame(record['ratings']), use_container_width=True)
        st.download_button('Download this comparison', json.dumps(record, indent=2, ensure_ascii=False), 'comparison.json', 'application/json')


def previous():
    st.header('Previous comparisons')
    st.caption('Anyone using this app on the same host can see saved comparisons.')
    try:
        records = history()
    except sqlite3.Error:
        st.error('The database is unavailable.')
        return
    if not records:
        st.info('No saved comparisons yet.')
        return
    source = st.radio('Results to show', ['Live', 'Demo'], horizontal=True, key='history_source')
    records = [r for r in records if r['mode'] == source.lower()]
    if not records:
        st.caption(f'No saved {source.lower()} comparisons yet.')
        return
    for r in records:
        with st.expander(f"{r['created_at'][:10]} · {r['category']} · {r['prompt'][:65]}"):
            st.write(r['prompt'])
            st.caption(f"{r['mode']} · {'Blind' if r['blind'] else 'Open'} · Preference: {r['preference']}")
            response_pair(r, True)
            st.dataframe(pd.DataFrame(r['ratings']), use_container_width=True)
    st.download_button('Export these comparisons', json.dumps(records, indent=2, ensure_ascii=False), f'comparisons-{source.lower()}.json', 'application/json')


def findings():
    st.header('Results')
    st.caption('Based on saved votes, not verified answer accuracy.')
    try:
        records = history()
    except sqlite3.Error:
        st.error('The database is unavailable.')
        return
    kind = st.radio('Results to analyze', ['Live', 'Demo'], horizontal=True, key='find_source')
    blind_only = st.checkbox('Blind comparisons only', value=True)
    category = st.selectbox('Task category', ['All'] + CATEGORIES, key='find_category')
    records = [r for r in records if r['mode'] == kind.lower() and (r['blind'] or not blind_only) and (category == 'All' or r['category'] == category)]
    if not records:
        st.info('No comparisons match these filters.')
        return
    rows = []
    for r in records:
        for side, answer in zip('AB', r['responses']):
            rows.append({'Model': model_name(answer['model']), 'Preferred': int(r['preference'] == side),
                         'Tie': int(r['preference'] == 'Tie'), 'Neither': int(r['preference'] == 'Neither'),
                         'Seconds': answer.get('seconds'), 'Estimated USD': answer.get('cost_usd'),
                         **r['ratings'][side]})
    df = pd.DataFrame(rows)
    st.metric('Saved comparisons', len(records))
    st.subheader('Does answer order matter?')
    counts = position_counts(records)
    total = sum(counts.values())
    decisive = counts['A'] + counts['B']
    if not total:
        st.caption('No blind votes in this selection.')
    else:
        a, b = st.columns(2)
        a.metric('Answer A wins', f"{counts['A']}/{total}")
        b.metric('A share of A/B votes', f"{counts['A'] / decisive:.1%}" if decisive else 'N/A')
        positions = pd.DataFrame({'Vote': list(counts), 'Count': list(counts.values())})
        st.plotly_chart(px.bar(positions, x='Vote', y='Count', color_discrete_sequence=['#a9b9c9']), use_container_width=True)
        st.caption(f"{decisive} of {total} blind votes picked A or B. Ties and neither are left out of the A/B share. Around 50% is the reference if order has no effect. A small or uneven sample can vary by chance; this isn't proof of position bias.")
    summary = df.groupby('Model', as_index=False).agg(Appearances=('Preferred','size'), Preferences=('Preferred','sum'), Ties=('Tie','sum'), Neither=('Neither','sum'))
    summary['Preference share (%)'] = 100 * summary['Preferences'] / summary['Appearances']
    st.subheader('Preference by model')
    st.plotly_chart(px.bar(summary, x='Model', y='Preference share (%)', hover_data=['Appearances','Preferences','Ties','Neither'], range_y=[0,100], color_discrete_sequence=['#a9b9c9']), use_container_width=True)
    st.dataframe(summary, hide_index=True, use_container_width=True)
    st.caption('Wins / appearances (including ties and neither). Models may have faced different opponents.')
    st.subheader('Average ratings')
    rated = df.melt(id_vars='Model', value_vars=DIMENSIONS, var_name='Criterion', value_name='Rating').dropna(subset=['Rating'])
    if rated.empty:
        st.caption('No ratings yet.')
    else:
        agg = rated.groupby(['Model','Criterion'], as_index=False).agg(Mean=('Rating','mean'), Count=('Rating','size'))
        st.plotly_chart(px.bar(agg, x='Criterion', y='Mean', color='Model', barmode='group', hover_data=['Count'], range_y=[0,5], color_discrete_sequence=['#a9b9c9','#bfa789','#90aaa0']), use_container_width=True)
    st.subheader('Latency and estimated cost')
    measured = df.dropna(subset=['Seconds','Estimated USD'])
    if measured.empty:
        st.caption('No comparisons with both time and cost recorded.')
    else:
        st.plotly_chart(px.scatter(measured, x='Seconds', y='Estimated USD', color='Model', symbol='Preferred', hover_data=['Clarity','Relevance','Perceived accuracy']), use_container_width=True)
    st.caption('Repeated prompts and demo replays can skew these charts. Treat small samples with care.')


st.markdown('''<div class="project-header"><h1>AI Response Comparison Tool</h1></div>''', unsafe_allow_html=True)
st.caption('Put two AI answers side by side and vote for the one you prefer.')
page = st.radio('Navigation', ['Compare', 'Previous comparisons', 'Results'], horizontal=True, label_visibility='collapsed')
st.markdown('<div class="rule"></div>', unsafe_allow_html=True)
if page == 'Compare':
    comparison()
elif page == 'Previous comparisons':
    previous()
else:
    findings()
