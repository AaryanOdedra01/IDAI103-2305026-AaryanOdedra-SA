import pytest
from core.schemas import import_journal,json_export,markdown_export,safe,parse_json


def test_fenced_and_citations():
    result=parse_json(' \x60\x60\x60json\n{"source_ids":["A","X","A"]}\n\x60\x60\x60 ',['A'])
    assert result==dict(source_ids=['A'],dropped_source_ids=['X'])


def test_roundtrip():
    old=[{'title':'A','note':'<script>'}]
    assert import_journal(json_export(old))==import_journal(old)
    assert '&lt;script&gt;' in markdown_export(old)
    assert safe('"')=='&quot;'


@pytest.mark.parametrize('bad',['{','{}','[1]',{'version':99,'entries':[]},[{'title':'','body':'x'}]])
def test_invalid(bad):
    with pytest.raises(ValueError):
        import_journal(bad)


def test_studio_preserves_only_known_citations_and_valid_swatches():
    from core.schemas import parse_studio
    study = parse_studio({
        'documented_context': 'Catalogue [AR-003, AR-999]',
        'references': [{'source_id': 'AR-003'}, {'source_id': 'AR-888'}],
        'pigment_and_materials': {'palette': [{'hex': '#ab1010'}, {'hex': 'url(x)'}]},
        'intervention_steps': [{'step': 'Make a digital copy.'}],
    }, ['AR-003'])
    assert study['documented_context'] == 'Catalogue [AR-003]'
    assert study['references'] == ['AR-003']
    assert set(study['dropped_source_ids']) == {'AR-888', 'AR-999'}
    assert study['pigment_and_materials']['palette'] == [{'hex': '#ab1010', 'name': '#ab1010'}]
    assert study['intervention_steps'][0]['rationale'] == ''


def test_complete_desk(monkeypatch):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    from core import schemas
    from pages_ui.atelier import WORKS, SAMPLE
    monkeypatch.setenv('ARTRESTORER_API_KEY','')
    a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=20).run()

    def click(label):
        next(b for b in a.button if b.label==label).click().run()
        assert not a.exception

    click('Renaissance')
    click('Inspect plate · AR-005')
    click('Save to Favourites')
    click('Open in Restoration Studio')
    assert a.session_state['link_id']=='AR-005'
    for _ in range(3):
        click('Next →')
    click(SAMPLE)
    click('Save to Conservation Journal')
    click('Continue in AI Conservation Assistant')
    click('Use suggested question')
    click('Preview offline lens guide')
    click('Save full conversation')
    a.radio(key='wing').set_value('Research').run()
    assert not a.exception
    next(c for c in a.checkbox if c.label=='Reviewed').check().run()
    next(c for c in a.text_input if c.label=='Note title').input('Test')
    next(c for c in a.text_area if c.label=='Research note').input('Body')
    click('Create note')
    saved={k:a.session_state[k] for k in schemas.JOURNAL_KEYS}
    assert all(saved.values()) and saved['journal_analyses'][0]['reviewed']
    parsed=schemas.read_desk(schemas.export_desk(saved),WORKS)
    result={}
    for _ in range(2):
        schemas.merge_desk(result,parsed)
    assert result==saved
    click('Reopen in Studio')
    assert a.session_state['study']['record_id']=='AR-005'
    click('← Edit dossier')
    a.radio(key='wing').set_value('Research').run()
    click('Continue consultation')
    assert len(a.session_state['threads'][a.session_state['thread_id']]['turns'])==1


@pytest.mark.parametrize('raw',['not JSON','[]','{"version":2}',b'\xff',
    '{"version":2,"journal_favourites":[],"journal_notes":[],"journal_analyses":[{}],"journal_conversations":[]}'])
def test_invalid_desk(raw):
    from core.schemas import read_desk
    with pytest.raises(ValueError):
        read_desk(raw,{})
