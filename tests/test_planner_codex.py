"""Direct CLI compatibility with no real AI calls or account access."""
from pathlib import Path

import pytest

from fm9 import ai_settings, planner


@pytest.mark.parametrize('binary_keys', [planner.CODEX_ENV_KEYS,
                                       planner.CLAUDE_ENV_KEYS,
                                       planner.GROK_ENV_KEYS])
def test_cli_environment_keeps_windows_runtime_paths(binary_keys):
    runtime = {'PATH': 'C:/bin', 'SystemRoot': 'C:/Windows',
               'ComSpec': 'C:/Windows/System32/cmd.exe',
               'USERPROFILE': 'C:/Users/Player',
               'APPDATA': 'C:/Users/Player/AppData/Roaming',
               'LOCALAPPDATA': 'C:/Users/Player/AppData/Local'}
    source = dict(runtime, UNRELATED_SECRET='must-not-travel')
    assert planner.cli_env(binary_keys, source) == runtime


def test_codex_environment_keeps_windows_paths_but_not_other_credentials(monkeypatch):
    # os.environ on Windows is case insensitive; exercise the real mapping too.
    monkeypatch.setenv('SystemRoot', 'C:/Windows')
    monkeypatch.setenv('USERPROFILE', 'C:/Users/Player')
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'private-anthropic')
    monkeypatch.setenv('OPENAI_API_KEY', 'private-api-not-cli-login')
    monkeypatch.setenv('AWS_SECRET_ACCESS_KEY', 'private-aws')
    env = planner.cli_env(planner.CODEX_ENV_KEYS)
    assert env['SystemRoot'] == 'C:/Windows'
    assert env['USERPROFILE'] == 'C:/Users/Player'
    assert not {'ANTHROPIC_API_KEY', 'OPENAI_API_KEY', 'AWS_SECRET_ACCESS_KEY'} & env.keys()


def test_explicit_codex_never_falls_back(monkeypatch):
    monkeypatch.setenv('PLANNER_BACKEND','codex')
    assert planner.candidates()==['codex']
    monkeypatch.setattr(planner,'find_codex_cli',lambda:None)
    with pytest.raises(RuntimeError,match='codex.*unavailable'):
        planner.plan('test','state','reference')
    monkeypatch.delenv('PLANNER_BACKEND')
    assert 'codex' not in planner.candidates()


def test_explicit_binary_path_is_authoritative(monkeypatch,tmp_path):
    monkeypatch.setenv('TONECOMMAND_CODEX_CLI',str(tmp_path/'missing.exe'))
    monkeypatch.setattr(planner.shutil,'which',lambda name:'other.exe')
    assert planner.find_codex_cli() is None
    binary=tmp_path/'codex.exe';binary.touch()
    monkeypatch.setenv('TONECOMMAND_CODEX_CLI',str(binary))
    assert planner.find_codex_cli()==str(binary)


def test_missing_binary_still_has_no_process_or_temporary_file_io(monkeypatch):
    def forbidden(*a,**kw):pytest.fail('Missing binary must not perform process IO')
    monkeypatch.setattr(planner.subprocess,'run',forbidden)
    monkeypatch.setattr(planner.subprocess,'Popen',forbidden)
    monkeypatch.setattr(planner,'find_codex_cli',lambda:None)
    monkeypatch.setattr(planner.tempfile,'mkstemp',forbidden)
    with pytest.raises(planner.BackendFailure,match='qualified'):
        planner._plan_via_codex('prompt','state','reference')


@pytest.mark.parametrize('stream',['plan','converse'])
def test_stop_never_falls_back_to_a_blocking_codex_run(monkeypatch,stream):
    from threading import Event
    monkeypatch.setenv('PLANNER_BACKEND','codex')
    monkeypatch.setattr(planner,'plan',lambda *a:pytest.fail('Blocking fallback'))
    monkeypatch.setattr(planner,'converse',lambda *a:pytest.fail('Blocking fallback'))
    cancel=Event();cancel.set()
    with pytest.raises(planner.PlanCancelled):
        if stream=='plan':list(planner.plan_stream('prompt','state','ref',cancel=cancel))
        else:list(planner.converse_stream([{'role':'user','content':'prompt'}],'state','ref',cancel=cancel))


def test_saved_codex_choice_and_optional_model(tmp_path,monkeypatch):
    monkeypatch.setenv('TONECOMMAND_AI_SETTINGS',str(tmp_path/'settings.json'))
    monkeypatch.setattr(ai_settings,'_APPLIED',{})
    monkeypatch.setattr(planner,'find_codex_cli',lambda:'codex.exe')
    saved=ai_settings.save({'backend':'codex','model':'chosen-model'})
    assert saved.backend=='codex' and planner.candidates()==['codex']
    assert ai_settings.planning_line()['service']=='ChatGPT via Codex CLI'
    assert ai_settings.list_models('codex')['models']==[]
    option=next(x for x in ai_settings.available_backends() if x['backend']=='codex')
    assert not option['available'] and not option['needsKey'] and not option['needsBaseUrl']
    assert 'unavailable' in ai_settings.planning_line()['problem']
    monkeypatch.setattr(planner,'find_codex_cli',lambda:None)
    assert not next(x for x in ai_settings.available_backends() if x['backend']=='codex')['available']


@pytest.mark.parametrize('stream',['plan','converse'])
def test_inflight_cancel_reaches_owned_transport_without_provider_fallback(monkeypatch,stream):
    from threading import Event
    from fm9 import codex_boundary, codex_text_runner
    cancel=Event()
    monkeypatch.setenv('PLANNER_BACKEND','codex')
    monkeypatch.setattr(planner,'find_codex_cli',lambda:'C:/qualified/codex.exe')
    calls=[]
    def stopped(*args,**kw):
        calls.append(kw)
        assert kw['cancel'] is cancel
        cancel.set()
        raise codex_boundary.BoundaryError('cancelled')
    monkeypatch.setattr(codex_text_runner,'run',stopped)
    with pytest.raises(planner.PlanCancelled):
        if stream=='plan':list(planner.plan_stream('prompt','state','ref',cancel=cancel))
        else:list(planner.converse_stream([{'role':'user','content':'prompt'}],'state','ref',cancel=cancel))
    assert len(calls)==1 and planner._CODEX_CANCEL.get() is None


def test_qualified_planner_is_available_without_changing_saved_account(tmp_path,monkeypatch):
    monkeypatch.setenv('TONECOMMAND_AI_SETTINGS',str(tmp_path/'settings.json'))
    monkeypatch.setattr(planner,'codex_status',lambda:dict(available=True,problem='',model='gpt-6.1-sol'))
    ai_settings.save({'backend':'codex'})
    before=(tmp_path/'settings.json').read_bytes()
    assert next(x for x in ai_settings.available_backends() if x['backend']=='codex')['available']
    assert ai_settings.planning_line()['problem']==''
    assert ai_settings.planning_line()['model']=='gpt-6.1-sol'
    assert (tmp_path/'settings.json').read_bytes()==before


def test_schema_rejection_is_unreadable_output_not_a_connection_failure(monkeypatch):
    from fm9 import codex_text_runner
    monkeypatch.setattr(planner,'find_codex_cli',lambda:'C:/qualified/codex.exe')
    def reject(*args,**kwargs):raise codex_text_runner.SchemaRejected('Bounded schema diagnostic')
    monkeypatch.setattr(codex_text_runner,'run',reject)
    with pytest.raises(planner.BackendFailure) as caught:
        planner._plan_via_codex('prompt','state','reference')
    assert caught.value.failure_class=='unreadable_output'
