"""Exact six-control codecs and scope, never FM9 address or firmware inheritance."""
from copy import deepcopy
import pytest
from fm9.protocol import decode_f32_septets
from devices.axefx3 import amp_gain_color as candidate
from tests.test_axefx3_official33_build import state


def context():
    now=state();now['bulk']['58'][0]=0
    return now


@pytest.mark.parametrize('pid,value,encoded,raw',[
    (74,0.,0.,0),(74,3.,.3,19660),(74,5.,.5,32767),(74,10.,1.,65534),
    (10,10.,.00001,0),(10,100.,.0001,21845),(10,500.,.0005,37113),(10,10000.,.01,65534),
    (39,0.,0.,0),(39,1.,1.,1),(40,1.,1.,1),(45,1.,1.,1),(78,1.,1.,1)])
def test_exact_display_set_and_bulk_domains(pid,value,encoded,raw):
    c=candidate.CANDIDATES[pid];frame=c.frame(value)
    assert frame[4]==16 and frame[5]==1 and frame[8]==58 and frame[10]==pid
    assert frame[6]==(0x52 if pid in candidate.SWITCH_IDS else 9)
    assert decode_f32_septets(frame[12:17])==pytest.approx(encoded,rel=1e-6,abs=1e-10)
    assert c.raw(value)==raw
    assert c.raw_tolerance==(0 if pid in candidate.SWITCH_IDS else 1)


@pytest.mark.parametrize('pid,bad',[(74,-.01),(74,10.01),(74,True),(74,float('nan')),
    (10,0.),(10,9.9),(10,10000.1),(10,True),(10,float('inf')),
    (39,.5),(40,-1.),(45,2.),(78,True),(39,float('nan'))])
def test_only_bounded_finite_values_and_binary_switches_are_encodable(pid,bad):
    with pytest.raises(ValueError):candidate.CANDIDATES[pid].frame(bad)


@pytest.mark.parametrize('pid,text,value,ok',[(74,'7.00',7.,True),(10,'500.0 pF',500.,True),
    (39,'ON',1.,True),(40,'Off',0.,True),(45,' on ',1.,True),(78,'OFF',0.,True),
    (39,'1',1.,False),(40,'ON',0.,False),(45,'ON later',1.,False),(78,'enabled',1.,False),
    (74,'7e9',7.,False),(74,'7 percent',7.,False),(10,'0.5 nF',500.,False),
    (74,None,7.,False),(10,'10',0.,False),(39,'OFF',False,False)])
def test_independent_display_is_exact_for_the_control_kind(pid,text,value,ok):
    assert candidate.display_matches(pid,text,value)==ok


def test_scope_does_not_cross_models_channels_chassis_or_firmware(monkeypatch):
    monkeypatch.setattr(candidate,'RELEASED',True);now=context()
    assert all(candidate.qualified(now,0,param_id=pid) for pid in candidate.CANDIDATES)
    for fault in ('model','channel','chassis','firmware','length'):
        bad=deepcopy(now);channel=0
        if fault=='model':bad['bulk']['58'][0]=14
        if fault=='channel':channel=1;bad['bulk']['58'][142]=0
        if fault=='chassis':bad['variant']='mk1'
        if fault=='firmware':bad['firmware']='33.01'
        if fault=='length':bad['bulk']['58'].pop()
        assert not any(candidate.qualified(bad,channel,param_id=pid) for pid in candidate.CANDIDATES)


def test_release_and_incomplete_per_control_qualification_fail_closed(monkeypatch):
    now=context();monkeypatch.setattr(candidate,'RELEASED',False)
    assert not candidate.qualified(now,0)
    monkeypatch.setattr(candidate,'RELEASED',True)
    monkeypatch.setattr(candidate,'QUALIFIED_CONTEXTS',{74:frozenset({(0,0)})})
    assert candidate.qualified(now,0,param_id=74)
    assert not candidate.qualified(now,0,param_id=10) and not candidate.qualified(now,0)


@pytest.mark.parametrize('pid,raw',[(39,2),(40,65534),(45,-1),(78,True),(74,65535),(10,65535)])
def test_unknown_or_reserved_current_words_are_not_silently_normalized(pid,raw,monkeypatch):
    monkeypatch.setattr(candidate,'RELEASED',True);now=context();now['bulk']['58'][pid]=raw
    assert not candidate.qualified(now,0,param_id=pid) and not candidate.qualified(now,0)
    other=10 if pid!=10 else 74
    assert candidate.qualified(now,0,param_id=other)  # Preserve unknowns, retain independent proven controls.


@pytest.mark.parametrize('channel',[-1,4,False,0.0,'A',None])
def test_strict_channel_types(channel,monkeypatch):
    monkeypatch.setattr(candidate,'RELEASED',True)
    assert not candidate.qualified(context(),channel,param_id=74)


def test_binary_reference_values_have_human_names_without_shared_mutability():
    for pid in candidate.SWITCH_IDS:
        row=candidate.reference(pid)
        assert row['allowed_values']==[0,1] and row['value_labels']=={'0':'Off','1':'On'}
        assert row['qualified_contexts']==[dict(model=m,channel=ch) for m,ch in ((0,'A'),(14,'B'),(121,'C'),(267,'D'))]
        row['value_labels']['1']='Changed';assert candidate.reference(pid)['value_labels']['1']=='On'
    cap=candidate.reference(10);assert cap['unit']=='pF' and cap['display_decimals']==1
    assert candidate.reference(74)['label']=='Normal Gain'
    with pytest.raises(ValueError):candidate.reference(True)


def test_only_measured_pairs_expand_and_normal_gain_remains_model_specific():
    now=context();pairs={(0,0),(14,1),(121,2),(267,3)}
    for model in range(336):
        for ch in range(4):
            now['bulk']['58'][ch*142]=model
            for pid in candidate.CANDIDATES:
                assert candidate.qualified(now,ch,param_id=pid)==((model,ch) in ({(0,0)} if pid==74 else pairs))
    assert candidate.reference(74)['qualified_contexts']==[dict(model=0,channel='A')]


def edit_context():
    from tests.test_axefx3_amp_extended import context as old_context
    now,maps=old_context()
    for pid,c in candidate.CANDIDATES.items():
        now['bulk']['58'][pid]=c.raw({74:5.,10:100.,40:0.,45:0.,78:0.,39:1.}[pid])
    return now,maps


def test_typed_six_change_plan_preserves_all_other_settings_and_maps():
    from devices.axefx3 import existing_controls as edits,existing_plan,existing_review
    now,maps=edit_context();rows=[r for r in edits.available(now,maps) if r['effect_id']==58 and r['param_id'] in candidate.CANDIDATES]
    assert len(rows)==6 and all(r['active_scenes']==list(range(1,9)) for r in rows)
    values={74:7.,10:500.,40:1.,45:1.,78:1.,39:0.}
    raw=dict(summary='Gain and brightness shaping without replacing or normalizing the preset.',
        changes=[dict(effect_id=58,channel='A',parameter=r['parameter'],value=values[r['param_id']],reason='Use the qualified gain/brightness control; preserve protected levels.') for r in rows],
        scene_goals=[dict(scene=n,target='Keep the original scene role with gain and brightness shaping.') for n in range(1,9)])
    plan=existing_plan.compile_design(raw,dict(state=now,maps=maps));after=deepcopy(now)
    for row in plan['changes']:
        pid=row['param_id'];c=candidate.CANDIDATES[pid];single=deepcopy(now)
        single['bulk']['58'][pid]=c.raw(row['value']);existing_review.scalar_expected(now,single,row)
        after['bulk']['58'][pid]=single['bulk']['58'][pid]
    existing_plan.expected_final(now,after,plan)
    assert after['status']==now['status'] and after['modifiers']==now['modifiers']
    assert after['bulk']['58'][21]==now['bulk']['58'][21]


@pytest.mark.parametrize('fault',['release','model','modifier','chassis'])
def test_new_controls_cannot_escape_qualification_or_overwrite_a_modifier(fault,monkeypatch):
    from devices.axefx3 import existing_controls as edits
    now,maps=edit_context()
    if fault=='release':monkeypatch.setattr(candidate,'RELEASED',False)
    if fault=='model':now['bulk']['58'][0]=14
    if fault=='chassis':now['variant']='mk1'
    if fault=='modifier':
        for slot,pid in enumerate(candidate.CANDIDATES):now['modifiers'][slot][8:10]=[58,pid]
    assert not any(r['effect_id']==58 and r['param_id'] in candidate.CANDIDATES for r in edits.available(now,maps))
    if fault=='release':
        with pytest.raises(ValueError):edits.control(58,74)
        assert edits.control(58,47).name=='DISTORT_TRIM'


@pytest.mark.parametrize('pid,value,text',[(74,7.,'7.00'),(10,500.,'500.0 pF'),(40,1.,'ON'),(45,0.,'OFF'),(78,1.,'ON'),(39,0.,'OFF')])
def test_existing_executor_checks_the_correct_independent_display_kind(pid,value,text):
    from unittest.mock import Mock
    from devices.axefx3.existing_review import verify_display
    dev=Mock();row=dict(effect_id=58,param_id=pid,value=value);dev.read_display_text.return_value=text
    verify_display(dev,row)
    dev.read_display_text.assert_called_once_with(58,pid)
    dev.read_display_text.return_value='1' if pid in candidate.SWITCH_IDS else 'wrong'
    with pytest.raises(ValueError):verify_display(dev,row)


def test_extension_addresses_are_unique_and_never_new_build_controls(monkeypatch):
    from devices.axefx3 import existing_controls as edits,official33_controls as controls,amp_extended
    assert not (set(candidate.CANDIDATES)&set(amp_extended.CANDIDATES))
    assert all((58,pid) not in controls.CONTROLS for pid in candidate.CANDIDATES)
    assert edits.amp_extension(58,74) is candidate and edits.amp_extension(58,47) is amp_extended
    assert edits.amp_extension(58,1) is None and edits.amp_extension(74,74) is None
    monkeypatch.setattr(edits,'AMP_EXTENSIONS',(candidate,candidate))
    with pytest.raises(ValueError,match='Ambiguous'):edits.control(58,74)


def test_four_pair_gain_proposal_covers_eight_scenes_without_touching_other_parameters():
    from devices.axefx3 import existing_controls as edits,existing_plan,existing_review
    now,maps=edit_context()
    for ch,model in enumerate((0,14,121,267)):
        now['bulk']['58'][ch*142]=model
        for pid,value in {74:5.,10:(100.,1000.,47.,180.)[ch],40:0.,45:0.,78:0.,39:1.}.items():
            now['bulk']['58'][ch*142+pid]=candidate.CANDIDATES[pid].raw(value)
    for m in maps:
        amp=next(b for b in m['status'] if b['effect_id']==58);amp['channel']=(m['scene']-1)//2;amp['bypassed']=False
    rows=[r for r in edits.available(now,maps) if r['effect_id']==58 and r['param_id'] in candidate.CANDIDATES]
    assert len(rows)==21 and sum(r['param_id']==74 for r in rows)==1
    assert not any(r['param_id']==74 and r['channel']!='A' for r in rows)
    values={74:7.,10:500.,40:1.,45:1.,78:1.,39:0.}
    design=dict(summary='Preserve each original amp while shaping the measured gain and brightness.',
        changes=[dict(effect_id=58,channel=r['channel'],parameter=r['parameter'],value=values[r['param_id']],reason='Shape the original channel using its qualified control.') for r in rows],
        scene_goals=[dict(scene=n,target='Keep the existing musical scene role with gain and brightness shaping.') for n in range(1,9)])
    plan=existing_plan.compile_design(design,dict(state=now,maps=maps));after=deepcopy(now)
    assert len(plan['changes'])==21
    for row in plan['changes']:
        ch='ABCD'.index(row['channel']);pid=row['param_id'];ctrl=candidate.CANDIDATES[pid]
        context=deepcopy(now);next(b for b in context['status'] if b['effect_id']==58)['channel']=ch
        single=deepcopy(context);single['bulk']['58'][ch*142+pid]=ctrl.raw(row['value'])
        existing_review.scalar_expected(context,single,row);after['bulk']['58'][ch*142+pid]=single['bulk']['58'][ch*142+pid]
    existing_plan.expected_final(now,after,plan)
    assert after['modifiers']==now['modifiers'] and after['status']==now['status']
    assert all(after['bulk']['58'][ch*142+74]==now['bulk']['58'][ch*142+74] for ch in (1,2,3))
    selected=existing_plan.editable_parameters(dict(state=now,maps=maps),[3,4])
    assert len([r for r in selected if r['effect_id']==58 and r['param_id'] in candidate.CANDIDATES])==5


@pytest.mark.parametrize('model,ch',[(14,1),(121,2),(267,3)])
def test_new_switch_contexts_still_reject_normalized_or_reserved_ordinal_words(model,ch):
    now=context();now['bulk']['58'][ch*142]=model
    for pid in candidate.SWITCH_IDS:
        now['bulk']['58'][ch*142+pid]=65534
        assert not candidate.qualified(now,ch,param_id=pid)
        now['bulk']['58'][ch*142+pid]=0
