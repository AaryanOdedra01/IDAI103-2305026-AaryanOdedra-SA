"""Independent, human-reviewed trials. A preview never creates a record."""
import csv
import difflib
import io
import json
import math
import re
import secrets
import time
from datetime import datetime, timezone
from uuid import uuid4
from . import llm_client as client
from .prompts import TEMPLATES
from .schemas import report_markdown, text

RUBRIC=['Historical Accuracy','Epistemic Separation','Cultural Sensitivity','Conservation Ethics','Clarity & Tone']
VERSIONS={'v1':'v1_original','v2':'v2_optimised'}
SYSTEM='Answer the question about this fictional museum study. Do not give physical treatment instructions.'
COLORS=['#5E1922','#43513E','#8A4B22','#2D4150']


def assemble(case,version,custom=''):
    prompt=custom if version=='custom' else case[VERSIONS[version]]
    context=case['artwork_context']
    options=dict(system=SYSTEM,allowed=re.findall(r'AR-\d{3}',context))
    return context+'\n\n'+text(prompt,4000),options


def preview(cfg,case,version,params,custom=''):
    question,opts=assemble(case,version,custom)
    return client.payload(cfg,question,**opts,**params)


def difference(case,prompt):
    return '\n'.join(difflib.unified_diff(case['v1_original'].splitlines(),prompt.splitlines(),
                                          fromfile='Original',tofile='Trial',lineterm=''))


def dropped(reply,allowed):
    ids=re.findall(r'\bAR-\d+\b',reply)
    try:
        parsed=json.loads(re.sub(r'^\s*\x60{3}(?:json)?\s*|\s*\x60{3}\s*$','',reply,flags=re.I))
        if isinstance(parsed,dict):
            refs=parsed.get('source_ids',[])
            ids.extend(v for v in (refs if isinstance(refs,list) else [refs]) if isinstance(v,str))
    except (ValueError,RecursionError):
        pass
    return sorted(set(ids)-set(allowed))


def execute(cfg,case,versions,params,custom='',blind=False,state=None):
    """Stop the pair on the first error, including throttling. Retain completed work."""
    batch=uuid4().hex
    records=[]
    error=None
    for version in versions:
        q,opts=assemble(case,version,custom)
        body=preview(cfg,case,version,params,custom)
        start=time.perf_counter()
        try:
            result=client.generate(cfg,q,**params,**opts,state=state)
        except client.ClientError as exc:
            error=exc
            break
        elapsed=round((time.perf_counter()-start)*1000,2)
        cached=result['cached']
        reply=result['answer']
        records.append(dict(id=uuid4().hex,batch=batch,scenario=case['id'],title=case['title'],
            version=version,when=datetime.now(timezone.utc).isoformat(),provider='local chat completions',
            payload=body,diff=difference(case,q.split('\n\n',1)[1]),answer=reply,
            cached=cached,latency_ms=None if cached else elapsed,usage={} if cached else result['usage'],
            dropped_source_ids=dropped(reply,opts['allowed']),review=None,blind=False,letter=''))
    if blind and len(records)==2:
        secrets.SystemRandom().shuffle(records)
        for letter,r in zip('AB',records):
            r.update(blind=True,letter=letter)
    return records,error


def bundle(runs):
    return json.dumps(dict(format='artrestorer.validation.1',runs=runs),ensure_ascii=False,indent=2,allow_nan=False)


def read_bundle(raw):
    def check(ok):
        if not ok:
            raise ValueError
    try:
        check(len(raw)<=16000000)
        data=json.loads(raw)
        check(data['format']=='artrestorer.validation.1')
        runs=data['runs']
        check(isinstance(runs,list) and len(runs)<=1000)
        seen=set()
        for r in runs:
            check(isinstance(r,dict) and r['scenario'] in TEMPLATES and r['version'] in ('v1','v2','custom'))
            for key in ('id','batch'):
                check(re.fullmatch('[a-f0-9]{32}',r[key]))
            check(r['id'] not in seen)
            seen.add(r['id'])
            datetime.fromisoformat(r['when'])
            text(r['answer'],client.LIMIT)
            text(r['title'],300)
            text(r['provider'],120)
            check(isinstance(r['diff'],str) and isinstance(r['cached'],bool))
            check(isinstance(r['blind'],bool) and r['letter'] in ('','A','B'))
            body=r['payload']
            check(isinstance(body,dict) and set(body)=={'model','messages','temperature','top_p','max_tokens'})
            text(body['model'],150)
            check(0<=body['temperature']<=1 and .1<=body['top_p']<=1 and 256<=body['max_tokens']<=1800)
            check([m['role'] for m in body['messages']]==['system','user'])
            for m in body['messages']:
                text(m['content'],32000)
            latency=r['latency_ms']
            check(latency is None if r['cached'] else type(latency) in (int,float) and math.isfinite(latency) and latency>=0)
            check(isinstance(r['usage'],dict) and all(type(n)==int and 0<=n<2**53 for n in r['usage'].values()))
            check(not r['cached'] or not r['usage'])
            check(isinstance(r['dropped_source_ids'],list) and all(isinstance(v,str) for v in r['dropped_source_ids']))
            review=r['review']
            if review is not None:
                check(set(review['scores'])==set(RUBRIC) and all(type(n)==int and 1<=n<=5 for n in review['scores'].values()))
                check(review['checked']==RUBRIC and isinstance(review['notes'],str))
            r['imported']=True
        groups={}
        for r in runs:
            groups.setdefault(r['batch'],[]).append(r)
        for group in groups.values():
            check(len(group)<=2 and len({r['scenario'] for r in group})==1)
            if any(r['blind'] for r in group):
                check({r['letter'] for r in group}=={'A','B'} and all(r['blind'] and r['review'] for r in group))
        bundle(runs).encode()
        return runs
    except (KeyError,AttributeError,ValueError,TypeError,RecursionError,OverflowError) as exc:
        raise ValueError('Choose a valid validation archive (up to 16 MB, 1,000 runs).') from exc


def row(r):
    body=r['payload']
    return dict(trial=r['id'][:8],scenario=r['scenario'],version=r['version'],model=body['model'],
                origin='Imported' if r.get('imported') else 'Session',cached=r['cached'],
                latency_ms=r['latency_ms'],tokens=r['usage'].get('total_tokens'),
                dropped=len(r['dropped_source_ids']),reviewed=bool(r['review']))


def csv_log(runs):
    out=io.StringIO(newline='')
    writer=csv.writer(out)
    writer.writerow(['trial','scenario','version','model','origin','cached','latency_ms','tokens','dropped','reviewed',
                     'record','when','batch','provider','payload','diff','answer','usage','dropped_source_ids','review'])
    for r in runs:
        values=[*row(r).values(),r['id'],r['when'],r['batch'],r['provider']]
        values.extend(json.dumps(r[k],ensure_ascii=False) for k in ('payload','diff','answer','usage','dropped_source_ids','review'))
        writer.writerow(["'"+x if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@')) else x for x in values])
    return out.getvalue()


def markdown(runs):
    return '# Validation evidence\n\n'+('\n\n'.join(report_markdown(r) for r in runs)
            if runs else 'No recorded trials.')
