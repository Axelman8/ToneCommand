"""Offline Drive candidate checks, not native qualification."""
from copy import deepcopy
import pytest
from devices.axefx3 import official33_drive as drive,official33_controls as c
from tests.test_axefx3_official33_build import reg,state
from tests.test_axefx3_official33_build import design
from devices.axefx3 import official33_plan as plans,official33_build as build
from devices.axefx3 import official33_ops as ops,scene_intent
from tests.test_axefx3_official33_api import workspace


@pytest.fixture
def candidate(monkeypatch):monkeypatch.setattr(drive,'RELEASED',True)


def quiet(model=8,channel=0):
    now=state();now['bulk']['42'][12]=c.control(42,12).raw(-18.)
    next(b for b in now['status'] if b['effect_id']==118)['channel']=channel
    now['bulk']['118'][channel*44]=model
    now['bulk']['118'][channel*44+3]=0
    return now


def test_roster_is_current_and_not_write_permission(monkeypatch):
    monkeypatch.setattr(drive,'RELEASED',False)
    roster=drive.catalog();assert len(roster)==87 and roster[86]=='Swedish Metal'
    assert roster[31]=='Suhr Riot Ge (L)' and roster[37]=='Suhr Riot LED (R)'
    assert drive.choices(reg())=={8:'T808 Mod'}
    with pytest.raises(ValueError):drive.Model(0).frame(quiet())


@pytest.mark.parametrize('channel',range(4))
@pytest.mark.parametrize('model',(0,1,6,8,15))
def test_model_reset_stays_within_its_one_bypassed_channel(candidate,channel,model):
    before=quiet(channel=channel);operation=drive.Model(model)
    assert operation.frame(before)[6]==9
    after=deepcopy(before);after['bulk']['118'][channel*44]=model
    after['bulk']['118'][channel*44+1]=123
    drive.expected(before,after,operation)
    after['bulk']['200'][0]+=1
    with pytest.raises(ValueError):drive.expected(before,after,operation)


@pytest.mark.parametrize('pid,value',[(1,2.3),(2,4.1),(3,1.1),(4,67.)])
def test_scalar_never_changes_a_second_surface(candidate,pid,value):
    before=quiet();op=drive.Scalar(pid,value);ctrl=op.control(before)
    assert op.frame(before)==ctrl.frame(value)
    after=deepcopy(before);after['bulk']['118'][pid]=ctrl.raw(value)
    drive.expected(before,after,op)
    after['modifiers'][0][1]=1
    with pytest.raises(ValueError):drive.expected(before,after,op)


@pytest.mark.parametrize('damage',('firmware','variant','live','output','level','modifier','model'))
def test_unqualified_or_unsafe_context_stays_closed(candidate,damage):
    now=quiet()
    if damage=='firmware':now['firmware']='unqualified'
    elif damage=='variant':now['variant']='mk1'
    elif damage=='live':next(b for b in now['status'] if b['effect_id']==118)['bypassed']=False
    elif damage=='output':now['bulk']['42'][12]=c.control(42,12).raw(-6.)
    elif damage=='level':now['bulk']['118'][3]=123
    elif damage=='modifier':now['modifiers'][0][8:10]=[118,1]
    else:now['bulk']['118'][0]=86
    with pytest.raises(ValueError):drive.Scalar(1,2.3).frame(now)


@pytest.mark.parametrize('ordinal',(True,-1,87,4,86,1.))
def test_only_the_explicit_candidate_model_set(candidate,ordinal):
    with pytest.raises(ValueError):drive.Model(ordinal).frame(quiet())


@pytest.mark.parametrize('pid,value',[(0,1.),(5,1.),(1,True),(1,float('nan')),(1,11.),(3,2.6),(4,101.)])
def test_no_raw_address_or_wrong_value(candidate,pid,value):
    with pytest.raises(ValueError):drive.Scalar(pid,value).frame(quiet())


def test_zero_can_quiet_a_model_reset_before_further_voicing(candidate):
    now=quiet();now['bulk']['118'][3]=10000
    assert drive.Scalar(3,0.).frame(now)
    with pytest.raises(ValueError):drive.Scalar(1,2.3).frame(now)
    with pytest.raises(ValueError):drive.Model(0).frame(now)


def test_old_design_shape_and_fixed_model_path_are_preserved(candidate):
    raw=design(1);plan=plans.compile_design(reg(),raw)
    assert plan['design']==raw and 'drive_ordinals' not in plan
    assert not any(op.kind.startswith('drive_') for op in build.operations(plan,state(True)))


def test_reference_contains_measured_primary_knob_names(candidate):
    import json
    reference=json.loads(plans.reference(reg()))
    assert len(reference['drive_model_choices'])==5
    rows={r['model']:r for r in reference['drive_model_controls']}
    assert rows['Rat Distortion']['tone_label']=='Filter'
    assert rows['PI Fuzz']['gain_label']=='Sustain'
    assert rows['Blues OD']['gain_label']=='Gain'
    assert rows['T808 OD']['gain_label']==rows['T808 Mod']['gain_label']=='Drive'


@pytest.mark.parametrize('model',(0,1,6,15))
def test_exact_model_grammar_and_unused_channel_clones(candidate,model):
    raw=design(1);raw['voices'][0]['drive']['model']=drive.catalog()[model]
    plan=plans.compile_design(reg(),raw)
    assert plan['design']==raw and plan['drive_ordinals']==[model]
    assert plan['drive_models'][0]['model']==drive.catalog()[model]
    assert (plan['drive_models'][0]['gain_label'],plan['drive_models'][0]['tone_label'])==drive.KNOBS[model]
    seq=build.operations(plan,state(True))
    positions=[i for i,op in enumerate(seq) if op.kind=='drive_model']
    assert len(positions)==4
    for index in positions:
        assert seq[index].value==model
        assert seq[index-1]==ops.Operation('param',118,3,0.)
        assert seq[index+1]==ops.Operation('drive_param',118,3,0.)
        assert [op.pid for op in seq[index+2:index+6]]==[1,2,4,3]
    assert seq[-1]==ops.Operation('param',42,12,-6.)


@pytest.mark.parametrize('model',('Swedish Metal','rat distortion','Rat Distortion ',True,0))
def test_catalog_does_not_authorize_other_or_malformed_models(candidate,model):
    raw=design(1);raw['voices'][0]['drive']['model']=model
    with pytest.raises(ValueError):plans.compile_design(reg(),raw)


def test_mk1_and_unreleased_keep_the_previous_model_only(candidate,monkeypatch):
    raw=design(1);raw['voices'][0]['drive']['model']='Rat Distortion'
    with pytest.raises(ValueError):plans.compile_design(reg('mk1'),raw)
    monkeypatch.setattr(drive,'RELEASED',False)
    with pytest.raises(ValueError):plans.compile_design(reg(),raw)
    raw['voices'][0]['drive']['model']='T808 Mod'
    assert plans.compile_design(reg(),raw)['design']==raw


@pytest.mark.parametrize('operation',(
    ops.Operation('drive_model',58,value=0),ops.Operation('drive_model',118,1,0),
    ops.Operation('drive_param',118,5,1.),ops.Operation('drive_param',58,1,1.)))
def test_no_typed_operation_address_escape(candidate,operation):
    with pytest.raises(ValueError):operation.frame(quiet())


def test_omitted_default_and_explicit_default_are_the_same_sound(candidate):
    raw=design(2);raw['voices'][1]=deepcopy(raw['voices'][0])
    raw['voices'][1]['drive']['model']='T808 Mod'
    raw['scenes'][1]['effects']=['drive']
    sounds=scene_intent.scenes(plans.compile_design(reg(),raw))
    assert sounds[0]['effects']==sounds[1]['effects']
    raw['voices'][1]['drive']['model']='Rat Distortion'
    sounds=scene_intent.scenes(plans.compile_design(reg(),raw))
    assert sounds[0]['effects']['drive']!=sounds[1]['effects']['drive']


def test_display_required_even_when_scalar_is_skipped(candidate):
    from types import SimpleNamespace
    now=quiet();ctrl=c.control(118,1);now['bulk']['118'][1]=ctrl.raw(2.3)
    operation=ops.Operation('drive_param',118,1,2.3)
    assert build.skip(now,operation)
    build.verify_display(SimpleNamespace(read_display_text=lambda *a:'2.300'),operation)
    with pytest.raises(ValueError):
        build.verify_display(SimpleNamespace(read_display_text=lambda *a:'5.000'),operation)
    next(b for b in now['status'] if b['effect_id']==118)['bypassed']=False
    with pytest.raises(ValueError):build.skip(now,operation)


def test_http_review_and_send_use_typed_selected_model(candidate,workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    now.clear();now.update(quiet())
    raw=design(1);raw['voices'][0]['drive']['model']='Rat Distortion'
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw,clarification=None))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('drive_model',118,value=0),))
    body=dict(prompt='One scene using Rat Distortion.',expected_preset=329,scenes=1)
    response=client.post('/api/axefx3/plan',json=body)
    assert response.status_code==200,response.text
    proposal=response.json()
    assert proposal['drive_ordinals']==[0]
    assert proposal['actions']==[dict(kind='drive_model',eid=118,pid=0,value=0,text='')]
    dev.outp.send.assert_not_called()
    response=client.post('/api/axefx3/send',json=dict(token=proposal['token'],external_audio_muted=False,target_confirmed=True))
    assert response.status_code==409
    dev.outp.send.assert_not_called()
    proposal=client.post('/api/axefx3/plan',json=body).json()
    dev.outp.send.side_effect=lambda _:now['bulk']['118'].__setitem__(0,0)
    response=client.post('/api/axefx3/send',json=dict(token=proposal['token'],external_audio_muted=True,target_confirmed=True))
    assert response.status_code==200,response.text
    assert response.json()['ok'] and response.json()['sent']==1 and not response.json()['stored']
    assert dev.outp.send.call_count==1


def test_controller_revision_preserves_selected_models(candidate,monkeypatch):
    import threading
    from unittest.mock import Mock
    class Device:pass
    dev=Device();dev.reg=reg();dev.outp=Mock();dev._lock=threading.RLock();now=quiet()
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    raw=design(1);raw['voices'][0]['drive']['model']='PI Fuzz'
    raw['scenes'][0]['effects'].append('wah')
    reviews=build.Reviews(clock=lambda:0,pause=lambda _:None)
    proposal=reviews.prepare(dev,plans.compile_design(dev.reg,raw),deepcopy(now))
    revised=reviews.choose_controllers(dev,proposal['token'],[
        dict(target='wah',source='External 2',auto_engage='Off')])
    assert revised['drive_ordinals']==[1] and revised['design']['voices'][0]['drive']['model']=='PI Fuzz'
    assert not reviews.owns(proposal['token'])
    dev.outp.send.assert_not_called()


def test_ambiguous_drive_write_stops_without_retry_or_output_raise(candidate,monkeypatch):
    import threading
    from unittest.mock import Mock
    class Device:pass
    dev=Device();dev.reg=reg();dev.outp=Mock();dev._lock=threading.RLock();now=quiet()
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('drive_model',118,value=0),ops.Operation('param',42,12,-6.)))
    raw=design(1);raw['voices'][0]['drive']['model']='Rat Distortion'
    reviews=build.Reviews(clock=lambda:0,pause=lambda _:None)
    proposal=reviews.prepare(dev,plans.compile_design(dev.reg,raw),deepcopy(now))
    dev.outp.send.side_effect=OSError('Injected uncertain transport')
    result=reviews.send(dev,proposal['token'],True,True)
    assert not result['ok'] and result['sent']==0 and dev._official33_uncertain
    assert dev.outp.send.call_count==1


@pytest.mark.parametrize('count,seconds',[(1,600),(300,600),(846,1692),(1000,1800)])
def test_explicit_review_deadline_scales_but_stays_bounded(candidate,monkeypatch,count,seconds):
    import threading
    from unittest.mock import Mock
    class Device:pass
    dev=Device();dev.reg=reg();dev.outp=Mock();dev._lock=threading.RLock();now=quiet();clock=[17.]
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('drive_param',118,1,2.3),)*count)
    reviews=build.Reviews(clock=lambda:clock[0],pause=lambda _:None)
    proposal=reviews.prepare(dev,plans.compile_design(dev.reg,design(1)),deepcopy(now))
    assert proposal['expires_in']==seconds and reviews.pending['expires']==17.+seconds
    clock[0]=17.+seconds
    with pytest.raises(ValueError):reviews.send(dev,proposal['token'],True,True)
    dev.outp.send.assert_not_called()
