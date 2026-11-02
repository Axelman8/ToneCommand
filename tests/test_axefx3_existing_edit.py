"""Scalar delta contract, shared channels and complete opaque preservation."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from devices.axefx3 import existing_review as reviews,existing_plan as plan,existing_controls as controls,existing_state
from tests.test_axefx3_existing_state import rig


def design():
    return dict(summary='Dark bluesrock with the existing amp voices and effects preserved.',
        changes=[dict(effect_id=58,channel=ch,parameter='DISTORT_DRIVE',value=value,
            reason='Purposeful bluesrock saturation, keeping the existing model and level.') for ch,value in [('A',4.8),('B',5.2)]],
        scene_goals=[dict(scene=n,target='Warmer bluesrock body with the existing scene role retained.') for n in range(1,9)])


@pytest.fixture
def flow(rig,monkeypatch):
    dev,now,sent=rig;monkeypatch.setattr(reviews,'RELEASED',True)
    manager=reviews.Reviews(clock=lambda:0,pause=lambda _:None)
    capture=manager.scan(dev,expected_preset=323,external_audio_muted=True,target_confirmed=True)
    return manager,dev,now,sent,capture


def wire(dev,now,raw,corrupt=False,bad_display=False):
    old=dev.outp.send;steps=[]
    addresses={tuple(controls.control(c['effect_id'],1).frame(c['value'])):c for c in raw['changes']}
    displays={}
    def send(message):
        frame=tuple(message.bytes())
        if frame not in addresses:return old(message)
        c=addresses[frame];eid=c['effect_id'];pid=1;ch=next(b['channel'] for b in now['status'] if b['effect_id']==eid)
        now['bulk'][str(eid)][ch*controls.stride(eid)+pid]=controls.control(eid,pid).raw(c['value'])
        if corrupt:now['bulk']['83'][0]+=1
        displays[eid,pid]=str(c['value'] if not bad_display else 99.)
        steps.append((eid,ch,pid))
    dev.outp.send=send;dev.read_display_text=lambda eid,pid:displays[eid,pid]
    return steps


def test_review_shows_actual_shared_scene_impact_and_preserves_opaque_blocks(flow):
    manager,dev,now,sent,capture=flow;before=deepcopy(now)
    proposal=manager.prepare(dev,capture['token'],design())
    assert proposal['mode']=='existing33' and len(proposal['changes'])==2
    assert proposal['changes'][0]['affected_scenes']==[1,3,5,7]
    assert proposal['changes'][1]['affected_scenes']==[2,4,6,8]
    assert now==before and manager.pending and proposal['name']=='Preserved reference'
    assert 'All non-proposed parameter words' in proposal['preserved']


def test_end_to_end_delta_only_and_all_eight_original_maps_are_verified(flow):
    manager,dev,now,sent,capture=flow;before=deepcopy(now);raw=design()
    proposal=manager.prepare(dev,capture['token'],raw);steps=wire(dev,now,raw)
    result=manager.send(dev,proposal['token'],True,True)
    assert result['ok'] and result['sent']==2 and result['scene_maps_verified']==8 and not result['stored']
    assert steps==[(58,0,1),(58,1,1)] and now['scene']==2
    plan.expected_final(before,now,proposal)
    assert not manager.pending and not manager.capture
    with pytest.raises(ValueError):manager.send(dev,proposal['token'],True,True)


@pytest.mark.parametrize('bad',['missing','unused','modifier','allocated_none','duplicate','no_op','coverage','amp_level','output','model','nonfinite','out_of_bounds'])
def test_invalid_deltas_fail_before_any_set(flow,bad):
    manager,dev,now,sent,capture=flow;raw=design();first=raw['changes'][0]
    if bad=='missing':first['effect_id']=59
    if bad=='unused':first['channel']='C'
    if bad in ('modifier','allocated_none'):
        now['modifiers'][0][0]=12 if bad=='modifier' else 0;now['modifiers'][0][8:10]=[58,1]
        manager.capture['state']=deepcopy(now)
    if bad=='duplicate':raw['changes'].append(deepcopy(first))
    if bad=='no_op':first['value']=0.
    if bad=='coverage':raw['changes']=raw['changes'][:1]
    if bad=='amp_level':first['parameter']='DISTORT_LEVEL';first['value']=-18.
    if bad=='output':first['effect_id']=42;first['parameter']='OUTPUT_LEVEL';first['value']=-6.
    if bad=='model':first['parameter']='TYPE';first['value']=13.
    if bad=='nonfinite':first['value']=float('nan')
    if bad=='out_of_bounds':first['value']=11.
    before=deepcopy(now);count=len(sent)
    with pytest.raises(ValueError):manager.prepare(dev,capture['token'],raw)
    assert now==before and len(sent)==count


@pytest.mark.parametrize('consent',[(False,True),(True,False)])
def test_send_requires_both_fresh_consents(flow,consent):
    manager,dev,now,sent,capture=flow;proposal=manager.prepare(dev,capture['token'],design());before=deepcopy(now)
    with pytest.raises(ValueError):manager.send(dev,proposal['token'],*consent)
    assert now==before and not manager.pending


@pytest.mark.parametrize('corrupt,bad_display',[(True,False),(False,True)])
def test_failure_latches_after_one_scalar_without_retry_or_rollback(flow,corrupt,bad_display):
    manager,dev,now,sent,capture=flow;raw=design();proposal=manager.prepare(dev,capture['token'],raw)
    steps=wire(dev,now,raw,corrupt,bad_display)
    result=manager.send(dev,proposal['token'],True,True)
    assert not result['ok'] and len(steps)==1 and result['sent']==1
    assert dev._official33_uncertain and not manager.pending


def test_manual_change_after_survey_invalidates_review_before_writes(flow):
    manager,dev,now,sent,capture=flow;proposal=manager.prepare(dev,capture['token'],design())
    now['bulk']['83'][0]+=1;count=len(sent)
    with pytest.raises(ValueError,match='changed'):manager.send(dev,proposal['token'],True,True)
    assert len(sent)==count and not manager.pending


def test_existing_values_outside_build_limits_are_not_normalized(flow):
    manager,dev,now,sent,capture=flow
    now['bulk']['42'][12]=52427;now['bulk']['58'][142+21]=49806
    manager.capture['state']=deepcopy(now)
    original=deepcopy(now);raw=design();p=manager.prepare(dev,capture['token'],raw);wire(dev,now,raw)
    assert manager.send(dev,p['token'],True,True)['ok']
    assert now['bulk']['42']==original['bulk']['42']
    assert now['bulk']['58'][142+21]==original['bulk']['58'][142+21]


def test_qualified_reverb2_does_not_promote_other_models_or_instances(flow,monkeypatch):
    manager,dev,now,sent,capture=flow
    assert controls.reverb_candidate(14).eid==67
    with pytest.raises(ValueError):controls.control(67,13)
    monkeypatch.setattr(controls,'REVERB2_MODEL10_RELEASED',False)
    with pytest.raises(ValueError):controls.control(67,14)
    assert not controls.model_supported(now,67,0)


def test_edit_ranges_do_not_inherit_wider_raw_codec_bounds():
    for eid,pid,bad in [(66,1,11.),(70,2,2500.),(118,3,2.6),(54,10,6.1),(50,0,6.1),(46,1,11.)]:
        with pytest.raises(ValueError):controls.control(eid,pid).validate(bad)


def test_inconsistent_channel_layout_never_gains_scalar_write_permission(flow):
    manager,dev,now,sent,capture=flow
    next(b for b in now['status'] if b['effect_id']==58)['channels_supported']=2
    assert not controls.model_supported(now,58,0)


def test_failed_scan_reference_discards_context_and_latches(rig,monkeypatch):
    dev,now,sent=rig;monkeypatch.setattr(reviews,'RELEASED',True)
    manager=reviews.Reviews(clock=lambda:0,pause=lambda _:None)
    with monkeypatch.context() as patch:
        def fail(*args):raise ValueError('reference construction failed')
        patch.setattr(controls,'available',fail)
        with pytest.raises(ValueError):manager.scan(dev,expected_preset=323,external_audio_muted=True,target_confirmed=True)
    assert dev._official33_uncertain and manager.capture is None and manager.pending is None
    count=len(sent)
    with pytest.raises(ValueError):manager.scan(dev,expected_preset=323,external_audio_muted=True,target_confirmed=True)
    assert len(sent)==count


@pytest.mark.parametrize('stage',['recall','capture'])
def test_expiry_during_recall_or_preflight_sends_no_scalar(flow,monkeypatch,stage):
    manager,dev,now,sent,capture=flow;raw=design()
    proposal=manager.prepare(dev,capture['token'],raw);steps=wire(dev,now,raw)
    clock=[0.];after_recall=[];transition=existing_state.transition;snapshot=existing_state.snapshot
    manager.clock=lambda:clock[0]
    def move(*args,**kwargs):
        value=transition(*args,**kwargs);after_recall.append(True)
        if stage=='recall':clock[0]=600.
        return value
    def read(*args,**kwargs):
        value=snapshot(*args,**kwargs)
        if stage=='capture' and after_recall:clock[0]=600.
        return value
    monkeypatch.setattr(existing_state,'transition',move);monkeypatch.setattr(existing_state,'snapshot',read)
    result=manager.send(dev,proposal['token'],True,True)
    assert not result['ok'] and result['sent']==0 and not steps
    assert dev._official33_uncertain and manager.capture is None and manager.pending is None
