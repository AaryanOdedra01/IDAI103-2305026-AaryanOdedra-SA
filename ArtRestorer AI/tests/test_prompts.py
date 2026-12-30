import json
from pathlib import Path
from unittest.mock import patch
import pytest
from streamlit.testing.v1 import AppTest
from core import prompts, schemas

@pytest.mark.parametrize('name',prompts.LENSES)
def test_lens(name):
    data=json.loads(prompts.assistant_prompt(name,'How?'))
    assert data['lens']==name
    assert data['method'] and data['output']['direct_answer']
    assert prompts.REGISTRY[name]['theme'] in prompts.THEMES


def test_dossier():
    d=dict.fromkeys(schemas.FIELDS,'Example')
    d.update(depth='Full Scholarly Essay')
    assert len(schemas.FIELDS)==16
    assert json.loads(prompts.studio_prompt(d))['dossier']==d
    with pytest.raises(ValueError):
        schemas.dossier_data(dict(d,title=' '))


def click(a,name):
    next(w for w in a.button if w.label==name).click().run()
    assert not a.exception


def atelier():
    a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=15).run()
    click(a,'Open Restoration Studio')
    assert a.session_state['link_id']=='AR-001'
    click(a,'Mughal folio')
    for i in range(3):
        click(a,'Next →')
    return a


@patch('core.llm_client.post')
def test_offline(post,monkeypatch):
    monkeypatch.setenv('ARTRESTORER_API_KEY','')
    a=atelier()
    click(a,'PREVIEW SAMPLE BRIEF (OFFLINE — NO LIVE AI)')
    assert a.session_state['study']['record_id']=='AR-003'
    a.radio(key='scholar').set_value('Documented Fact Only').run()
    assert not any('Reconstruction concept' in m.value for m in a.markdown)
    click(a,'Save to Conservation Journal')
    saved=a.session_state['journal_analyses'][0]
    click(a,'Continue in AI Conservation Assistant')
    assert a.session_state['active_artwork']==saved['artwork']
    assert a.session_state['route']=='assistant'
    click(a,'Symbolism interpretation')
    click(a,'Preview offline lens guide')
    click(a,'Save consultation')
    click(a,'Save full conversation')
    assert len(a.session_state['journal_conversations'])==2
    original=a.session_state['thread_id']
    click(a,'Clear context')
    assert not a.session_state['active_artwork']
    a.selectbox(key='picker').select(original).run()
    assert a.session_state['active_artwork']==saved['artwork']
    post.assert_not_called()


@patch('core.llm_client.post')
def test_connected(post,monkeypatch):
    for k,v in dict(API_URL='http://localhost:9999/v1',MODEL='test',PROVIDER='auto',API_KEY='dummy-secret').items():
        monkeypatch.setenv('ARTRESTORER_'+k,v)
    post.return_value={'choices':[{'message':{'content':'{"summary":"Brief","source_ids":["AR-003","XX"]}'}}]}
    a=atelier()
    assert post.call_count==0
    click(a,'Generate study')
    assert a.session_state['study']['answer']['dropped_source_ids']==['XX']
    click(a,'Continue in AI Conservation Assistant')
    click(a,'Use suggested question')
    click(a,'Send consultation')
    click(a,'Symbolism interpretation')
    click(a,'Send consultation')
    click(a,'Symbolism interpretation')
    click(a,'Send consultation')
    assert post.call_count==3
    click(a,'Regenerate')
    assert post.call_count==4
