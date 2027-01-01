"""Synthetic shared-A build and host contracts, not actual AI/native acceptance."""
from copy import deepcopy
import json
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from devices.axefx3 import dynacab_build as dyna, dynacab_map as mapping
from devices.axefx3 import official33_build as build, official33_plan as plans
from devices.axefx3 import official33_ops as ops, official33_scope as scope, profile, firmware_identity
from devices.axefx3.registry import Registry
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_official33_build import design, state
from tests.test_axefx3_official33_api import workspace


def reg(variant='mk2',firmware=firmware_identity.RELEASE3302_KEY):
    value=Registry(firmware);profile.apply(value,variant);return value


def observed():
    result=state();result.update(identity=list(RELEASE3302),firmware=mapping.FIRMWARE)
    return result


def request(count=4):
    result=design(count)
    for voice in result['voices']:
        voice['cab']=dict(source='dynacab',cabinet='4x12 1960TV',microphone='Dynamic 1',position=3.,distance_cm=4.8)
    return result


@pytest.mark.parametrize('count',range(1,9))
def test_one_shared_dynacab_supports_requested_scene_counts_without_static_ir_fallback(count):
    plan=plans.compile_design(reg(),request(count));sequence=build.operations(plan,observed())
    assert len(plan['scenes'])==count
    assert all(cab['source']=='dynacab' and cab['channel']=='A' for cab in plan['cab_choices'])
    assert all('bank' not in cab and 'slot' not in cab for cab in plan['cab_choices'])
    assert all(item['cab']=='A' for item in plan['channel_mapping'])
    from devices.axefx3.scene_intent import scenes
    assert all(item['channels']['cab']==0 for item in scenes(plan))
    assert len({item['amp'] for item in plan['channel_mapping']})==min(count,4)
    assert [op.pid for op in sequence if op.kind=='dynacab']==[31,31,85,89,93,97]
    assert not any(op.kind=='cab' and op.pid in (0,4) for op in sequence)
    assert all(op.value==0 for op in sequence if op.kind=='channel' and op.eid==62)
    assert sequence[-1]==ops.Operation('param',42,12,-6.)
    assert not any(op.kind in ('store','install','nam','delete') for op in sequence)
    assert 'shared by all scenes' in ' '.join(plan['warnings'])


@pytest.mark.parametrize('variant,firmware',[
    ('mk1',mapping.FIRMWARE),('mk2',firmware_identity.RELEASE3301_KEY),('mk2','33.03')])
def test_unqualified_firmware_or_chassis_does_not_get_a_dynacab_build(variant,firmware):
    with pytest.raises(ValueError,match='Dyna-Cab'):
        plans.compile_design(reg(variant,firmware),request(1))


@pytest.mark.parametrize('fault',['mixed','different_mic','different_cab','different_position','unknown','bank','bool','units'])
def test_unsupported_designs_are_not_silently_substituted(fault):
    raw=request(2)
    if fault=='mixed':raw['voices'][1]['cab']=dict(bank=1,slot=516)
    if fault=='different_mic':raw['voices'][1]['cab']['microphone']='Ribbon'
    if fault=='different_cab':raw['voices'][1]['cab']['cabinet']='1x8 5F1 TWEED'
    if fault=='different_position':raw['voices'][1]['cab']['position']=4.
    if fault=='unknown':raw['voices'][0]['cab']['cabinet']='Unknown Cabinet'
    if fault=='bank':raw['voices'][0]['cab']['bank']=1
    if fault=='bool':raw['voices'][0]['cab']['position']=True
    if fault=='units':raw['voices'][0]['cab']['distance_cm']=25.
    with pytest.raises(ValueError):plans.compile_design(reg(),raw)


@pytest.mark.parametrize('pid,value',[(31,1),(85,31),(89,2),(93,7.5),(97,12.)])
def test_typed_frame_display_and_full_state_preservation(pid,value,monkeypatch):
    before=observed();before['bulk']['62'][31]=0 if pid==31 else 1
    op=ops.Operation('dynacab',62,pid,value)
    edit=dyna.checked(before,pid,value)
    assert op.frame(before)==edit.frame()
    after=deepcopy(before);after['bulk']['62'][pid]=edit.row.expected_word(value)
    build.expected(before,after,op)
    assert build.skip(after,op)
    text=edit.row.labels[value] if edit.row.labels else f'{value:.2f}'+(' cm' if pid==97 else '')
    build.verify_display(SimpleNamespace(read_display_text=lambda *a:text),op)
    monkeypatch.setattr(dyna.time,'sleep',lambda _:None)
    with pytest.raises(ValueError):build.verify_display(SimpleNamespace(read_display_text=lambda *a:'unknown'),op)
    after['bulk']['58'][1]+=1
    with pytest.raises(ValueError):build.expected(before,after,op)


@pytest.mark.parametrize('fault',['identity','firmware','chassis','channel','engaged','mode','level','modifier','other_slot','bool'])
def test_stale_or_unsafe_operation_context_refuses_before_frame(fault):
    now=observed();now['bulk']['62'][31]=1;pid,value=93,2.5
    if fault=='identity':now['identity']=[]
    if fault=='firmware':now['firmware']='33.03'
    if fault=='chassis':now['variant']='mk1'
    if fault=='channel':next(b for b in now['status'] if b['effect_id']==62)['channel']=1
    if fault=='engaged':next(b for b in now['status'] if b['effect_id']==62)['bypassed']=False
    if fault=='mode':now['bulk']['62'][31]=0
    if fault=='level':now['bulk']['42'][12]=48495
    if fault=='modifier':now['modifiers'][0][8:10]=[62,93]
    if fault=='other_slot':pid=94
    if fault=='bool':value=True
    with pytest.raises(ValueError):ops.Operation('dynacab',62,pid,value).frame(now)


def test_existing_shared_a_mode_is_readable_but_other_dyna_channels_stay_outside_rebuild():
    now=observed();now['bulk']['62'][31]=1
    build.prepare_base(now)
    sequence=build.operations(plans.compile_design(reg(),design(1)),now)
    assert ops.Operation('dynacab',62,31,0) in sequence
    now['bulk']['62'][137]=1
    with pytest.raises(ValueError):build.prepare_base(now)


def test_scene_verification_uses_shared_cab_a_not_the_amp_voice():
    plan=plans.compile_design(reg(),request(2));now=observed()
    # This is the ordinary scene-map contract, not a simulator write proof.
    now['scene']=2;now['scenes'][1][1]=plan['scenes'][1]
    raw=plans.Design.model_validate(plan['design']);scene=raw.scenes[1]
    for block in now['status']:
        if block['effect_id'] in (200,201):continue
        eid=block['effect_id'];block['channel']=0 if eid in (37,42,62) else scene.voice
        name=next((k for k,v in plans.EFFECTS.items() if v==eid),None)
        block['bypassed']=False if eid in (37,42,58,62) else name not in scene.effects
    build.verify_scene(now,plan,2)
    next(b for b in now['status'] if b['effect_id']==62)['channel']=1
    with pytest.raises(ValueError):build.verify_scene(now,plan,2)


@pytest.mark.parametrize('display_ok',[True,False])
def test_unchanged_dynacab_operation_still_requires_independent_display_before_success(monkeypatch,display_ok):
    class Device:pass
    dev=Device();dev.reg=reg();dev._lock=threading.RLock();dev.outp=Mock()
    dev.read_display_text=Mock(return_value='5.00' if display_ok else 'unknown')
    scope._consents[dev]=(dev.reg.firmware,'mk2')
    now=observed();now['bulk']['62'][31]=1
    now['bulk']['62'][93]=mapping.CONTROLS['position'].expected_word(5.)
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('dynacab',62,93,5.),))
    monkeypatch.setattr(dyna.time,'sleep',lambda _:None)
    reviews=build.Reviews(clock=lambda:0,pause=lambda _:None)
    proposal=reviews.prepare(dev,plans.compile_design(dev.reg,request(1)),deepcopy(now))
    result=reviews.send(dev,proposal['token'],True,True)
    assert result['ok'] is display_ok and result['sent']==0
    assert dev.read_display_text.call_count==(1 if display_ok else 3)
    dev.outp.send.assert_not_called()


def qualify_fake_workspace(workspace):
    client,dev,now,host,ai=workspace
    dev.reg=reg();now.update(identity=list(RELEASE3302),firmware=mapping.FIRMWARE)
    scope._consents[dev]=(dev.reg.firmware,'mk2')
    return client,dev,now,host,ai


def test_source_preference_reaches_ai_without_unneeded_ir_roster_or_writes(workspace):
    client,dev,now,host,ai=qualify_fake_workspace(workspace)
    def answer(prompt,state_text,reference,**kwargs):
        facts=json.loads(reference)
        assert facts['cabs']==[] and len(facts['dynacab']['cabinets'])==58
        assert facts['cabinet_source_preference']=='dynacab'
        return kwargs['validate'](dict(proposal=request(2),clarification=None))
    ai.side_effect=answer
    body=dict(prompt='An original clean and lead guitar preset using Dyna-Cab. No save.',
              expected_preset=329,scenes=2,cabinet_source='dynacab')
    response=client.post('/api/axefx3/plan',json=body)
    assert response.status_code==200,response.text
    assert response.json()['dynacab']['name']=='4x12 1960TV'
    dev.outp.send.assert_not_called()


def test_wrong_source_and_unqualified_preference_refuse_before_review(workspace):
    client,dev,now,host,ai=workspace
    body=dict(prompt='An original clean guitar preset.',expected_preset=329,scenes=1,cabinet_source='dynacab')
    response=client.post('/api/axefx3/plan',json=body)
    assert response.status_code==409 and 'Dyna-Cab' in response.text
    ai.assert_not_called();dev.outp.send.assert_not_called()
    qualify_fake_workspace(workspace)
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=design(1),clarification=None))
    response=client.post('/api/axefx3/plan',json=body)
    assert response.status_code==409 and 'no static IR substitute' in response.text
    dev.outp.send.assert_not_called()
