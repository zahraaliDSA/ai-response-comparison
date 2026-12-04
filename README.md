# AI Response Comparison Tool

A small Streamlit app I built in January–February 2026 to compare answers from different AI models. I was curious whether the faster or more expensive response was always the one someone would actually prefer.

You give two models the same prompt, read their answers side by side, and vote for A, B, a tie, or neither. With blind comparison turned on, you don't see the model names, response times, or token costs until after voting. You can also give each answer optional ratings for clarity, relevance, and perceived accuracy.

The app uses Python, Streamlit, SQLite, pandas, and Plotly. There's a saved example you can try without API keys, plus a live mode if you want to run your own prompts.

## Run it locally

Use Python 3.11 or 3.12. From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell, replace the activation command with `.venv\Scripts\Activate.ps1`.

Streamlit will print a local URL, usually `http://localhost:8501`. The demo works without any setup beyond installing the dependencies.

## Try a live comparison

You'll need a free API key from [Groq](https://console.groq.com/keys) or [Google AI Studio](https://aistudio.google.com/apikey). One Groq key is enough to compare the two Groq-hosted models.

1. Copy `.streamlit/secrets.example.toml` to `.streamlit/secrets.toml`.
2. Add your key or keys and set `LIVE_ENABLED = true`.
3. Restart Streamlit and switch to **Live** in the app.

Environment variables work too. The secrets file is ignored by Git, so don't commit it.

I built this around free-tier usage. Check that billing is off on your provider account before trying live mode. The app can't see your billing settings, and API limits may change. If a request hits a limit, it stops rather than automatically retrying. Don't submit private prompts, especially on a shared deployment.

### Available models

These were the model IDs and reference prices in `models.py` as of December 4, 2026. Prices are in USD per million tokens, and both availability and pricing can change.

| Model | Input tokens | Output tokens |
| --- | ---: | ---: |
| `gemini-3.5-flash-lite` | $0.30 | $2.50 |
| `openai/gpt-oss-20b` | $0.17 | $0.36 |
| `openai/gpt-oss-120b` | $0.33 | $0.71 |

Before using live mode, check [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), [Gemini limits](https://ai.google.dev/gemini-api/docs/rate-limits), [Groq pricing](https://console.groq.com/docs/models), and [Groq limits](https://console.groq.com/docs/rate-limits).

The cost shown in the app is an estimate based on token usage and these rates, **not a bill**. It doesn't include provider discounts or caching.

## How it works

Both models receive the same prompt, with no extra system prompt or chat history. Their requests run in parallel. The app sets temperature to 0.7 and a maximum output of 2,048 tokens, although providers can still handle tokenization and reasoning differently.

For blind comparisons, the answers are shuffled once before they're displayed. The model identities and performance numbers stay hidden until you save a vote.

Response time includes the network request and waiting for the provider. Token counts come from whatever the provider reports, including reasoning tokens when available. Missing measurements show up as N/A, and the app displays the finish reason in case an answer was cut off.

Saved comparisons go into a local SQLite database at `data/comparisons.sqlite3`. The charts only use saved votes, and demo comparisons are kept separate from live ones. Preference share means wins divided by appearances, so ties and “neither” still count in the denominator.

## The demo data

The demo uses one saved comparison from LMSYS MT-Bench, question 107, first turn, with GPT-4 and Claude v1. It doesn't include votes or timing and cost data that weren't recorded.

The original material is here: [questions](https://github.com/lm-sys/FastChat/blob/main/fastchat/llm_judge/data/mt_bench/question.jsonl), [GPT-4 answers](https://huggingface.co/spaces/lmsys/mt-bench/blob/main/data/mt_bench/model_answer/gpt-4.jsonl), [Claude v1 answers](https://huggingface.co/spaces/lmsys/mt-bench/blob/main/data/mt_bench/model_answer/claude-v1.jsonl), and the [dataset release](https://www.lmsys.org/blog/2023-07-20-dataset/).

You can save a live comparison as `comparison.json` and add it as another demo case:

```bash
python capture_demo.py comparison.json --title "Stellar luminosity"
```

That saves the prompt, responses, and available measurements, but not the vote. Check the JSON for anything private before publishing it. Demo mode only replays saved prompts.

## What's in the repo

- `app.py`: Streamlit UI and results charts
- `models.py`: API calls and estimated token costs
- `experiments.py`: sample prompts, shuffled answer order, and ratings
- `storage.py`: saving and reading comparisons in SQLite
- `capture_demo.py`: turning an exported comparison into a demo example
- `style.css`: small layout and styling changes
- `tests/test_core.py`: tests for voting, storage, and API response parsing

I kept everything in Python because a separate frontend and backend felt unnecessary for a project this size. The interface is deliberately simple so the answers are easy to compare.

## A few things to keep in mind

This is a prototype, not a completed user study. A popular answer isn't necessarily a correct one, and hiding the model names doesn't remove every possible bias. People might recognize a writing style, and whoever chooses the models knows which two are being compared.

I also wouldn't use a handful of votes to say one model is better than another. The prompts and opponents can differ, and replaying a demo doesn't count as another fresh response. A next step I'd like to try is a fixed set of prompts with known answers, especially for maths and coding.

There aren't any collected study findings included in the repo. The live API connections and a public deployment still need to be tested end to end.

## Pilot plan

I wrote down a [small pilot plan](PILOT.md) for checking whether people tend to choose the faster or cheaper answer, and whether A/B order affects their vote. I haven't run the pilot yet.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

The tests use mock API responses and a temporary database. They don't require API keys or consume quota.

## Hosting

You can deploy `app.py` using [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). I'd leave live mode disabled on a public demo so nobody can spend your API quota.

There's no login system, so people sharing one deployment can see its saved prompts and votes. Streamlit Cloud also doesn't guarantee permanent storage for a local SQLite database. Export results to JSON if you need to keep them.

## When I worked on this

I built the project in **January–February 2026**. By the end of February, it had blind voting, saved comparisons, a results page, a check for A/B position effects, and a plan for a small pilot.

I cleaned it up for GitHub in **December 2026**, including the README, automated tests, and updated model and pricing references. That's why the commits here are dated December, not January or February.
