from core.schemas import parse_assistant,parse_studio,placard_html,report_markdown

def test_partial():
    result=parse_assistant('\x60\x60\x60json\n{"direct_answer":"Note [AR-009]", "references":["AR-003","AR-004"]}\n\x60\x60\x60',['AR-003'])
    assert result['source_ids']==['AR-003']
    assert set(result['dropped_source_ids'])=={'AR-004','AR-009'}
    assert result['direct_answer'].strip()=='Note'
    assert len(result['suggested_followups'])==2
    assert result['uncertainties_and_limitations']


def test_print():
    answer=parse_studio({'summary':'Hello <script>', 'intervention_steps':None,
                         'pigment_and_materials':{'palette':[{'hex':'bad'}]}})
    assert not answer['pigment_and_materials']['palette']
    record=dict(mode='Offline',answer=answer,artwork=dict(title='A <b>',artist='Unknown',period='1930',materials='Ink'))
    for output in (placard_html(record),report_markdown(record)):
        assert 'Hello &lt;script&gt;' in output and '<b>' not in output.replace('<b>Unknown','')
