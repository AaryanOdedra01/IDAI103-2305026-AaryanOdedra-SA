from unittest.mock import MagicMock, patch
import json
import requests
import pytest
from core import config, llm_client as client

KEY='unit-private-token'
CFG=config.Settings('http://127.0.0.1:8000/v1/chat/completions/chat/completions///','fixture',KEY)


@pytest.fixture
def transport(monkeypatch):
    factory=MagicMock()
    monkeypatch.setattr(requests,'Session',factory)
    send=factory.return_value.__enter__.return_value.post
    response=send.return_value.__enter__.return_value
    response.status_code=200
    response.iter_content.return_value=[json.dumps(dict(choices=[dict(message=dict(content='OK'))],
                                                 usage={'total_tokens':12})).encode()]
    return send,response


def test_chat(transport):
    send,_=transport
    s={}
    client.generate(CFG,'Describe',state=s,structured=False,top_p=.6,top_k=2)
    args,kw=send.call_args
    assert args[0]=='http://127.0.0.1:8000/v1/chat/completions'
    assert kw['headers']['Authorization']=='Bearer '+KEY
    assert kw['allow_redirects'] is False and kw['timeout']==(6,65)
    assert kw['json']['top_p']==.6 and 'top_k' not in kw['json']
    assert kw['json']['messages'][0]['role']=='system'
    assert client.generate(CFG,' Describe ',state=s,top_p=.6)['cached']
    client.generate(CFG,'Describe',state=s,temperature=.9)
    assert s['cache_hits']==1 and send.call_count==2 and s['total_tokens']==24
    client.test_connection(CFG,state=s)
    assert s['live_calls']==3


@pytest.mark.parametrize('status',[302,400,401,403,404,429,503])
def test_errors(transport,status):
    send,r=transport
    r.status_code=status
    r.iter_content.return_value=[json.dumps({'error':{'message':'Invalid credential '+KEY+' unit-...token'}}).encode()]
    with pytest.raises(client.ClientError) as exc:
        client.generate(CFG,'Test',state={})
    msg=str(exc.value)
    assert f'HTTP {status}' in msg and 'Invalid credential' in msg
    assert 'unit-' not in msg and 'token' not in msg
    assert send.call_count==1


def test_timeout(transport):
    transport[0].side_effect=requests.Timeout
    with pytest.raises(client.ClientError,match='Timeout'):
        client.test_connection(CFG,state={})


def test_size(transport):
    transport[1].iter_content.return_value=[b'x'*(client.LIMIT+1)]
    with pytest.raises(client.ClientError,match='too large'):
        client.test_connection(CFG,state={})


def test_history():
    rows=client.compact([dict(question='a'*600,summary='b'*900,private='omit')]*5)
    assert len(rows)==2 and len(rows[0]['summary'])==480 and 'private' not in rows[0]


def test_config(monkeypatch):
    monkeypatch.setenv('ARTRESTORER_MODEL','from-env')
    monkeypatch.delenv('ARTRESTORER_API_KEY',raising=False)
    with patch.object(config.st,'secrets',{'ARTRESTORER_MODEL':'ignored','ARTRESTORER_API_KEY':KEY}):
        cfg=config.load()
    assert cfg.model=='from-env' and cfg.api_key==KEY and KEY not in repr(cfg)


def test_remote_blocked(transport):
    with pytest.raises(ValueError):
        client.test_connection(config.Settings('https://example.org','fixture',KEY),state={})
    transport[0].assert_not_called()
