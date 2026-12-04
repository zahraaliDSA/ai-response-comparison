from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from time import perf_counter
import requests

PRICING_DATE = '2026-12-04'
# Model ID: (display name, provider, input price, output price)
MODELS = {
    'gemini-3.5-flash-lite': ('Gemini 3.5 Flash-Lite', 'gemini', .30, 2.50),
    'openai/gpt-oss-20b': ('GPT-OSS 20B · Groq', 'groq', .17, .36),
    'openai/gpt-oss-120b': ('GPT-OSS 120B · Groq', 'groq', .33, .71),
}
MAX_OUTPUT = 2048
TEMPERATURE = 0.7

@dataclass
class Response:
    model: str
    text: str
    seconds: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    cost_usd: float | None = None
    finish_reason: str | None = None
    price_date: str | None = None
    input_rate: float | None = None
    output_rate: float | None = None
    returned_model: str | None = None

class ProviderError(Exception):
    pass


def estimate_cost(model, input_tokens, output_tokens):
    if model not in MODELS or input_tokens is None or output_tokens is None:
        return None
    _, _, input_rate, output_rate = MODELS[model]
    return (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000


def generate(model, prompt, keys):
    label, provider, input_rate, output_rate = MODELS[model]
    key = keys.get(provider)
    if not key:
        raise ProviderError(f'{label}: add a free-plan API key first.')
    if provider == 'gemini':
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
        headers = {'x-goog-api-key': key}
        payload = {'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
                   'generationConfig': {'temperature': TEMPERATURE, 'maxOutputTokens': MAX_OUTPUT}}
    else:
        url = 'https://api.groq.com/openai/v1/chat/completions'
        headers = {'Authorization': f'Bearer {key}'}
        payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}],
                   'temperature': TEMPERATURE, 'max_completion_tokens': MAX_OUTPUT}
    start = perf_counter()
    try:
        reply = requests.post(url, headers=headers, json=payload, timeout=(8, 65), allow_redirects=False)
    except requests.RequestException:
        raise ProviderError(f'{label}: connection failed or timed out. Try later or use demo mode.') from None
    seconds = perf_counter() - start
    if reply.status_code == 429:
        raise ProviderError(f'{label}: rate limit or quota reached. Try later or use demo mode.')
    if reply.status_code in (401, 403):
        raise ProviderError(f'{label}: key or model access was rejected. Check your free-plan account.')
    if reply.status_code == 404:
        raise ProviderError(f'{label}: model is unavailable. Check the provider model list.')
    if not reply.ok or reply.is_redirect:
        raise ProviderError(f'{label}: provider returned HTTP {reply.status_code}.')
    try:
        body = reply.json()
        if provider == 'gemini':
            candidate = body['candidates'][0]
            text = '\n'.join(p['text'] for p in candidate['content']['parts']
                             if 'text' in p and not p.get('thought'))
            usage = body.get('usageMetadata') or {}
            inp = usage.get('promptTokenCount')
            visible = usage.get('candidatesTokenCount')
            out = visible + usage.get('thoughtsTokenCount', 0) if visible is not None else None
            total = usage.get('totalTokenCount')
            finish = candidate.get('finishReason')
            returned = body.get('modelVersion')
        else:
            candidate = body['choices'][0]
            text = candidate['message'].get('content') or ''
            usage = body.get('usage') or {}
            inp, out, total = (usage.get(k) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
            finish = candidate.get('finish_reason')
            returned = body.get('model')
        if not text.strip():
            raise ValueError('empty response')
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise ProviderError(f'{label}: no usable answer returned (possibly blocked or truncated).') from None
    if total is None and inp is not None and out is not None:
        total = inp + out
    return asdict(Response(model, text, seconds, inp, out, total,
                           estimate_cost(model, inp, out), finish, PRICING_DATE,
                           input_rate, output_rate, returned))


def compare(prompt, model_ids, keys):
    # Run requests in parallel so one model does not have to wait for the other.
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(generate, model, prompt, keys) for model in model_ids]
        results, errors = [], []
        for future in futures:
            try:
                results.append(future.result())
            except ProviderError as exc:
                errors.append(str(exc))
    return results, errors
