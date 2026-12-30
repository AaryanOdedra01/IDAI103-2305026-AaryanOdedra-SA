"""Explicit local inference only. Never contact a model during rendering."""
import hashlib
import json
import re
import requests
import streamlit as st
from .schemas import text, parse_json
from .prompts import SYSTEM

LIMIT=512000
HINTS={400:'Review the request parameters and context length.',401:'Check the private credential.',
       403:'Verify model permissions.',404:'Check the model name and base path.',
       429:'Wait before another manual request. No retry was made.'}


class ClientError(Exception):
    def __init__(self,status,detail,hint):
        self.status,self.detail,self.hint=status,detail,hint
        super().__init__(f'{status} · {detail} {hint}')


def redact(value,key):
    value=' '.join(str(value).split())
    if key:
        for n in range(min(16,len(key)),min(4,len(key))-1,-1):
            for part in (key[:n],key[-n:]):
                value=re.sub(r'\S*'+re.escape(part)+r'\S*','[redacted]',value)
        if any(key[i:i+5] in value for i in range(len(key)-4)):
            return '[redacted]'
    return re.sub(r'(?i)(?:Bearer\s+|sk-|AIza|key[=: ]+)\S+','[redacted]',value)[:200]


def compact(history):
    return [dict(question=text(r['question'])[:360],summary=text(r['summary'],50000)[:480])
            for r in list(history)[-2:]]


def post(cfg,payload):
    headers={'Content-Type':'application/json'}
    if cfg.api_key:
        headers['Authorization']='Bearer '+cfg.api_key
    try:
        with requests.Session() as session:
            session.trust_env=False
            with session.post(cfg.base_url+'/chat/completions',json=payload,headers=headers,
                              allow_redirects=False,stream=True,timeout=(6,65)) as response:
                code=response.status_code
                raw=bytearray()
                for chunk in response.iter_content(8192):
                    raw.extend(chunk)
                    if len(raw)>LIMIT:
                        raise ClientError(f'HTTP {code}','Response too large.','Lower the output limit.')
    except requests.Timeout:
        raise ClientError('Timeout','Server did not reply in time.','Check the local server and shorten the request.') from None
    except requests.RequestException:
        raise ClientError('Connection','Local server unavailable.','Check the address and port.') from None
    try:
        data=json.loads(raw)
    except (ValueError,RecursionError):
        data={}
    if not 200<=code<300:
        error=data.get('error',data) if isinstance(data,dict) else {}
        msg=error.get('message') if isinstance(error,dict) else error
        detail=redact(msg or raw.decode(errors='replace') or 'Empty error response',cfg.api_key)
        raise ClientError(f'HTTP {code}',detail,HINTS.get(code,'Redirect blocked.' if 300<=code<400 else 'Check the model server logs.'))
    if not isinstance(data,dict) or (cfg.api_key and cfg.api_key in json.dumps(data,ensure_ascii=False)):
        raise ClientError('Invalid response','Reply discarded.','Check the model configuration.')
    return data


def payload(cfg,question,history=(),temperature=.3,max_tokens=850,top_p=None,
            structured=False,allowed=(),system=SYSTEM):
    content=dict(question=text(question),history=compact(history),source_ids=sorted(allowed))
    instruction=system+(' Return a JSON object with summary and source_ids.' if structured else '')
    body=dict(model=cfg.model,temperature=temperature,max_tokens=max_tokens,
              messages=[dict(role='system',content=instruction),dict(role='user',content=json.dumps(content,ensure_ascii=False))])
    if top_p is not None:
        body['top_p']=top_p
    if structured:
        body['response_format']={'type':'json_object'}
    if cfg.api_key and cfg.api_key in json.dumps(body,ensure_ascii=False):
        raise ValueError('Remove credentials from the input.')
    return body


def generate(cfg,question,*,history=(),temperature=.3,max_tokens=850,top_p=None,top_k=None,
             structured=False,allowed=(),fresh=False,state=None,system=SYSTEM):
    cfg.validate()
    if not 0<=temperature<=1 or not 1<=max_tokens<=4096 or (top_p is not None and not 0<top_p<=1):
        raise ValueError('Invalid generation settings.')
    s=st.session_state if state is None else state
    cache=s.setdefault('ai_cache',{})
    for name in ('cache_hits','live_calls','total_tokens'):
        s.setdefault(name,0)
    body=payload(cfg,question,history,temperature,max_tokens,top_p,structured,allowed,system)
    key=hashlib.sha256(json.dumps([cfg.base_url,body],sort_keys=True).encode()).hexdigest()
    if not fresh and key in cache:
        s['cache_hits']+=1
        return dict(cache[key],cached=True)
    s['live_calls']+=1
    data=post(cfg,body)
    usage=data.get('usage')
    usage={k:v for k,v in usage.items() if k in ('prompt_tokens','completion_tokens','total_tokens') and type(v)==int and v>=0} if isinstance(usage,dict) else {}
    s['total_tokens']+=usage.get('total_tokens',sum(usage.values()))
    try:
        choice=data['choices'][0]
        if choice.get('finish_reason')=='length':
            raise ValueError
        reply=text(choice['message']['content'],LIMIT)
        result=parse_json(reply,allowed) if structured else reply
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,RecursionError):
        raise ClientError('Invalid reply','Missing, truncated or malformed output.','Check the response format and output length.') from None
    record=dict(answer=result,usage=usage,cached=False,omitted=['top_k'] if top_k is not None else [])
    if len(cache)>=32:
        cache.pop(next(iter(cache)))
    cache[key]=record
    return record


def test_connection(cfg,state=None):
    return generate(cfg,'Reply with OK only.',max_tokens=32,temperature=0,fresh=True,state=state)
