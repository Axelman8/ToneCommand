"""Offline boundaries, no credentials, real AI, server, accounts or MIDI."""
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import BaseModel, ConfigDict, model_validator
from fm9 import codex_boundary as boundary


class Answer(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    proposal: dict | None
    clarification: str | None

    @model_validator(mode='after')
    def exclusive(self):
        if (self.proposal is None) == (self.clarification is None):
            raise ValueError('Exactly one decision')
        return self


def validated(raw):return Answer.model_validate(raw).model_dump()


def events(answer=None):
    answer = answer or dict(proposal={'name':'A test'}, clarification=None)
    return [dict(type='thread.started',thread_id='offline'),dict(type='turn.started'),
            dict(type='item.completed',item=dict(id='message',type='agent_message',text=json.dumps(answer))),
            dict(type='turn.completed',usage=dict(input_tokens=1,output_tokens=1))]


def result(values=None, **kw):
    raw='\n'.join(json.dumps(value) for value in (values or events())).encode()
    return boundary.Result(1,kw.get('reason','exit'),kw.get('returncode',0),kw.get('stdout',raw),b'')


@pytest.mark.parametrize('answer',[
    dict(proposal={'name':'Clean'},clarification=None),
    dict(proposal=None,clarification='Which expression controller do you prefer?')])
def test_only_host_validated_plan_or_question_is_returned(answer):
    assert boundary.decode(result(events(answer)),validated)==answer


@pytest.mark.parametrize('kind',['command_execution','file_change','mcp_tool_call','web_search',
    'tool_call','dynamic_tool_call','request_user_input','plan_update','future_unknown'])
def test_any_tool_or_unknown_item_is_refused_without_semantic_callback(kind):
    stream=events();stream.insert(2,dict(type='item.started',item=dict(type=kind,command='UNTRUSTED')))
    check=Mock()
    with pytest.raises(boundary.BoundaryError,match='tool-bearing'):boundary.decode(result(stream),check)
    check.assert_not_called()


@pytest.mark.parametrize('damage',['missing_end','early_end','second_turn','second_answer','after_end','unknown_event','failed_turn','nonobject'])
def test_no_partial_mixed_or_ambiguous_stream_is_a_plan(damage):
    stream=events()
    if damage=='missing_end':stream.pop()
    elif damage=='early_end':stream[1]=dict(type='turn.completed')
    elif damage=='second_turn':stream.insert(2,dict(type='turn.started'))
    elif damage=='second_answer':stream.insert(3,stream[2])
    elif damage=='after_end':stream.append(stream[2])
    elif damage=='unknown_event':stream[2]=dict(type='injected.event')
    elif damage=='failed_turn':stream[-1]=dict(type='turn.failed',error={'message':'secret'})
    else:stream[2]=[]
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(stream),validated)


@pytest.mark.parametrize('text',['{"proposal":null,"proposal":{},"clarification":null}',
    '{"proposal":{"gain":NaN},"clarification":null}',
    '{"proposal":{"gain":1e9999},"clarification":null}',
    '```json\n{}\n```','[]','true','{"proposal":{},"clarification":"both"}',
    '{"proposal":null,"clarification":null}',
    '{"proposal":{},"clarification":null,"raw_sysex":[1,2,3]}'])
def test_strict_response_and_host_schema(text):
    stream=events();stream[2]['item']['text']=text
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(stream),validated)


def test_duplicate_event_keys_and_non_utf8_are_not_repaired():
    for raw in (b'{"type":"thread.started","type":"turn.completed"}',b'\xff'):
        with pytest.raises(boundary.BoundaryError):boundary.decode(result(stdout=raw),validated)


@pytest.mark.parametrize('reason',['timeout','cancelled','output_limit','stream_error'])
def test_failed_process_never_becomes_a_valid_reply(reason):
    check=Mock()
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(reason=reason),check)
    check.assert_not_called()


def test_mandatory_validator_and_bounds():
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(),None)
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(),lambda _:[])
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(stdout=b'x'*(boundary.MAX_OUTPUT+1)),validated)


def test_successful_text_never_overrides_a_failed_exit_or_startup_error():
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(returncode=1),validated)
    stream=events();stream.insert(1,dict(type='item.completed',item=dict(type='error',message='Startup error')))
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(stream),validated)


def disabled_notice():
    return dict(type='item.completed',item=dict(id='notice',type='error',message=boundary.DISABLED_HOST_NOTICE))


def test_exact_sdk_nonfatal_capability_notice_requires_explicit_recording():
    stream=events();stream.insert(1,disabled_notice());notices=[]
    assert boundary.decode(result(stream),validated,record_notice=notices.append)['proposal']=={'name':'A test'}
    assert notices==[dict(kind='code_mode_disabled',message=boundary.DISABLED_HOST_NOTICE)]
    with pytest.raises(boundary.BoundaryError):boundary.decode(result(stream),validated)


def test_measured_optional_warning_severity_keeps_the_same_recording_contract():
    stream=events();notice=disabled_notice();notice['item']['severity']='warning'
    stream.insert(1,notice);notices=[]
    assert boundary.decode(result(stream),validated,record_notice=notices.append)['proposal']=={'name':'A test'}
    assert notices==[dict(kind='code_mode_disabled',message=boundary.DISABLED_HOST_NOTICE)]
    with pytest.raises(boundary.BoundaryError):
        boundary.decode(result(stream),validated)


@pytest.mark.parametrize('severity',['error','fatal','info','WARNING',None,True,0,{},[]])
def test_other_severities_do_not_turn_a_startup_error_into_a_valid_answer(severity):
    stream=events();notice=disabled_notice();notice['item']['severity']=severity
    stream.insert(1,notice);check=Mock()
    with pytest.raises(boundary.BoundaryError):
        boundary.decode(result(stream),check,record_notice=[].append)
    check.assert_not_called()


@pytest.mark.parametrize('damage',['text','extra','late','fatal','duplicate','failed_turn'])
def test_warning_severity_never_waives_existing_notice_and_completion_checks(damage):
    stream=events();notice=disabled_notice();notice['item']['severity']='warning'
    stream.insert(1,notice)
    if damage=='text':notice['item']['message']='Different warning'
    elif damage=='extra':notice['item']['source']='unqualified'
    elif damage=='late':stream[1],stream[2]=stream[2],stream[1]
    elif damage=='fatal':stream[1]=dict(type='error',message=boundary.DISABLED_HOST_NOTICE)
    elif damage=='duplicate':stream.insert(2,notice)
    else:stream[-1]=dict(type='turn.failed',error=dict(message='Failed'))
    check=Mock()
    with pytest.raises(boundary.BoundaryError):
        boundary.decode(result(stream),check,record_notice=[].append)
    check.assert_not_called()


@pytest.mark.parametrize('damage',['duplicate','after_start','after_end','different_message',
    'extra_field','missing_id','fatal_event','failed_turn','missing_completion','bad_exit'])
def test_notice_does_not_weaken_failure_or_phase_contract(damage):
    stream=events();notice=disabled_notice();kw={}
    if damage=='duplicate':stream[1:1]=[notice,notice]
    elif damage=='after_start':stream.insert(2,notice)
    elif damage=='after_end':stream.append(notice)
    else:
        stream.insert(1,notice)
        if damage=='different_message':notice['item']['message']+=' Extra'
        elif damage=='extra_field':notice['item']['command']='untrusted'
        elif damage=='missing_id':del notice['item']['id']
        elif damage=='fatal_event':stream[1]=dict(type='error',message=boundary.DISABLED_HOST_NOTICE)
        elif damage=='failed_turn':stream[-1]=dict(type='turn.failed',error=dict(message='Failed'))
        elif damage=='missing_completion':stream.pop()
        else:kw['returncode']=1
    with pytest.raises(boundary.BoundaryError):
        boundary.decode(result(stream,**kw),validated,record_notice=[].append)


def test_deep_nested_json_is_refused_before_host_validation():
    stream=events();stream[2]['item']['text']='{"proposal":'+('[ '*70)+'0'+(' ]'*70)+',"clarification":null}'
    check=Mock()
    with pytest.raises(boundary.BoundaryError,match='nesting'):boundary.decode(result(stream),check)
    check.assert_not_called()


def test_child_environment_does_not_carry_keys_or_home_overrides():
    source=dict(PATH='safe',SystemRoot='windows',USERPROFILE='player',
        OPENAI_API_KEY='synthetic-private',ANTHROPIC_API_KEY='synthetic-private',
        CODEX_HOME='override',HOME='override',NODE_OPTIONS='--require injected',
        PYTHONPATH='injected',HTTP_PROXY='http://untrusted')
    assert boundary.environment(source)==dict(PATH='safe',SystemRoot='windows',USERPROFILE='player')


@pytest.mark.parametrize('model',['--unsafe','x\n-c','x y','',True])
def test_model_is_data_not_an_argument_escape(tmp_path,model):
    with pytest.raises(boundary.BoundaryError):
        boundary.command(tmp_path/'codex.exe',tmp_path,tmp_path/'schema.json',model)


def test_fixed_child_profile_preserves_model_and_uses_stdin(tmp_path):
    args=boundary.command(tmp_path/'codex.exe',tmp_path,tmp_path/'schema.json','explicit-model')
    assert args[args.index('--model')+1]=='explicit-model' and args[-1]=='-'
    assert '--ignore-user-config' in args and '--ignore-rules' not in args
    assert '--ephemeral' in args and 'read-only' in args
    assert not any('dangerously' in arg for arg in args)
    assert '--output-schema' in args and 'hooks' in args and 'shell_tool' in args


def test_real_host_fx3_decision_validation_still_refuses_unsupported_data():
    from devices.axefx3 import official33_plan as plan
    from tests.test_axefx3_official33_build import design,reg
    raw=design(1)
    def host(answer):
        decision=Answer.model_validate(answer)
        if decision.proposal is not None:plan.compile_design(reg(),decision.proposal)
        return decision.model_dump()
    assert boundary.decode(result(events(dict(proposal=raw,clarification=None))),host)['proposal']==raw
    raw['voices'][0]['drive']['model']='UNVERIFIED MODEL'
    with pytest.raises(boundary.BoundaryError):
        boundary.decode(result(events(dict(proposal=raw,clarification=None))),host)
