"""Explicit scene scope never grants channel copying or collateral changes."""
from copy import deepcopy
import json
import pytest
from devices.axefx3 import existing_plan as plan,existing_review
from tests.test_axefx3_existing_edit import flow,rig,design,wire
from tests.test_axefx3_existing_api import api,scan,body


def scoped_design():
    raw=design();raw['changes']=raw['changes'][:1]
    raw['scene_goals']=[g for g in raw['scene_goals'] if g['scene'] in (1,3,5,7)]
    return raw


@pytest.mark.parametrize('value',[[],[0],[9],[True],[1.0],['1'],[2,1],[1,1],'1',False])
def test_host_scope_is_strict_and_never_silently_sorted_or_expanded(value):
    with pytest.raises(ValueError):plan.selected_scenes(value)


def test_scope_has_backward_compatible_default_and_independent_lists():
    first=plan.selected_scenes();first.pop()
    assert plan.selected_scenes()==list(range(1,9))
    assert plan.selected_scenes((2,4))==[2,4]


def test_subset_accepts_only_isolated_shared_channel_and_keeps_all_maps(flow):
    manager,dev,now,sent,capture=flow;before=deepcopy(now);raw=scoped_design()
    p=manager.prepare(dev,capture['token'],raw,target_scenes=[1,3,5,7])
    assert p['target_scenes']==[1,3,5,7] and len(p['scenes'])==8
    assert p['changes'][0]['affected_scenes']==[1,3,5,7]
    steps=wire(dev,now,raw);result=manager.send(dev,p['token'],True,True)
    assert result['ok'] and result['sent']==1 and result['scene_maps_verified']==8
    assert steps==[(58,0,1)] and not result['stored']
    plan.expected_final(before,now,p)
    assert now['bulk']['58'][142:]==before['bulk']['58'][142:]


def test_one_scene_can_use_an_independently_existing_channel_without_copying(flow):
    manager,dev,now,sent,capture=flow;cap=deepcopy({k:v for k,v in manager.capture.items() if k!='device'})
    # Synthetic scene1 owns Amp C; the rest keep original A/B. No hardware action.
    for b in cap['maps'][0]['status']:
        if b['effect_id']==58:b['channel']=2
    raw=scoped_design();raw['changes'][0]['channel']='C';raw['scene_goals']=raw['scene_goals'][:1]
    assert plan.compile_design(raw,cap,[1])['target_scenes']==[1]


def test_unselected_bypassed_scene_still_protects_shared_channel(flow):
    manager,dev,now,sent,capture=flow;cap=manager.capture;raw=scoped_design()
    raw['scene_goals']=raw['scene_goals'][:1]
    for m in cap['maps'][1:]:
        for b in m['status']:
            if b['effect_id']==58:b['bypassed']=True
    assert not plan.editable_parameters(cap,[1])
    with pytest.raises(ValueError,match='unselected'):plan.compile_design(raw,cap,[1])


@pytest.mark.parametrize('fault',['extra_goal','missing_goal','outside_channel','no_active_change'])
def test_scope_violation_fails_before_any_scalar(flow,fault):
    manager,dev,now,sent,capture=flow;raw=scoped_design();before=deepcopy(now);count=len(sent)
    if fault=='extra_goal':raw['scene_goals'].append(dict(scene=8,target='Not chosen'))
    if fault=='missing_goal':raw['scene_goals'].pop()
    if fault=='outside_channel':raw['changes'][0]['channel']='B'
    if fault=='no_active_change':
        for m in manager.capture['maps']:
            for b in m['status']:
                if b['effect_id']==58:b['bypassed']=True
    with pytest.raises(ValueError):manager.prepare(dev,capture['token'],raw,target_scenes=[1,3,5,7])
    assert now==before and len(sent)==count


def test_altering_review_scope_is_detected_before_scalar_set(flow):
    manager,dev,now,sent,capture=flow
    p=manager.prepare(dev,capture['token'],scoped_design(),target_scenes=[1,3,5,7]);count=len(sent)
    manager.pending['plan']['target_scenes']=[1]
    with pytest.raises(ValueError):manager.send(dev,p['token'],True,True)
    assert len(sent)==count and manager.pending is None


def test_api_selected_scope_reaches_ai_and_review_without_writes(api):
    client,dev,now,sent,host,ai=api;capture=scan(client);before=deepcopy(now);count=len(sent)
    ai.side_effect=lambda *a,**kw:kw['validate'](scoped_design())
    response=client.post('/api/axefx3/existing/plan',json={**body(capture),'target_scenes':[1,3,5,7]})
    assert response.status_code==200,response.text
    facts=json.loads(ai.call_args.args[2]);p=response.json()
    assert facts['target_scenes']==[1,3,5,7] and facts['scene_maps_verified']==8
    assert all(set(r['affected_scenes'])<={1,3,5,7} for r in facts['editable_parameters'])
    assert p['target_scenes']==[1,3,5,7] and now==before and len(sent)==count
    wire(dev,now,scoped_design())
    result=client.post('/api/axefx3/send',json=dict(token=p['token'],external_audio_muted=True,target_confirmed=True)).json()
    assert result['ok'] and result['sent']==1 and result['scene_maps_verified']==8


@pytest.mark.parametrize('targets',[[True],[],[0],[9],[2,1],[1,1],['1'],[1.0]])
def test_api_invalid_scope_does_not_call_ai_or_send(api,targets):
    client,dev,now,sent,host,ai=api;capture=scan(client);before=deepcopy(now);count=len(sent)
    result=client.post('/api/axefx3/existing/plan',json={**body(capture),'target_scenes':targets})
    assert result.status_code in (409,422) and now==before and len(sent)==count
    ai.assert_not_called()


def test_clarification_cannot_change_scope_without_starting_a_new_conversation(api):
    client,dev,now,sent,host,ai=api;capture=scan(client)
    question=dict(message='These scenes share Amp A.',questions=[dict(id='scope',text='Include the other shared scenes?',suggestions=[])])
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=None,clarification=question))
    request={**body(capture),'target_scenes':[1]}
    q=client.post('/api/axefx3/existing/plan',json=request).json();assert q['needs_clarification']
    before=ai.call_count
    result=client.post('/api/axefx3/existing/plan',json={**request,'target_scenes':[1,3,5,7],
        'dialogue_token':q['dialogue_token'],'answers':[dict(id='scope',text='Yes')]})
    assert result.status_code==409 and ai.call_count==before
