"""Provider-agnostic LLM client (native Gemini REST + OpenAI-compatible)."""
import hashlib
import json
import re
import requests
import streamlit as st
from .schemas import text, parse_json
from .prompts import SYSTEM

LIMIT = 512000
HINTS = {
    400: 'Payload or parameter rejected by the API endpoint.',
    401: 'Invalid or missing API key in Streamlit Secrets.',
    403: 'API key lacks permission for this model or endpoint.',
    404: 'Model name not found or retired—update ARTRESTORER_MODEL in Streamlit Secrets.',
    429: 'Rate limit or free-tier quota reached. Wait 30–60s before trying again (no auto-retry).',
}


class ClientError(Exception):
    def __init__(self, status, detail, hint):
        self.status, self.detail, self.hint = status, detail, hint
        super().__init__(f'{status} · {detail} {hint}')


def redact(value, key):
    value = ' '.join(str(value).split())
    if key:
        for n in range(min(16, len(key)), min(4, len(key)) - 1, -1):
            for part in (key[:n], key[-n:]):
                value = re.sub(r'\S*' + re.escape(part) + r'\S*', '[redacted]', value)
        if len(key) >= 5 and any(key[i:i + 5] in value for i in range(len(key) - 4)):
            return '[redacted]'
    return re.sub(r'(?i)(?:Bearer\s+|sk-|AIza|AQ\.|key[=: ]+)\S+', '[redacted]', value)[:240]


def compact(history):
    return [
        dict(question=text(r['question'])[:360], summary=text(r['summary'], 50000)[:480])
        for r in list(history)[-2:]
    ]


def endpoint(cfg):
    if cfg.resolved_provider == 'gemini':
        base = cfg.base_url.rstrip('/')
        if base.endswith('/v1beta') or base.endswith('/v1'):
            return f'{base}/models/{cfg.model}:generateContent'
        return f'{base}/v1beta/models/{cfg.model}:generateContent'
    return cfg.base_url.rstrip('/') + '/chat/completions'


def post(cfg, body):
    headers = {'Content-Type': 'application/json'}
    if cfg.resolved_provider == 'gemini':
        headers['x-goog-api-key'] = cfg.api_key
    elif cfg.api_key:
        headers['Authorization'] = 'Bearer ' + cfg.api_key

    url = endpoint(cfg)
    try:
        with requests.Session() as session:
            session.trust_env = False
            with session.post(
                url,
                json=body,
                headers=headers,
                allow_redirects=False,
                stream=True,
                timeout=(10, 75),
            ) as response:
                code = response.status_code
                raw = bytearray()
                for chunk in response.iter_content(8192):
                    raw.extend(chunk)
                    if len(raw) > LIMIT:
                        raise ClientError(f'HTTP {code}', 'Response too large.', 'Lower the output token limit.')
    except requests.Timeout:
        raise ClientError('Timeout', 'The AI endpoint did not reply in time.', 'Try again with a shorter request.') from None
    except requests.RequestException as exc:
        raise ClientError('Connection', redact(str(exc), cfg.api_key) or 'Endpoint unreachable.', 'Check ARTRESTORER_API_URL and network access.') from None

    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        data = {}

    if not 200 <= code < 300:
        error = data.get('error', data) if isinstance(data, dict) else {}
        msg = error.get('message') if isinstance(error, dict) else error
        detail = redact(msg or raw.decode(errors='replace') or 'Empty error response', cfg.api_key)
        raise ClientError(
            f'HTTP {code}',
            detail,
            HINTS.get(code, 'Redirect blocked.' if 300 <= code < 400 else 'Check the API provider settings.'),
        )
    if not isinstance(data, dict) or (cfg.api_key and cfg.api_key in json.dumps(data, ensure_ascii=False)):
        raise ClientError('Invalid response', 'Reply discarded.', 'Check the model configuration.')
    return data


def payload(cfg, question, history=(), temperature=.3, max_tokens=850, top_p=None,
            structured=False, allowed=(), system=SYSTEM, top_k=None):
    content = dict(question=text(question), history=compact(history), source_ids=sorted(allowed))
    instruction = system + (' Return a JSON object with summary and source_ids.' if structured else '')
    user_payload = json.dumps(content, ensure_ascii=False)

    if cfg.resolved_provider == 'gemini':
        gen_cfg = dict(temperature=temperature, maxOutputTokens=max_tokens)
        if top_p is not None:
            gen_cfg['topP'] = top_p
        if top_k is not None:
            gen_cfg['topK'] = int(top_k)
        if structured:
            gen_cfg['responseMimeType'] = 'application/json'
        body = dict(
            systemInstruction=dict(parts=[dict(text=instruction)]),
            contents=[dict(role='user', parts=[dict(text=user_payload)])],
            generationConfig=gen_cfg,
        )
    else:
        body = dict(
            model=cfg.model,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                dict(role='system', content=instruction),
                dict(role='user', content=user_payload),
            ],
        )
        if top_p is not None:
            body['top_p'] = top_p
        if structured:
            body['response_format'] = {'type': 'json_object'}

    if cfg.api_key and cfg.api_key in json.dumps(body, ensure_ascii=False):
        raise ValueError('Remove credentials from the input.')
    return body


def _extract_reply_and_usage(cfg, data, structured, allowed):
    if cfg.resolved_provider == 'gemini':
        meta = data.get('usageMetadata') if isinstance(data.get('usageMetadata'), dict) else {}
        usage = {}
        for src, dst in (('promptTokenCount', 'prompt_tokens'),
                         ('candidatesTokenCount', 'completion_tokens'),
                         ('totalTokenCount', 'total_tokens')):
            val = meta.get(src)
            if type(val) is int and val >= 0:
                usage[dst] = val
        candidates = data.get('candidates')
        if not isinstance(candidates, list) or not candidates:
            feedback = data.get('promptFeedback', {})
            reason = feedback.get('blockReason') if isinstance(feedback, dict) else None
            raise ClientError('Blocked', f'No candidate returned ({reason or "empty"}).', 'Rephrase the prompt or adjust safety/context.')
        cand = candidates[0]
        parts = cand.get('content', {}).get('parts', [])
        chunks = [
            p['text'] for p in parts
            if isinstance(p, dict) and isinstance(p.get('text'), str) and not p.get('thought')
        ]
        if not chunks:
            chunks = [p['text'] for p in parts if isinstance(p, dict) and isinstance(p.get('text'), str)]
        reply = text(''.join(chunks), LIMIT)
        result = parse_json(reply, allowed) if structured else reply
        return result, usage

    usage_raw = data.get('usage')
    usage = {
        k: v for k, v in usage_raw.items()
        if k in ('prompt_tokens', 'completion_tokens', 'total_tokens') and type(v) is int and v >= 0
    } if isinstance(usage_raw, dict) else {}
    choice = data['choices'][0]
    if choice.get('finish_reason') == 'length' and structured:
        raise ValueError('Truncated structured reply')
    reply = text(choice['message']['content'], LIMIT)
    result = parse_json(reply, allowed) if structured else reply
    return result, usage


def generate(cfg, question, *, history=(), temperature=.3, max_tokens=850, top_p=None, top_k=None,
             structured=False, allowed=(), fresh=False, state=None, system=SYSTEM):
    cfg.validate()
    if not 0 <= temperature <= 1 or not 1 <= max_tokens <= 4096 or (top_p is not None and not 0 < top_p <= 1):
        raise ValueError('Invalid generation settings.')
    s = st.session_state if state is None else state
    cache = s.setdefault('ai_cache', {})
    for name in ('cache_hits', 'live_calls', 'total_tokens'):
        s.setdefault(name, 0)

    body = payload(cfg, question, history, temperature, max_tokens, top_p, structured, allowed, system, top_k=top_k)
    key = hashlib.sha256(json.dumps([endpoint(cfg), body], sort_keys=True).encode()).hexdigest()
    if not fresh and key in cache:
        s['cache_hits'] += 1
        return dict(cache[key], cached=True)

    s['live_calls'] += 1
    data = post(cfg, body)
    try:
        result, usage = _extract_reply_and_usage(cfg, data, structured, allowed)
    except ClientError:
        raise
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
        raise ClientError('Invalid reply', 'Missing, truncated or malformed output.', 'Check the response format and output length.') from None

    s['total_tokens'] += usage.get('total_tokens', sum(usage.values()))
    omitted = ['top_k'] if (top_k is not None and cfg.resolved_provider != 'gemini') else []
    record = dict(answer=result, usage=usage, cached=False, omitted=omitted)
    if len(cache) >= 32:
        cache.pop(next(iter(cache)))
    cache[key] = record
    return record


def test_connection(cfg, state=None):
    return generate(cfg, 'Reply with OK only.', max_tokens=64, temperature=0, fresh=True, state=state)
