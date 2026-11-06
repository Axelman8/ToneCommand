"""Normal request/review/send boundaries with fake ports and a fake AI only."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
import threading
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from devices.axefx3 import tone_ui,official33_build as build,official33_controls as controls
from tests.test_axefx3_official33_build import reg,state,design


@pytest.fixture
def workspace(monkeypatch):
    monkeypatch.setattr(controls,'RELEASED',True)
    class Device:pass
    dev=Device();dev.reg=reg();dev._lock=threading.RLock();dev.outp=Mock();now=state()
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    host=SimpleNamespace(_lock=threading.RLock(),_settings_lock=threading.Lock(),_gig_mode={'on':False},
        _plan_revisions={},_audition={'open':False},device_context=lambda:SimpleNamespace(kind='axefx3',adapter=dev))
    monkeypatch.setattr(tone_ui.ai_settings,'apply_to_env',lambda:None)
    monkeypatch.setenv('PLANNER_BACKEND','cli');monkeypatch.setattr(tone_ui.planner,'candidates',lambda:['cli'])
    ai=Mock(side_effect=lambda *a,**kw:kw['validate'](dict(proposal=design(),clarification=None)))
    monkeypatch.setattr(tone_ui.planner,'plan',ai)
    dev.test_clock=[0.]
    original_init=build.Reviews.__init__
    monkeypatch.setattr(build.Reviews,'__init__',lambda self:original_init(self,clock=lambda:dev.test_clock[0]))
    app=FastAPI();tone_ui.register(app,host)
    with TestClient(app) as client:yield client,dev,now,host,ai


BODY=dict(prompt='Create 8 scenes with four distinct channel voices, AMP/CAB and effects.',expected_preset=329,scenes=4)


def test_current_profile_exposes_eight_scenes_without_generic_write_capability(workspace):
    client,dev,now,host,ai=workspace
    response=client.get('/api/axefx3/state');assert response.status_code==200,response.text
    data=response.json();assert data['official33_supported'] and data['request_scene_limit']==8
    assert data['profile']['bounded_write_supported'] and not data['profile']['write_supported']
    assert not dev.reg.params and not data.get('nam_selection_supported')


def test_fx3_status_surfaces_selected_planner_hold_without_ai_or_writes(workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    status=dict(backend='codex',service='ChatGPT via Codex CLI',model='configured default',
        problem='Tool-free planning is not qualified; no fallback.')
    monkeypatch.setattr(tone_ui.ai_settings,'planning_line',lambda:deepcopy(status))
    response=client.get('/api/axefx3/state')
    assert response.status_code==200 and response.json()['planning']==status
    assert response.json()['connected']
    ai.assert_not_called();dev.outp.send.assert_not_called()
    host.device_context=lambda:SimpleNamespace(kind='fm9',adapter=None)
    disconnected=client.get('/api/axefx3/state').json()
    assert disconnected['connected'] is False and disconnected['planning']==status
    ai.assert_not_called();dev.outp.send.assert_not_called()


def test_incomplete_existing_grid_remains_visible_without_invented_route(workspace):
    client,dev,now,host,ai=workspace
    now['grid']=[dict(row=0,col=0,effect_id=58,cable_in_mask=0)]
    data=client.get('/api/axefx3/state').json()
    assert data['connected'] and data['navigation_supported']
    assert data['route']==data['route_blocks']==[] and data['route_problem']
    dev.outp.send.assert_not_called()


def test_unknown_existing_inventory_has_readonly_navigation_not_false_disconnect(workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    def blocked(_):raise ValueError('Existing block outside the bounded route')
    monkeypatch.setattr(build,'snapshot',blocked)
    monkeypatch.setattr(tone_ui.navigation,'snapshot',lambda _:dict(preset=(326,'Reference NAM'),scene=2,
        scene_names=now['scenes'],grid=[],blocks=[],bulk={},modifiers=[]))
    response=client.get('/api/axefx3/state');assert response.status_code==200,response.text
    data=response.json();assert data['connected'] and data['navigation_supported'] and data['preset']==326
    assert data['route']==[] and 'outside' in data['route_problem']
    dev.outp.send.assert_not_called()


def test_text_count_and_effects_reach_the_real_grammar_not_old_core(workspace):
    client,dev,now,host,ai=workspace
    response=client.post('/api/axefx3/plan',json=BODY);assert response.status_code==200,response.text
    plan=response.json();assert plan['mode']=='official33' and len(plan['scenes'])==8
    assert len(plan['design']['voices'])==4 and len(plan['required_route'])==14
    assert 'Required scene count: 8' in ai.call_args.args[0]
    dev.outp.send.assert_not_called()


def test_wrong_ai_scene_count_is_not_silently_truncated(workspace):
    client,dev,now,host,ai=workspace
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=design(1),clarification=None))
    response=client.post('/api/axefx3/plan',json=BODY)
    assert response.status_code==409 and 'scene count' in response.text
    dev.outp.send.assert_not_called()


def test_explicit_form_count_wins_over_incidental_per_voice_count(workspace):
    client,dev,now,host,ai=workspace
    body={**BODY,'prompt':'Create an eight-scene preset. Each voice serves two scenes.',
        'scenes':8,'resolution':{'scene_count_override':True}}
    response=client.post('/api/axefx3/plan',json=body);assert response.status_code==200,response.text
    assert 'Required scene count: 8' in ai.call_args.args[0]
    dev.outp.send.assert_not_called()


def test_guessed_external_source_is_refused_before_send(workspace):
    client,dev,now,host,ai=workspace
    raw=design();raw['controllers']=[dict(target='wah',source='External 2',auto_engage='Off')];raw['scenes'][0]['effects'].append('wah')
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw,clarification=None))
    refused=client.post('/api/axefx3/plan',json=BODY);assert refused.status_code==409
    assert 'do not guess' in refused.text;dev.outp.send.assert_not_called()
    accepted=client.post('/api/axefx3/plan',json={**BODY,'prompt':BODY['prompt']+' Wah on External 2.'})
    assert accepted.status_code==200,accepted.text
    dev.outp.send.assert_not_called()


def test_ai_clarification_does_not_authorize_any_device_write(workspace):
    client,dev,now,host,ai=workspace
    question=dict(message='A filter wah does not raise pitch.',questions=[dict(id='meaning',text='Filter wah or octave pitch pedal?',suggestions=['Filter wah','Octave pitch pedal'])])
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=None,clarification=question))
    result=client.post('/api/axefx3/plan',json=BODY).json()
    assert result['needs_clarification'] and 'token' not in result
    dev.outp.send.assert_not_called()


@pytest.mark.parametrize('target,field',[('wah','wah_source'),('volume','volume_source'),('pitch','pitch_source')])
def test_explicit_target_source_is_binding_not_just_a_general_permission(workspace,target,field):
    client,dev,now,host,ai=workspace
    raw=design();raw['controllers']=[dict(target=target,source='External 1',auto_engage='Off')];raw['scenes'][0]['effects'].append(target)
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw,clarification=None))
    body={**BODY,field:'External 2','wah_auto_engage':'Off'}
    refused=client.post('/api/axefx3/plan',json=body);assert refused.status_code==409 and 'user-selected' in refused.text
    raw['controllers'][0]['source']='External 2'
    accepted=client.post('/api/axefx3/plan',json=body);assert accepted.status_code==200,accepted.text
    assert 'per effect' in ai.call_args.args[0];dev.outp.send.assert_not_called()


def test_wah_form_choice_does_not_authorize_an_unrequested_volume_binding(workspace):
    client,dev,now,host,ai=workspace
    raw=design();raw['controllers']=[dict(target='wah',source='External 2',auto_engage='Off'),dict(target='volume',source='External 2',auto_engage='Off')]
    raw['scenes'][0]['effects']+=['wah','volume']
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw,clarification=None))
    refused=client.post('/api/axefx3/plan',json={**BODY,'wah_source':'External 2','wah_auto_engage':'Off'})
    assert refused.status_code==409 and 'do not guess' in refused.text
    accepted=client.post('/api/axefx3/plan',json={**BODY,'wah_source':'External 2','wah_auto_engage':'Off','volume_source':'External 2'})
    assert accepted.status_code==200,accepted.text;dev.outp.send.assert_not_called()


@pytest.mark.parametrize('change',[{'mode':'nam'},{'nam_slot':250},{'source_kind':'rig'}])
def test_unmeasured_structured_routes_never_call_ai_or_native(workspace,change):
    client,dev,now,host,ai=workspace
    assert client.post('/api/axefx3/plan',json={**BODY,**change}).status_code==409
    ai.assert_not_called();dev.outp.send.assert_not_called()


def test_discard_and_stale_state_consume_their_review(workspace):
    client,dev,now,host,ai=workspace
    plan=client.post('/api/axefx3/plan',json=BODY).json();now['scenes'][7][1]='Changed'
    assert client.post('/api/axefx3/send',json=dict(token=plan['token'],external_audio_muted=True,target_confirmed=True)).status_code==409
    dev.outp.send.assert_not_called()
    plan=client.post('/api/axefx3/plan',json=BODY).json();client.post('/api/axefx3/discard',json={})
    assert client.post('/api/axefx3/send',json=dict(token=plan['token'],external_audio_muted=True,target_confirmed=True)).status_code==409
    dev.outp.send.assert_not_called()


def pedal_plan(workspace):
    client,dev,now,host,ai=workspace
    raw=design();raw['scenes'][0]['effects']+=['wah','volume','pitch']
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw,clarification=None))
    response=client.post('/api/axefx3/plan',json=BODY)
    assert response.status_code==200,response.text
    return response.json()


CHOICES=[dict(target='wah',source='External 2',auto_engage='Fast Pos'),
         dict(target='volume',source='External 1',auto_engage='Off'),
         dict(target='pitch',source=None,auto_engage='Off')]


def test_proposal_pedal_choices_recompile_without_ai_or_device_writes(workspace):
    client,dev,now,host,ai=workspace
    old=pedal_plan(workspace);before=deepcopy(now)
    response=client.post('/api/axefx3/plan/controllers',json=dict(token=old['token'],choices=CHOICES))
    assert response.status_code==200,response.text
    revised=response.json()
    assert revised['token']!=old['token'] and revised['controllers_updated'] and not revised['stored']
    assert revised['design']['voices']==old['design']['voices']
    assert revised['design']['scenes']==old['design']['scenes']
    assert revised['design']['summary']==old['design']['summary']
    assert revised['design']['controllers']==CHOICES[:2]
    assert revised['controller_decisions']==dict(wah='External 2',volume='External 1',pitch='keep')
    assert now==before and ai.call_count==1
    dev.outp.send.assert_not_called()
    refused=client.post('/api/axefx3/send',json=dict(token=old['token'],external_audio_muted=True,target_confirmed=True))
    assert refused.status_code==409;dev.outp.send.assert_not_called()


@pytest.mark.parametrize('choices',[CHOICES[:1],CHOICES+[CHOICES[0]],
    [CHOICES[0],CHOICES[0],CHOICES[2]],
    [CHOICES[0],dict(target='volume',source='External 1',auto_engage='Fast Pos'),CHOICES[2]]])
def test_incomplete_duplicate_or_unsupported_pedal_choices_never_write(workspace,choices):
    client,dev,now,host,ai=workspace;old=pedal_plan(workspace)
    response=client.post('/api/axefx3/plan/controllers',json=dict(token=old['token'],choices=choices))
    assert response.status_code in (409,422);dev.outp.send.assert_not_called();assert ai.call_count==1


@pytest.mark.parametrize('damage',['preset','modifier','discard','firmware','token','expired','uncertain','gig'])
def test_pedal_revision_requires_current_review_and_unchanged_device(workspace,damage,monkeypatch):
    client,dev,now,host,ai=workspace;old=pedal_plan(workspace)
    if damage=='preset':now['preset'][0]=323
    elif damage=='modifier':now['modifiers'][2][1]=1
    elif damage=='discard':client.post('/api/axefx3/discard',json={})
    elif damage=='firmware':dev.reg.firmware='unmeasured'
    elif damage=='token':old['token']='wrong-controller-review-token'
    elif damage=='expired':dev.test_clock[0]=old['expires_in']+1.
    elif damage=='uncertain':dev._official33_uncertain=True
    else:host._gig_mode['on']=True
    response=client.post('/api/axefx3/plan/controllers',json=dict(token=old['token'],choices=CHOICES))
    assert response.status_code in (409,423),response.text
    dev.outp.send.assert_not_called();assert ai.call_count==1


def test_incompatible_auto_wah_can_be_corrected_without_revoicing(workspace):
    client,dev,now,host,ai=workspace
    raw=design();raw['scenes'][0]['effects'].append('wah');raw['scenes'][1]['effects'].append('wah')
    raw['voices'][1]['wah']['frequency_max']=3000.
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw,clarification=None))
    old=client.post('/api/axefx3/plan',json=BODY).json()
    choice=dict(target='wah',source='External 2',auto_engage='Fast Pos')
    refused=client.post('/api/axefx3/plan/controllers',json=dict(token=old['token'],choices=[choice]))
    assert refused.status_code==409 and 'shared wah' in refused.text
    choice['auto_engage']='Off'
    corrected=client.post('/api/axefx3/plan/controllers',json=dict(token=old['token'],choices=[choice]))
    assert corrected.status_code==200,corrected.text
    assert corrected.json()['design']['voices']==raw['voices']
    dev.outp.send.assert_not_called();assert ai.call_count==1
