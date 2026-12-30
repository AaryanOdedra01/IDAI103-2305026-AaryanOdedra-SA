"""Data boundaries for gallery text and portable journals."""
import html
import json
import re


def safe(value):
    return html.escape(str(value), quote=True)


def text(value, limit=8000):
    if not isinstance(value,str) or not value.strip() or len(value)>limit:
        raise ValueError(f'Enter between 1 and {limit} characters.')
    return value.strip()


def parse_json(raw, allowed=()):
    if isinstance(raw,str):
        raw=json.loads(re.sub(r'^\s*\x60{3}(?:json)?\s*|\s*\x60{3}\s*$', '', text(raw,500000),flags=re.I))
    if not isinstance(raw,dict):
        raise ValueError('Expected a JSON object.')
    kept, dropped=[], []
    ids=raw.get('source_ids',[])
    if isinstance(ids,str):
        ids=[ids]
    if not isinstance(ids,list) or not all(isinstance(i,str) for i in ids):
        raise ValueError('Expected a list of source IDs.')
    for i in ids:
        dest=kept if i in allowed else dropped
        if i not in dest:
            dest.append(i)
    return dict(raw,source_ids=kept,dropped_source_ids=dropped)


def import_journal(raw):
    if isinstance(raw,(bytes,str)):
        if len(raw)>2000000:
            raise ValueError('Journal exceeds the size limit.')
        raw=json.loads(raw)
    if isinstance(raw,list):
        raw={'entries':raw}
    if not isinstance(raw,dict) or raw.get('version',1)!=1 or not isinstance(raw.get('entries'),list):
        raise ValueError('Expected a version 1 journal with entries.')
    if len(raw['entries'])>500:
        raise ValueError('Too many journal entries.')
    entries=[]
    for item in raw['entries']:
        if not isinstance(item,dict):
            raise ValueError('Invalid journal entry.')
        entries.append(dict(title=text(item.get('title'),200),body=text(item.get('body',item.get('note')),30000)))
    result=dict(version=1,entries=entries)
    if len(json.dumps(result,ensure_ascii=False).encode())>2000000:
        raise ValueError('Journal exceeds the size limit.')
    return result


def json_export(journal):
    return json.dumps(import_journal(journal),ensure_ascii=False)


def markdown_export(journal):
    return '# Conservation Journal\n\n'+'\n\n'.join('## '+safe(x['title'])+'\n\n'+safe(x['body'])
        for x in import_journal(journal)['entries'])

FIELDS=('title','type','artist','origin','period','movement','materials','palette','texture',
        'description','damage','zone','location_notes','severity','missing','focus')
FOLLOW=['What evidence would change this reading?','What should remain unresolved?']


def dossier_data(values):
    from .prompts import DEPTHS
    if not isinstance(values,dict) or values.get('depth') not in DEPTHS:
        raise ValueError('Choose an interpretation depth.')
    result={'depth':values['depth']}
    for k in FIELDS:
        v=values.get(k,'')
        if isinstance(v,list):
            v=', '.join(text(x,80) for x in v)
        if not isinstance(v,str) or len(v)> (1200 if k=='description' else 320):
            raise ValueError('Check the length of '+k.replace('_',' ')+'.')
        result[k]=v.strip()
    if not result['title'] or not result['description']:
        raise ValueError('Add a title in stage I and a description in stage III.')
    return result


def strings(value):
    if isinstance(value,dict):
        value=list(value.values())
    if not isinstance(value,list):
        value=[value]
    return [x.strip() for x in value if isinstance(x,str) and x.strip()]


def prose(v):
    return ' '.join(strings(v))


def normalize(raw,allowed):
    r=parse_json(raw,allowed)
    ids=r['source_ids']
    dropped=strings(r.get('dropped_source_ids'))
    if isinstance(raw,dict):
        dropped+=strings(raw.get('dropped_source_ids'))
    refs=r.get('references',[])
    for item in refs if isinstance(refs,list) else [refs]:
        if isinstance(item,dict):
            item=item.get('source_id',item.get('id'))
        for v in strings(item):
            v=v.strip('[] ')
            if v:
                (ids if v in allowed else dropped).append(v[:100])

    def clean(x):
        if isinstance(x,list):
            return [clean(v) for v in x]
        if isinstance(x,dict):
            return {k:clean(v) for k,v in x.items()}
        if isinstance(x,str):
            def inline(m):
                parts=[v.strip() for v in m[1].split(',')]
                kept=[]
                for v in parts:
                    if v in allowed:
                        ids.append(v)
                        kept.append(v)
                    else:
                        dropped.append(v)
                return '['+', '.join(kept)+']' if kept else ''
            return re.sub(r'\[([A-Za-z]+-?\d+(?:,\s*[A-Za-z]+-?\d+)*)\]',inline,x)
        return x
    r=clean(r)
    refs=list(dict.fromkeys(ids))
    base=dict(references=refs,source_ids=refs,dropped_source_ids=list(dict.fromkeys(dropped)),
              alternative_interpretations=strings(r.get('alternative_interpretations')),
              uncertainties_and_limitations=strings(r.get('uncertainties_and_limitations')) or
              ['The record cannot establish physical condition. Consult a conservator.'])
    return r,base


def parse_studio(raw,allowed=()):
    r,out=normalize(raw,allowed)
    for k in ('summary','documented_context','speculative_reconstruction','wall_placard'):
        out[k]=prose(r.get(k))
    out['summary']=text(out['summary'] or out['wall_placard'] or out['documented_context'] or out['speculative_reconstruction'],50000)
    out['wall_placard']=out['wall_placard'] or ' '.join(out['summary'].split()[:60])
    material=r.get('pigment_and_materials')
    if not isinstance(material,dict):
        material={'observations':prose(material)}
    palette=[]
    colors=material.get('palette') or []
    for c in colors if isinstance(colors,list) else []:
        if isinstance(c,dict) and re.fullmatch('#[0-9a-fA-F]{6}',str(c.get('hex'))):
            palette.append(dict(name=prose(c.get('name')) or c['hex'],hex=c['hex']))
    out['pigment_and_materials']=dict(observations=prose(material.get('observations')),palette=palette[:12])
    steps=r.get('intervention_steps')
    out['intervention_steps']=[]
    for v in steps if isinstance(steps,list) else [steps]:
        item=v if isinstance(v,dict) else {'step':v}
        if prose(item.get('step')):
            out['intervention_steps'].append(dict(step=prose(item['step']),rationale=prose(item.get('rationale'))))
    return out


def parse_assistant(raw,allowed=()):
    r,out=normalize(raw,allowed)
    out['direct_answer']=text(prose(r.get('direct_answer') or r.get('summary')),50000)
    out['historical_context']=prose(r.get('historical_context'))
    p=r.get('restoration_proposals')
    if not isinstance(p,dict):
        p={'speculative':p}
    out['restoration_proposals']={k:strings(p.get(k)) for k in ('documented','speculative')}
    follow=strings(r.get('suggested_followups'))
    out['suggested_followups']=list(dict.fromkeys(follow+FOLLOW))[:min(3,max(2,len(follow)))]
    return out


def placard_html(record):
    d=record['artwork']
    label=record['answer']['wall_placard']
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Museum placard</title>'
            '<style>@page{margin:20mm}body{max-width:39em;margin:3em auto;border:double #76581b;padding:2em;'
            'font:18px/1.6 Georgia;color:#1f1b18;overflow-wrap:anywhere}h1{color:#5e1922}small{font:14px monospace}</style>'
            '<body><small>ARTRESTORER AI · '+safe(record['mode'])+'</small><h1>'+safe(d['title'])+'</h1>'
            '<b>'+safe(' · '.join([d['artist'],d['period'],d['materials']]))+'</b><p>'+safe(label)+'</p>'
            '<small>Interpretive study · '+safe(record.get('record_id') or 'User description')+
            ' · No treatment authenticated</small></body></html>')


def report_markdown(record):
    def render(value,level):
        if isinstance(value,dict):
            return '\n\n'.join('#'*min(level,6)+' '+safe(k.replace('_',' ').title())+'\n\n'+render(v,level+1)
                                for k,v in value.items() if v is not None and v not in ('',[],{}))
        if isinstance(value,list):
            return '\n\n'.join(render(v,level) for v in value)
        return re.sub(r'([\[\]*_!\x60])',r'\\\1',safe(value))
    return '# ArtRestorer AI\n\n'+render(record,2)


JOURNAL_KEYS=('journal_analyses','journal_favourites','journal_conversations','journal_notes')


def read_desk(raw,known):
    """Validate a complete v2 snapshot before allowing any session mutation."""
    from .prompts import LENSES

    def require(condition):
        if not condition:
            raise ValueError('Invalid journal structure or record.')

    def record(item,chat):
        require(isinstance(item,dict))
        require(set(item)<={'record_id','artwork','mode','answer','cached','usage','question','lens','reviewed'})
        require(isinstance(item.get('cached',False),bool))
        require(isinstance(item.get('usage',{}),dict))
        wid=item['record_id']
        require(isinstance(wid,str) and (not wid or wid in known))
        text(item['mode'],256)
        d=item['artwork']
        require(isinstance(d,dict) and set(d)<=set(FIELDS)|{'depth'})
        require(isinstance(d,dict) and all(isinstance(v,str) or
            (k=='damage' and isinstance(v,list) and all(isinstance(x,str) for x in v)) for k,v in d.items()))
        if chat:
            text(item['question'],2000)
            require(item['lens'] in LENSES)
        else:
            dossier_data(d)
            require(isinstance(d['damage'],str))
            require(set(FIELDS)<=set(d) and d['focus'] in LENSES)
            require(isinstance(item.get('reviewed',False),bool))
        parser=parse_assistant if chat else parse_studio
        answer=parser(item['answer'],[wid] if wid else [])
        return dict(item,answer=answer)

    try:
        require(isinstance(raw,(bytes,str)) and len(raw)<=8000000)
        desk=json.loads(raw)
        require(isinstance(desk,dict) and desk['version']==2 and set(desk)=={'version',*JOURNAL_KEYS})
        for k in JOURNAL_KEYS:
            require(isinstance(desk[k],list) and len(desk[k])<=1000)
        require(all(isinstance(i,str) and i in known for i in desk['journal_favourites']))
        desk['journal_analyses']=[record(r,False) for r in desk['journal_analyses']]
        for i,t in enumerate(desk['journal_conversations']):
            require(isinstance(t,dict))
            if 'turns' in t:
                require(set(t)=={'turns','artwork'})
                require(isinstance(t['turns'],list) and 0<len(t['turns'])<=1000)
                t['turns']=[record(v,True) for v in t['turns']]
                require(t['artwork']==t['turns'][-1]['artwork'])
            else:
                desk['journal_conversations'][i]=record(t,True)
        for note in desk['journal_notes']:
            require(isinstance(note,dict))
            require(set(note)=={'title','body','tags','link'})
            text(note['title'],180)
            text(note['body'],8000)
            require(all(isinstance(note[k],str) and len(note[k])<=320 for k in ('link','tags')))
        json.dumps(desk,ensure_ascii=False,allow_nan=False).encode()
        return desk
    except (ValueError,TypeError,KeyError,RecursionError,AttributeError,OverflowError) as exc:
        raise ValueError('Choose a valid ArtRestorer v2 journal up to 8 MB.') from exc


def export_desk(state):
    return json.dumps({'version':2,**{k:state.get(k,[]) for k in JOURNAL_KEYS}},ensure_ascii=False,indent=2)


def merge_desk(state,desk,replace=False):
    for key in JOURNAL_KEYS:
        items=[] if replace else list(state.get(key,[]))
        for entry in desk[key]:
            if entry not in items or replace:
                items.append(entry)
        state[key]=items
