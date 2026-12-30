"""Portable research desk. Keep application data separate from widget lifetimes."""
from copy import deepcopy
import json
import streamlit as st
from core import schemas as sc, ui
from core.schemas import safe
from . import atelier as a, studio

s=st.session_state
NAMES=['Saved Analyses','Favourite Artworks','Assistant Transcripts','Personal Research Notes']


def reopen(r):
    studio.reset(r['record_id'])
    d=deepcopy(r['artwork'])
    d['damage']=[x for x in d['damage'].split(', ') if x in a.DAMAGE]
    if d['type'] not in studio.TYPES:
        d['custom'],d['type']=d['type'],'Custom'
    if d['zone'] not in a.ZONES:
        d['zone']=a.ZONES[0]
    if d['severity'] not in a.SEVERITY:
        d['severity']=a.SEVERITY[0]
    s.dossier.update({k:v for k,v in d.items() if k in s.dossier and k not in ('pigments','unknown')})
    s.study=deepcopy(r)
    ui.go('studio')


def resume(t):
    turns=deepcopy(t.get('turns',[t]))
    r=turns[-1]
    a.new_thread(r['artwork'],r['record_id'],r['lens'])
    s.threads[s.thread_id]['turns']=turns
    ui.go('assistant')


def revise():
    s.desk_revision=s.get('desk_revision',0)+1


def clear():
    for key in sc.JOURNAL_KEYS:
        s[key]=[]
    revise()


def transfer(revision):
    data=sc.export_desk(s)
    with st.expander('Export, import or clear journal'):
        st.caption('Session storage only. Download the JSON archive before reloading or leaving.')
        portable=json.loads(data)
        portable['journal_favourites']=[a.WORKS[k] for k in s.journal_favourites]
        with st.container(horizontal=True):
            st.download_button('Markdown Dossier',sc.report_markdown(portable),'journal.md','text/markdown')
            st.download_button('JSON Archive',data,'journal.json','application/json')
        file=st.file_uploader('Import JSON journal',type='json',key='deskFile'+revision)
        if file:
            try:
                desk=sc.read_desk(file.getvalue(),a.WORKS)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.caption(str(sum(len(desk[k]) for k in sc.JOURNAL_KEYS))+' entries validated')
                replace=st.radio('Import method',['Merge','Replace current journal'],horizontal=True)=='Replace current journal'
                if st.button('Confirm import'):
                    sc.merge_desk(s,desk,replace)
                    revise()
                    st.rerun()
        agree=st.checkbox('I understand that clearing removes all entries in this journal.',key='agree'+revision)
        st.button('Clear Journal',disabled=not agree,on_click=clear)


def edit(key,i=None):
    notes=s.journal_notes
    n={} if i is None else notes[i]
    links=list(dict.fromkeys(['']+[w['title'] for w in ui.WORKS]+[r['artwork']['title'] for r in s.journal_analyses]+[n.get('link','')]))
    with st.form(key):
        title=st.text_input('Note title',n.get('title',''),max_chars=180)
        body=st.text_area('Research note',n.get('body',''),max_chars=8000)
        tags=st.text_input('Tags, separated by commas',n.get('tags',''),max_chars=320)
        link=st.selectbox('Linked work',links,index=links.index(n.get('link','')),format_func=lambda v:v or 'Unlinked')
        if st.form_submit_button('Create note' if i is None else 'Save edits'):
            if title.strip() and body.strip():
                entry=dict(title=title.strip(),body=body.strip(),tags=tags,link=link)
                if i is None:
                    notes.append(entry)
                else:
                    notes[i]=entry
                revise()
                st.rerun()
            st.error('Provide a title and a note.')


def review(i,key):
    s.journal_analyses[i]['reviewed']=s[key]


def journal():
    groups=[s.setdefault(k,[]) for k in sc.JOURNAL_KEYS]
    revision=str(s.get('desk_revision',0))
    ui.html('<div class="eyebrow">Research / Room 06</div><h1>Conservation Journal</h1>')
    ui.html('<div class="deskstats">'+''.join(f'<div><b>{len(items):02}</b>{name}</div>' for name,items in zip(NAMES,groups))+'</div>')
    count=sum(r.get('reviewed',False) for r in groups[0])
    progress=100*count/max(1,len(groups[0]))
    ui.html(f'<div class="acc">Reviewed · {count} / {len(groups[0])}</div><div class="bar"><i style="width:{progress}%"></i></div>')
    transfer(revision)
    left,right=st.columns([2,1])
    q=left.text_input('Search your desk').casefold().strip()
    labels={w['title']:w['movement'] for w in ui.WORKS}
    labels.update({r['artwork']['title']:r['artwork']['movement'] for r in groups[0]})
    tags=sorted({t.strip() for n in groups[3] for t in n['tags'].split(',') if t.strip()})
    filt=right.selectbox('Movement or tag',['All']+sorted(set(labels.values())-{''})+['#'+t for t in tags])
    for j,(tab,items) in enumerate(zip(st.tabs(NAMES),groups)):
        with tab:
            if j==3:
                with st.expander('New research note',expanded=not items):
                    edit('new'+revision)
            matches=0
            for i,item in enumerate(items):
                r=a.WORKS[item] if j==1 else item
                d=r.get('artwork',r)
                title=d.get('title') or 'Free inquiry'
                movement=d.get('movement') or labels.get(d.get('link',''),'')
                if q not in json.dumps(r,ensure_ascii=False).casefold() or filt not in ['All',movement,*['#'+v.strip() for v in r.get('tags','').split(',')]]:
                    continue
                matches+=1
                key=f'desk{revision}-{j}-{i}'
                ui.html('<div class="deskcard"><div class="acc">'+safe(movement or NAMES[j])+'</div><h3>'+safe(title)+'</h3></div>')
                if j==0:
                    st.text(r['answer']['summary'])
                    st.checkbox('Reviewed',value=r.get('reviewed',False),key=key,on_change=review,args=(i,key))
                    st.button('Reopen in Studio',key=key+'go',on_click=reopen,args=(r,))
                elif j==1:
                    st.caption(r['artist']+' · '+r['date'])
                    st.button('View '+item,key=key,on_click=ui.go,args=('archive',item))
                elif j==2:
                    turns=r.get('turns',[r])
                    with st.expander(f'{len(turns)} letters · Read transcript'):
                        for letter in turns:
                            st.text(letter['question'])
                            st.text(letter['answer']['direct_answer'])
                    st.button('Continue consultation',key=key,on_click=resume,args=(r,))
                else:
                    st.text(r['body'])
                    st.text(' · '.join(filter(None,[r['link'],r['tags']])))
                    with st.expander('Edit note'):
                        edit(key,i)
                        if st.button('Delete note',key=key+'del'):
                            notes=s.journal_notes
                            notes.pop(i)
                            revise()
                            st.rerun()
            if not matches:
                if items:
                    st.caption('No matches in this section.')
                elif j!=3:
                    room=['studio','archive','assistant'][j]
                    ui.empty_state('No entries yet','Save an item here during your next visit.','Open '+ui.ROOMS[room],room)
