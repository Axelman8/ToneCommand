"""No real HTTP, key, process, signal or MIDI in normal-stop policy tests."""
from pathlib import Path
from types import SimpleNamespace
import io
import pytest
from tools import stop_tonecommand as close


def test_local_binary_http_response_has_no_proxy_redirect_or_locale_decoding(monkeypatch):
    calls=[]
    def build(*handlers):
        assert len(handlers)==2 and handlers[0].proxies=={}
        assert isinstance(handlers[1],close.NoRedirect)
        def opened(request,timeout):
            calls.append((request,timeout))
            return io.BytesIO('{"detail":"caf\u00e9"}'.encode('utf-8'))
        return SimpleNamespace(open=opened)
    monkeypatch.setattr(close,'build_opener',build)
    assert close.local('/api/controllers/disconnect',{},'synthetic-key')=={'detail':'caf\u00e9'}
    request,timeout=calls[0]
    assert request.full_url=='http://127.0.0.1:8909/api/controllers/disconnect'
    assert request.get_method()=='POST' and request.data==b'{}' and timeout==15
    assert request.get_header('X-tonecommand-key')=='synthetic-key'


@pytest.mark.parametrize('body',[b'[]',b' '* (4*1024*1024+1)],ids=['array','oversize'])
def test_local_http_response_stays_bounded_and_object_only(monkeypatch,body):
    monkeypatch.setattr(close,'build_opener',lambda *a:SimpleNamespace(open=lambda *a,**k:io.BytesIO(body)))
    with pytest.raises(RuntimeError):close.local('/api/axefx3/state')


@pytest.fixture
def fixture(tmp_path):
    root=tmp_path/'checkout with spaces'
    root.mkdir()
    state=dict(workspace=dict(contract='fx3-workspace-20261012',source_root=str(root),pid=123,revision='frozen'))
    owner=dict(pid=123,parent=124,listener=123,command=f'"{root / ".venv/Scripts/python.exe"}" -m server')
    calls=[];signals=[];waits=[]
    def read(path,body=None,key=None):
        calls.append((path,body,key))
        return state if path=='/api/axefx3/state' else dict(connected=False)
    return SimpleNamespace(root=root,state=state,owner=owner,calls=calls,signals=signals,waits=waits,read=read,
        info=lambda _:owner,signal=lambda *ids:signals.append(ids),wait=lambda *ids:waits.append(ids) or True)


def run(f,**changes):
    args=dict(read=f.read,info=f.info,signal=f.signal,wait=f.wait,key='synthetic-key')
    return close.stop(f.root,**dict(args,**changes))


def test_only_verified_owner_is_disconnected_then_normally_closed(fixture):
    f=fixture
    result=run(f)
    assert result['completed'] and result['normal_ctrl_c'] and not result['forced'] and not result['hardware_written']
    assert f.signals==f.waits==[(123,124)]
    assert f.calls==[('/api/axefx3/state',None,None),
        ('/api/controllers/disconnect',{},'synthetic-key'),('/api/controllers/state',None,None)]


@pytest.mark.parametrize('fault',['root','contract','pid_bool','pid_zero','listener','parent_command','parent_bool'])
def test_foreign_or_unverified_owner_gets_no_disconnect_or_signal(fixture,fault):
    f=fixture
    if fault=='root':f.state['workspace']['source_root']=str(f.root/'different')
    if fault=='contract':f.state['workspace']['contract']='unknown'
    if fault=='pid_bool':f.state['workspace']['pid']=True
    if fault=='pid_zero':f.state['workspace']['pid']=0
    if fault=='listener':f.owner['listener']=999
    if fault=='parent_command':f.owner['command']='python.exe something_else.py'
    if fault=='parent_bool':f.owner['parent']=True
    with pytest.raises(RuntimeError):run(f)
    assert f.calls==[('/api/axefx3/state',None,None)] and not f.signals and not f.waits


@pytest.mark.parametrize('connected',[True,None,0])
def test_unconfirmed_disconnect_never_sends_a_stop_signal(fixture,connected):
    f=fixture
    def read(path,body=None,key=None):
        return f.read(path,body,key) if path=='/api/axefx3/state' else dict(connected=connected)
    with pytest.raises(RuntimeError):run(f,read=read)
    assert not f.signals and not f.waits


def test_changed_parent_after_disconnect_is_not_signalled(fixture):
    f=fixture;calls=[]
    def info(pid):
        calls.append(pid)
        return dict(f.owner,parent=125) if len(calls)>1 else f.owner
    with pytest.raises(RuntimeError):run(f,info=info)
    assert not f.signals and not f.waits


def test_failed_normal_close_has_no_forced_or_repeated_fallback(fixture):
    f=fixture
    with pytest.raises(RuntimeError,match='no forced fallback'):run(f,wait=lambda *ids:False)
    assert f.signals==[(123,124)]


def test_ambiguous_console_refusal_is_not_retried(fixture):
    f=fixture
    def refuse(*ids):raise RuntimeError('Unknown console owners')
    with pytest.raises(RuntimeError,match='Unknown console'):run(f,signal=refuse)
    assert not f.signals and not f.waits


def test_local_stop_requests_refuse_redirects():
    with pytest.raises(RuntimeError,match='must not redirect'):close.NoRedirect().redirect_request()


def test_local_transport_rejects_non_object_response(monkeypatch):
    monkeypatch.setattr(close,'build_opener',lambda *args:SimpleNamespace(open=lambda *a,**k:io.BytesIO(b'[]')))
    with pytest.raises(RuntimeError,match='response shape'):close.local('/api/axefx3/state')
