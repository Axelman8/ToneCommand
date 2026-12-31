"""Runtime schema, routing and process boundaries, no model or account calls."""
import json
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest

from fm9 import codex_boundary as b, codex_text_runner as runner, planner
from tests.test_codex_boundary import result, events, disabled_notice


SCHEMA = dict(type='object',properties={'answer':{'type':'string'}},
    required=['answer'],additionalProperties=False)


@pytest.mark.parametrize('digest,model', sorted(runner.QUALIFIED_PROFILES))
def test_each_exact_qualified_profile_passes_without_executing_a_process(tmp_path,monkeypatch,digest,model):
    binary=tmp_path/'codex.exe';binary.write_bytes(b'synthetic-native-image')
    monkeypatch.setattr(runner,'os',SimpleNamespace(name='nt'))
    monkeypatch.setattr(runner.struct,'calcsize',lambda _:8)
    monkeypatch.setattr(runner,'_hash_binary',lambda *args:digest)
    assert runner.checked_binary(binary,model)==binary


@pytest.mark.parametrize('digest,model',[
    ('4fd2f057bad603bf53dc202457ffd0c3591de62e867a8b01e73816e3fbce5a73','gpt-6.2-sol'),
    ('ce1945eb440b5481ed1233ebaf32b7056ee7e4e452fa62ffe1cbfb26103cdee0','gpt-6.2-sol'),
    ('6f212784bac8fed8614e971c6a72e2fcbc4fdeee47fa9e2791dd5bac6bdbd1b1','gpt-6.1-sol'),
    ('4fd2f057bad603bf53dc202457ffd0c3591de62e867a8b01e73816e3fbce5a73','gpt-6.3-astra'),
    ('ce1945eb440b5481ed1233ebaf32b7056ee7e4e452fa62ffe1cbfb26103cdee0','gpt-6.3-astra'),
    ('0'*64,'gpt-6.2-sol')])
def test_known_models_and_binaries_are_not_cross_qualified(tmp_path,monkeypatch,digest,model):
    binary=tmp_path/'codex.exe';binary.write_bytes(b'synthetic-native-image')
    monkeypatch.setattr(runner,'os',SimpleNamespace(name='nt'))
    monkeypatch.setattr(runner.struct,'calcsize',lambda _:8)
    monkeypatch.setattr(runner,'_hash_binary',lambda *args:digest)
    with pytest.raises(b.BoundaryError):runner.checked_binary(binary,model)


def test_unknown_future_model_is_still_refused_before_any_binary_io(monkeypatch):
    monkeypatch.setattr(runner,'os',SimpleNamespace(name='nt'))
    monkeypatch.setattr(runner.struct,'calcsize',lambda _:8)
    monkeypatch.setattr(runner,'_hash_binary',lambda *args:pytest.fail('No binary IO for unknown model'))
    with pytest.raises(b.BoundaryError):runner.checked_binary('unused','gpt-future-unqualified')


@pytest.mark.parametrize('value',[4.3,5.6,5.3,0.3,-18.3,1e100])
def test_decimal_steps_use_exact_json_arithmetic(value):
    validator,_,_=runner._schema({'type':'number','multipleOf':0.1})
    validator.validate(value)


@pytest.mark.parametrize('value',[4.31,5.601,0.30000000000000004,-18.31])
def test_off_grid_values_are_still_rejected_without_tolerance(value):
    validator,_,_=runner._schema({'type':'number','multipleOf':0.1})
    with pytest.raises(runner.ValidationError):validator.validate(value)


def test_decimal_fix_retains_other_schema_bounds():
    validator,_,_=runner._schema({'type':'number','multipleOf':0.1,'minimum':0,'maximum':10})
    for value in (-0.1,10.1,True,'4.3'):
        with pytest.raises(runner.ValidationError):validator.validate(value)


def test_full_eight_scene_schema_accepts_valid_decimal_knobs_and_rejects_extra_fields():
    from devices.axefx3 import official33_plan,design_dialogue
    from tests.test_axefx3_official33_build import design
    raw=design(8);raw['voices'][0]['amp']['gain']=4.3
    schema=design_dialogue.schema(official33_plan.Design.model_json_schema())
    validator,_,_=runner._schema(schema)
    envelope={'proposal':raw,'clarification':None}
    validator.validate(envelope)
    raw['voices'][0]['raw_midi']='forbidden'
    with pytest.raises(runner.ValidationError):validator.validate(envelope)


def test_closed_schema_is_strict_without_mutating_caller():
    schema={'type':'object','properties':{'answer':{'type':'string','default':'x'}},'additionalProperties':False}
    validator, strict, usable=runner._schema(schema)
    assert usable and strict['required']==['answer'] and 'default' not in strict['properties']['answer']
    assert 'required' not in schema and schema['properties']['answer']['default']=='x'
    validator.validate({})


def test_open_maps_use_prompt_json_but_retain_original_validation():
    validator, _, usable=runner._schema({'type':'object','additionalProperties':{'type':'number'}})
    assert not usable
    validator.validate({'gain':4.2})
    with pytest.raises(runner.ValidationError):validator.validate({'gain':'wrong'})


def test_external_schema_reference_never_reaches_network():
    with pytest.raises(b.BoundaryError):runner._schema({'$ref':'https://invalid.example/schema'})


def test_custom_account_home_or_provider_is_not_silently_changed(tmp_path,monkeypatch):
    monkeypatch.setattr(Path,'home',classmethod(lambda cls:tmp_path))
    monkeypatch.setenv('CODEX_HOME',str(tmp_path/'elsewhere'))
    with pytest.raises(b.BoundaryError):runner.configured_model('gpt-6.1-sol')
    monkeypatch.delenv('CODEX_HOME')
    folder=tmp_path/'.codex';folder.mkdir()
    (folder/'config.toml').write_text('model="gpt-6.1-sol"\nmodel_provider="other"',encoding='utf-8')
    with pytest.raises(b.BoundaryError):runner.configured_model('gpt-6.1-sol')


@pytest.mark.parametrize('selected',['gpt-6.1-sol','gpt-6.3-astra'])
def test_saved_model_is_used_without_modifying_config(tmp_path,monkeypatch,selected):
    monkeypatch.setattr(Path,'home',classmethod(lambda cls:tmp_path))
    monkeypatch.delenv('CODEX_HOME',raising=False)
    folder=tmp_path/'.codex';folder.mkdir()
    config=folder/'config.toml';config.write_text(f'model="{selected}"\n',encoding='utf-8')
    before=config.read_bytes()
    assert runner.configured_model()==selected and config.read_bytes()==before


@pytest.fixture
def transport(monkeypatch):
    monkeypatch.delenv('TONECOMMAND_SIM',raising=False)
    monkeypatch.setattr(runner,'configured_model',lambda explicit='':explicit or 'gpt-6.1-sol')
    monkeypatch.setattr(runner,'checked_binary',lambda binary,model:Path('C:/qualified/codex.exe'))
    calls=[]

    def run(argv,**kw):
        calls.append((argv,kw))
        stream=events({'answer':'valid'});stream.insert(1,disabled_notice())
        return result(stream)

    monkeypatch.setattr(runner.process,'run',run)
    return calls


def test_candidate_uses_owned_directory_profile_stdin_and_host_schema(transport):
    answer,model=runner.run('unused','Only return data',SCHEMA,candidate=True)
    assert answer=={'answer':'valid'} and model=='gpt-6.1-sol'
    argv,kw=transport[0]
    assert 'Only return data' not in argv and b'Only return data' in kw['stdin']
    assert '--output-schema' in argv and 'code_mode_host' in argv and 'read-only' in argv
    assert 'approval_policy="never"' in argv
    assert not Path(kw['directory']).exists()
    assert 'OPENAI_API_KEY' not in kw['env'] and 'CODEX_HOME' not in kw['env']


def test_prompt_only_format_does_not_enable_tools_or_skip_validation(transport,monkeypatch):
    schema={'type':'object','properties':{'answer':{'type':'string'}}}
    assert runner.run('unused','Only data',schema,candidate=True)[0]=={'answer':'valid'}
    assert '--output-schema' not in transport[0][0] and 'code_mode_host' in transport[0][0]
    monkeypatch.setattr(runner.process,'run',lambda *a,**k:result(events({'answer':42})))
    with pytest.raises(b.BoundaryError):runner.run('unused','Only data',SCHEMA,candidate=True)


def test_cancelled_or_failed_run_is_not_admitted(transport,monkeypatch):
    stopped=Event();stopped.set()
    with pytest.raises(b.BoundaryError):runner.run('unused','Data',SCHEMA,cancel=stopped,candidate=True)
    assert not transport
    monkeypatch.setattr(runner.process,'run',lambda *a,**k:result(events({'answer':'x'}),reason='cancelled'))
    with pytest.raises(b.BoundaryError):runner.run('unused','Data',SCHEMA,candidate=True)


def test_schema_diagnostic_is_bounded_and_preserved(transport, monkeypatch):
    secret = 'do-not-include-model-content-in-error'
    schema = {'type': 'object', 'properties': {'answer': {'type': 'number'}},
        'required': ['answer'], 'additionalProperties': False}
    monkeypatch.setattr(runner.process, 'run',
        lambda *args, **kwargs: result(events({'answer': secret})))
    with pytest.raises(runner.SchemaRejected) as caught:
        runner.run('unused', 'Only data', schema, candidate=True)
    assert str(caught.value) == 'Codex answer does not satisfy the host schema: type'
    assert secret not in str(caught.value)


def test_candidate_flag_does_not_release_production(transport,monkeypatch):
    monkeypatch.setattr(b,'RELEASED',False)
    with pytest.raises(b.BoundaryError):runner.run('unused','Data',SCHEMA)
    assert not transport and not b.RELEASED


def test_simulator_cannot_accidentally_use_a_real_account(transport,monkeypatch):
    monkeypatch.setenv('TONECOMMAND_SIM','1')
    with pytest.raises(b.BoundaryError,match='simulator'):
        runner.run('unused','Data',SCHEMA,candidate=True)
    assert not transport
