"""Exact MK2 controller qualification gate; no real MIDI, desktop or accounts."""
from copy import deepcopy
from unittest.mock import Mock

import pytest
from devices.axefx3 import official33_scope as scope,official33_controllers as controls
from devices.axefx3 import official33_build as build,official33_ops as ops,firmware_identity as identity
from devices.axefx3 import official33_plan as plans,effect_capabilities
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_official33_controllers import context
from tests.test_axefx3_official33_build import design
from tests.test_axefx3_official33_api import workspace,pedal_plan,CHOICES


@pytest.fixture
def qualified(context,monkeypatch):
    dev,now,reviews,clock,operations=context
    dev.reg.firmware=identity.RELEASE3302_KEY
    now['firmware']=identity.RELEASE3302_KEY;now['identity']=list(RELEASE3302)
    dev._request=Mock(return_value=RELEASE3302)
    monkeypatch.setattr(scope,'CONTROLLERS3302',True)
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    def display(eid,pid):
        value=now['modifiers'][eid-3][pid]
        return {0:{0:'NONE',12:'External 1',13:'External 2'},10:{0:'OFF',6:'FAST POS'},17:{0:'ALL',1:'CHAN A'}}[pid].get(value)
    dev.read_display_text=Mock(side_effect=display)
    def send(message):
        for op in operations[0]:
            if op.kind=='allocate' and ops.owner(now,op.eid) is not None:continue
            if op.frame(now)!=message.bytes():continue
            if op.kind=='allocate':
                index=next(i for i,w in enumerate(now['modifiers']) if w[0]==w[8]==0)
                now['modifiers'][index]=ops.default_modifier(op.eid)
            else:now['modifiers'][ops.owner(now,op.eid)][{'source':0,'auto':10,'scope':17}[op.kind]]=op.value
            return
        raise AssertionError('No unplanned output')
    dev.outp.send.side_effect=send
    return context


@pytest.mark.parametrize('eid',[94,102,110])
@pytest.mark.parametrize('source',[12,13])
def test_source_choice_preserves_full_state_and_has_independent_display(qualified,eid,source):
    dev,now,reviews,clock,operations=qualified;before=deepcopy(now)
    ticket=reviews.prepare(dev,dict(effect_id=eid,source=source,auto_engage='Off'))
    operations[0]=reviews.pending['ops'];dev.outp.send.assert_not_called()
    result=reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)
    assert result['ok'] and not result['stored']
    assert dev.outp.send.call_count==(source!=12)
    before['modifiers'][ops.owner(before,eid)][0]=source
    assert now==before and dev.read_display_text.call_count>=3
    with pytest.raises(ValueError):reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)


@pytest.mark.parametrize('eid',[94,102,110])
def test_new_allocation_uses_native_defaults_not_a_synthesized_curve(qualified,eid):
    dev,now,reviews,clock,operations=qualified;before=deepcopy(now)
    old=ops.owner(now,eid);now['modifiers'][old]=[0]*25
    expected=deepcopy(now)
    ticket=reviews.prepare(dev,dict(effect_id=eid,source=13,auto_engage='Off'))
    assert ticket['new_binding']
    operations[0]=reviews.pending['ops']
    result=reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)
    assert result['ok'] and dev.outp.send.call_count==2
    expected['modifiers'][old]=ops.default_modifier(eid);expected['modifiers'][old][0]=13
    assert now==expected and before['bulk']==now['bulk']


@pytest.mark.parametrize('mode,value',[('Fast Pos',6),('Off',0)])
def test_wah_modes_are_formatted_and_scope_is_preserved(qualified,mode,value):
    dev,now,reviews,clock,operations=qualified
    now['modifiers'][0][10]=0 if value==6 else 6;now['modifiers'][0][17]=1
    before=deepcopy(now)
    ticket=reviews.prepare(dev,dict(effect_id=94,source=12,auto_engage=mode));operations[0]=reviews.pending['ops']
    assert reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)['ok']
    before['modifiers'][0][10]=value;assert now==before


@pytest.mark.parametrize('fault',['held','unconsented','mk1','unknown_variant','unknown_firmware','integer_flag'])
def test_other_contexts_or_a_held_feature_never_write(qualified,monkeypatch,fault):
    dev,now,reviews,clock,operations=qualified
    if fault=='held':monkeypatch.setattr(scope,'CONTROLLERS3302',False)
    elif fault=='integer_flag':monkeypatch.setattr(scope,'CONTROLLERS3302',1)
    elif fault=='unconsented':scope._consents.pop(dev,None)
    elif fault=='mk1':dev.reg.hardware_variant='mk1';now['variant']='mk1'
    elif fault=='unknown_variant':dev.reg.hardware_variant=None;now['variant']=None
    else:dev.reg.firmware='33.03';now['firmware']='33.03'
    with pytest.raises(ValueError):reviews.prepare(dev,dict(effect_id=94,source=13))
    dev.outp.send.assert_not_called()


@pytest.mark.parametrize('wrong',[None,'NONE','External 1','untrusted source'])
def test_wrong_or_missing_display_latches_after_one_delivered_set(qualified,wrong):
    dev,now,reviews,clock,operations=qualified
    original=dev.read_display_text.side_effect
    dev.read_display_text.side_effect=lambda eid,pid:wrong if pid==0 and now['modifiers'][eid-3][0]==13 else original(eid,pid)
    ticket=reviews.prepare(dev,dict(effect_id=94,source=13));operations[0]=reviews.pending['ops']
    result=reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)
    assert not result['ok'] and build.uncertain(dev) and dev.outp.send.call_count==1
    with pytest.raises(ValueError):reviews.prepare(dev,dict(effect_id=94,source=13))
    assert dev.outp.send.call_count==1


def test_planning_facts_and_typed_controller_ops_share_the_gate(qualified):
    dev,now,reviews,clock,operations=qualified
    raw=design(2);raw['scenes'][0]['effects']=['wah','volume','pitch']
    raw['controllers']=[dict(target='wah',source='External 2',auto_engage='Fast Pos'),
        dict(target='volume',source='External 1',auto_engage='Off'),dict(target='pitch',source='External 2',auto_engage='Off')]
    plan=plans.compile_design(dev.reg,raw)
    sequence=build.operations(plan,now)
    controller=[op for op in sequence if op.kind in ('source','auto','scope')]
    assert {op.eid for op in controller}=={94,102,110}
    assert ops.Operation('source',94,value=13).frame(now)[5:8]==[1,9,0]
    assert 'wah_controller' in effect_capabilities._profiles(dev.reg,'amp')
    assert 'volume_controller' in effect_capabilities._profiles(dev.reg,'amp')
    dev.reg.hardware_variant='mk1';now['variant']='mk1'
    with pytest.raises(ValueError):plans.compile_design(dev.reg,raw)
    with pytest.raises(ValueError):ops.Operation('source',94,value=13).frame(now)
    dev.outp.send.assert_not_called()


@pytest.mark.parametrize('held',[False,1])
def test_held_gate_removes_only_controller_inheritance_without_mutating_receipt(monkeypatch,held):
    from devices.axefx3 import firmware_policy
    monkeypatch.setattr(scope,'CONTROLLERS3302',True)
    accepted=firmware_policy.report(identity.RELEASE3302_KEY,'mk2')
    assert 'controller_bindings' in accepted['inherited']
    monkeypatch.setattr(scope,'CONTROLLERS3302',held)
    report=firmware_policy.report(identity.RELEASE3302_KEY,'mk2')
    assert 'controller_bindings' not in report['inherited']
    assert 'controller_bindings' in report['information_required']
    assert [n for n in accepted['inherited'] if n!='controller_bindings']==report['inherited']
    assert firmware_policy._EDGES[identity.RELEASE3302_KEY]['contracts']['modifier_layout'] is True


def test_normal_api_exposes_controller_choices_without_replanning_or_writes(workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    monkeypatch.setattr(scope,'CONTROLLERS3302',True)
    dev.reg.firmware=identity.RELEASE3302_KEY;dev._request=Mock(return_value=RELEASE3302)
    now['firmware']=identity.RELEASE3302_KEY;now['identity']=list(RELEASE3302)
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    status=client.get('/api/axefx3/state').json()
    assert status['controller_bindings_supported'] is True
    assert not status.get('nam_selection_supported')
    old=pedal_plan(workspace);before=deepcopy(now)
    response=client.post('/api/axefx3/plan/controllers',json=dict(token=old['token'],choices=CHOICES))
    assert response.status_code==200,response.text
    changed=response.json()
    assert changed['controllers_updated'] and not changed['stored']
    assert changed['design']['controllers']==CHOICES[:2]
    assert changed['design']['voices']==old['design']['voices'] and changed['design']['scenes']==old['design']['scenes']
    assert changed['token']!=old['token'] and ai.call_count==1 and now==before
    dev.outp.send.assert_not_called()
