"""New-build preparation only; synthetic tests cannot qualify hardware."""
from copy import deepcopy
import json
from types import SimpleNamespace
from unittest.mock import Mock
import threading

import pytest

from devices.axefx3 import (official33_amp_details as details, official33_build as build,
    official33_controls as controls, official33_plan as plans, official33_ops as ops,
    amp_catalog, scene_intent, scene_contract)
from tests.test_axefx3_official33_build import reg, design, state
from tests.test_axefx3_official33_api import workspace


@pytest.fixture
def candidate(monkeypatch):
    monkeypatch.setattr(details,'RELEASED',True)


def raw_detail(name='DISTORT_TRIM', value=1.1, model=0):
    raw=design(1);raw['voices'][0]['amp_model']=amp_catalog.roster(amp_catalog.FIRMWARE)[model]
    raw['voices'][0]['amp_details']=[dict(parameter=name,value=value)]
    return raw


def quiet(pid=47, channel=0, model=0):
    now=state();now['bulk']['58'][channel*142]=model
    next(b for b in now['status'] if b['effect_id']==58)['channel']=channel
    now['bulk']['58'][channel*142+21]=controls.control(58,21).raw(-18.)
    now['bulk']['42'][12]=controls.control(42,12).raw(-18.)
    return now


def test_new_path_stays_closed_without_its_own_acceptance(monkeypatch):
    monkeypatch.setattr(details,'RELEASED',False)
    assert details.reference(reg())==[]
    with pytest.raises(ValueError):plans.compile_design(reg(),raw_detail())
    with pytest.raises(ValueError):ops.Operation('amp_detail',58,47,1.1).frame(quiet())


def test_original_builds_keep_their_shape_and_scalar_surface():
    raw=design();plan=plans.compile_design(reg(),raw)
    assert plan['design']==raw and 'amp_details' not in plan
    assert len(controls.CONTROLS)==72
    assert not any(o.kind=='amp_detail' for o in build.operations(plan,state(True)))
    assert len(details.CONTROLS)==28


@pytest.mark.parametrize('name',list(details.CONTROLS))
def test_all_28_details_reuse_existing_units_and_exact_wire(candidate,name):
    extension,ctrl=details.CONTROLS[name]
    value=(ctrl.safe_low+ctrl.safe_high)/2 if ctrl.safe_low is not None else 1.
    if ctrl.ordinal:value=1.
    plan=plans.compile_design(reg(),raw_detail(name,value))
    row=plan['amp_details'][0]
    assert row['param_id']==ctrl.pid and row['label']==extension.reference(ctrl.pid)['label']
    assert plans.compile_design(reg(),json.loads(json.dumps(plan['design'])))==plan
    now=quiet(ctrl.pid);op=ops.Operation('amp_detail',58,ctrl.pid,value)
    assert op.frame(now)==ctrl.frame(value)
    after=deepcopy(now);after['bulk']['58'][ctrl.pid]=ctrl.raw(value)
    build.expected(now,after,op)
    assert build.skip(after,op)
    after['bulk']['200'][10]=1
    with pytest.raises(ValueError):build.expected(now,after,op)


@pytest.mark.parametrize('name,value',[
    ('DISTORT_TRIM',True),('DISTORT_TRIM','1.1'),('DISTORT_TRIM',float('nan')),
    ('DISTORT_TRIM',float('inf')),('DISTORT_TRIM',.49),('DISTORT_BOOST',.5),
    ('DISTORT_LEVEL',-18),('GLOBAL_GAIN',1.)])
def test_bad_values_and_arbitrary_names_cannot_compile(candidate,name,value):
    with pytest.raises(ValueError):plans.compile_design(reg(),raw_detail(name,value))


def test_no_duplicate_raw_address_or_unknown_fields(candidate):
    raw=raw_detail();raw['voices'][0]['amp_details']*=2
    with pytest.raises(ValueError):plans.compile_design(reg(),raw)
    raw=raw_detail();raw['voices'][0]['amp_details'][0]['param_id']=47
    with pytest.raises(ValueError):plans.compile_design(reg(),raw)


@pytest.mark.parametrize('variant,model',[('mk1',0),('mk2',14)])
def test_no_chassis_or_model_channel_cartesian_release(candidate,variant,model):
    with pytest.raises(ValueError):plans.compile_design(reg(variant),raw_detail(model=model))
    assert details.reference(reg('mk1'))==[]


def test_four_measured_pairs_but_only_control_specific_contexts(candidate):
    raw=design(4)
    for ch,model in enumerate((0,14,121,267)):
        raw['voices'][ch]['amp_model']=amp_catalog.roster(amp_catalog.FIRMWARE)[model]
        raw['voices'][ch]['amp_details']=[dict(parameter='DISTORT_TRIM',value=1.1)]
    plan=plans.compile_design(reg(),raw)
    assert [r['channel'] for r in plan['amp_details']]==list('ABCD')
    raw['voices'][1]['amp_details']=[dict(parameter='DISTORT_DRIVE2',value=2.)]
    with pytest.raises(ValueError):plans.compile_design(reg(),raw)


def test_details_stay_before_final_level_and_do_not_clone_to_unqualified_channels(candidate):
    raw=raw_detail();raw['voices'][0]['amp']['level']=-12.
    seq=build.operations(plans.compile_design(reg(),raw),state(True))
    indexes=[i for i,op in enumerate(seq) if op.kind=='amp_detail']
    assert len(indexes)==1
    index=indexes[0]
    assert seq[index+1]==ops.Operation('param',58,21,-12.)
    assert all(op.kind!='scene' for op in seq[:index])
    assert seq[-1]==ops.Operation('param',42,12,-6.)


@pytest.mark.parametrize('damage',['amp_live','amp_level','output','modifier','model','channel','variant','firmware'])
def test_fresh_execution_preflight_even_when_raw_value_already_matches(candidate,damage):
    now=quiet();now['bulk']['58'][47]=details.CONTROLS['DISTORT_TRIM'][1].raw(1.1)
    block=next(b for b in now['status'] if b['effect_id']==58)
    if damage=='amp_live':block['bypassed']=False
    elif damage=='amp_level':now['bulk']['58'][21]=controls.control(58,21).raw(-12.)
    elif damage=='output':now['bulk']['42'][12]=controls.control(42,12).raw(-6.)
    elif damage=='modifier':now['modifiers'][0][8:10]=[58,47]
    elif damage=='model':now['bulk']['58'][0]=14
    elif damage=='channel':block['channel']=1;now['bulk']['58'][142]=0
    elif damage=='variant':now['variant']='mk1'
    else:now['firmware']='unqualified'
    op=ops.Operation('amp_detail',58,47,1.1)
    with pytest.raises(ValueError):op.frame(now)
    with pytest.raises(ValueError):build.skip(now,op)


@pytest.mark.parametrize('pid,value,text,wrong',[(47,1.1,'1.100','1.0'),
    (40,1.,'ON','OFF'),(10,500.,'500.0 pF','500.0 Hz'),
    (6,100.,'100.0 Hz','100.0 pF'),(94,5.,'5.00 ms','5.00 Hz')])
def test_independent_displays_reuse_qualified_codecs(candidate,pid,value,text,wrong):
    dev=SimpleNamespace(read_display_text=lambda *a:text)
    build.verify_display(dev,ops.Operation('amp_detail',58,pid,value))
    dev.read_display_text=lambda *a:wrong
    with pytest.raises(ValueError):build.verify_display(dev,ops.Operation('amp_detail',58,pid,value))


def test_reference_and_contrast_only_use_explicit_comparable_values(candidate):
    reference=json.loads(plans.reference(reg()))['optional_amp_details']
    assert len(reference)==28 and all(r['qualified_contexts'] for r in reference)
    assert 'ask a clarification rather than silently dropping' in plans.SYSTEM
    raw=design(2)
    for ch,model in enumerate((0,14)):
        raw['voices'][ch]['amp_model']=amp_catalog.roster(amp_catalog.FIRMWARE)[model]
        raw['voices'][ch]['amp_details']=[dict(parameter='DISTORT_TRIM',value=1.+ch*.2)]
    plan=plans.compile_design(reg(),raw);sounds=scene_intent.scenes(plan)
    assert sounds[1]['base']['amp']['DISTORT_TRIM']==1.2
    assert any('DISTORT_TRIM' in text for text in scene_contract._changes(*sounds))
    raw['voices'][1].pop('amp_details')
    sounds=scene_intent.scenes(plans.compile_design(reg(),raw))
    assert all('DISTORT_TRIM' not in sound['base']['amp'] for sound in sounds)


def test_ambiguous_detail_write_never_retries_or_raises_output(candidate,monkeypatch):
    class Device:pass
    dev=Device();dev.reg=reg();dev.outp=Mock();dev._lock=threading.RLock();now=quiet()
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('amp_detail',58,47,1.1),ops.Operation('param',42,12,-6.)))
    reviews=build.Reviews(clock=lambda:0,pause=lambda _:None)
    proposal=reviews.prepare(dev,plans.compile_design(dev.reg,raw_detail()),deepcopy(now))
    dev.outp.send.side_effect=OSError('Injected uncertain output')
    result=reviews.send(dev,proposal['token'],True,True)
    assert not result['ok'] and result['sent']==0 and dev._official33_uncertain
    assert dev.outp.send.call_count==1


def test_expiry_after_snapshot_prevents_the_next_write(candidate,monkeypatch):
    class Device:pass
    dev=Device();dev.reg=reg();dev.outp=Mock();dev._lock=threading.RLock();now=quiet();clock=[0.]
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('amp_detail',58,47,1.1),))
    reviews=build.Reviews(clock=lambda:clock[0],pause=lambda _:None)
    proposal=reviews.prepare(dev,plans.compile_design(dev.reg,raw_detail()),deepcopy(now))
    calls=[0]
    def snapshot(_):
        calls[0]+=1
        if calls[0]>1:clock[0]=601.
        return deepcopy(now)
    monkeypatch.setattr(build,'snapshot',snapshot)
    result=reviews.send(dev,proposal['token'],True,True)
    assert not result['ok'] and result['sent']==0
    dev.outp.send.assert_not_called()


def test_normal_http_plan_and_confirmed_send_keep_the_typed_details(candidate,workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    now.clear();now.update(quiet())
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('amp_detail',58,47,1.1),))
    raw=raw_detail()
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw,clarification=None))
    # The HTTP workflow uses an injected planner and transport, not an account.
    response=client.post('/api/axefx3/plan',json=dict(prompt='One clean scene with Input Trim 1.1.',expected_preset=329,scenes=1))
    assert response.status_code==200,response.text
    proposal=response.json()
    assert proposal['amp_details'][0]['parameter']=='DISTORT_TRIM'
    assert sum(row['kind']=='amp_detail' for row in proposal['actions'])==1
    dev.outp.send.assert_not_called()
    refused=client.post('/api/axefx3/send',json=dict(token=proposal['token'],external_audio_muted=False,target_confirmed=True))
    assert refused.status_code==409
    dev.outp.send.assert_not_called()
    proposal=client.post('/api/axefx3/plan',json=dict(prompt='One clean scene with Input Trim 1.1.',expected_preset=329,scenes=1)).json()
    ctrl=details.CONTROLS['DISTORT_TRIM'][1]
    dev.outp.send.side_effect=lambda _:now['bulk']['58'].__setitem__(47,ctrl.raw(1.1))
    dev.read_display_text=lambda *a:'1.100'
    sent=client.post('/api/axefx3/send',json=dict(token=proposal['token'],external_audio_muted=True,target_confirmed=True))
    assert sent.status_code==200,sent.text
    assert sent.json()['ok'] and sent.json()['sent']==1 and not sent.json()['stored']
    assert dev.outp.send.call_count==1


def test_user_controller_revision_preserves_details_without_another_ai_call(candidate,monkeypatch):
    class Device:pass
    dev=Device();dev.reg=reg();dev.outp=Mock();dev._lock=threading.RLock();now=quiet()
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    raw=raw_detail();raw['scenes'][0]['effects']=['wah']
    reviews=build.Reviews(clock=lambda:0,pause=lambda _:None)
    proposal=reviews.prepare(dev,plans.compile_design(dev.reg,raw),deepcopy(now))
    revised=reviews.choose_controllers(dev,proposal['token'],[
        dict(target='wah',source='External 2',auto_engage='Off')])
    assert revised['amp_details']==proposal['amp_details']
    assert revised['token']!=proposal['token'] and not reviews.owns(proposal['token'])
    assert revised['design']['controllers'][0]['source']=='External 2'
    dev.outp.send.assert_not_called()
