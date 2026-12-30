import csv
import io
import itertools
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from streamlit.testing.v1 import AppTest
from core import evidence as ev, ui, llm_client
from core.config import Settings
from core.prompts import TEMPLATES

APP=Path(__file__).resolve().parents[1]/'app.py'
CFG=Settings('http://localhost:8100/v1','fixture')
PARAMS=dict(temperature=.3,max_tokens=850,top_p=.9)
CASE=TEMPLATES['VL-01']


def test_bank():
    assert len(TEMPLATES)>=10
    for k,v in TEMPLATES.items():
        assert v['id']==k
        assert all(v[key] for key in 'title region category artwork_context evaluation_focus v1_original v2_optimised optimisation_notes version_history'.split())
        assert [r['version'] for r in v['version_history']]==['v1.0','v2.0']
        assert all(term in v['v2_optimised'] for term in ['Documented','Speculative','Uncertainty'])


def test_empty_exports():
    assert ev.read_bundle(ev.bundle([]))==[]
    assert len(list(csv.reader(io.StringIO(ev.csv_log([])))))==1
    assert 'No recorded trials' in ev.markdown([])


def test_payload_and_cache():
    state={}
    with patch.object(llm_client,'post',return_value={'choices':[{'message':{'content':'Study [AR-999]'}}]}) as send:
        expected=ev.preview(CFG,CASE,'v1',PARAMS)
        send.assert_not_called()
        for _ in range(2):
            runs,error=ev.execute(CFG,CASE,['v1'],PARAMS,state=state)
            assert not error
        assert send.call_count==1 and send.call_args.args[1]==expected
        assert 'top_k' not in expected and 'topK' not in expected
        r=runs[0]
        assert r['cached'] and r['latency_ms'] is None and not r['usage']
        assert r['dropped_source_ids']==['AR-999']
        assert ev.read_bundle(ev.bundle(runs))[0]['imported']
        assert 'Study' in ev.markdown(runs)
        row=next(csv.DictReader(io.StringIO(ev.csv_log(runs))))
        assert row['latency_ms']==row['tokens']=='' and row['dropped']=='1'


def test_rate_limit_stops_pair():
    with patch.object(llm_client,'post',side_effect=llm_client.ClientError('HTTP 429','wait','')) as send:
        records,error=ev.execute(CFG,CASE,['v1','v2'],PARAMS,state={})
        assert not records and error.status=='HTTP 429' and send.call_count==1


@pytest.mark.parametrize('toggles',list(itertools.product([True,False],repeat=3)))
def test_preferences(toggles):
    state=dict(zip(ui.PREFERENCES,toggles))
    assert ui.preference_classes(state).split()==[k for k,v in state.items() if v]


def test_offline_lab_and_accessibility(monkeypatch):
    monkeypatch.setenv('ARTRESTORER_API_KEY','')
    with patch.object(llm_client,'post') as send:
        app=AppTest.from_file(str(APP),default_timeout=15).run()
        app.radio(key='wing').set_value('Lab & Info').run()
        assert not app.exception and app.session_state['validation_runs']==[]
        assert app.slider[-1].disabled
        app.radio(key='rooms-Lab & Info').set_value('about').run()
        for key in ui.PREFERENCES:
            app.toggle(key='about-'+key).set_value(True).run()
        app.radio(key='wing').set_value('Grand Gallery').run()
        assert not app.exception and 'large-text reduce-motion high-contrast' in app.markdown[0].value
        send.assert_not_called()


def test_blind_review():
    with patch('pages_ui.validation_lab.configured',return_value=CFG), patch.object(llm_client,'post',
            return_value={'choices':[{'message':{'content':'Test reply'}}]}) as send:
        app=AppTest.from_file(str(APP),default_timeout=20).run()
        app.radio(key='wing').set_value('Lab & Info').run()
        next(v for v in app.radio if v.label=='Prompt selection').set_value('Compare both').run()
        next(v for v in app.toggle if v.label=='Blind A/B Review').set_value(True).run()
        next(v for v in app.button if v.label=='Confirm live comparison').click().run()
        assert not app.exception and send.call_count==2
        runs=app.session_state['validation_runs']
        assert [r['letter'] for r in runs]==['A','B'] and not app.get('download_button')
        assert all(r['review'] is None for r in runs)
        for check in app.checkbox:
            check.check()
        next(v for v in app.button if v.label.startswith('Save review')).click().run()
        assert not app.exception and all(r['review'] for r in app.session_state['validation_runs'])
        assert len(app.get('download_button'))==4 and send.call_count==2


@pytest.mark.parametrize('bad',['{}','[]','broken',ev.bundle([{}])])
def test_corrupt_import(bad):
    with pytest.raises(ValueError):
        ev.read_bundle(bad)
