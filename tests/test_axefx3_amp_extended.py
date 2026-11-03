"""Three exact-context extensions, no FM9 address or all-model promotion."""
from copy import deepcopy
import math
import pytest
from devices.axefx3 import amp_extended as extension,existing_controls as edits
from devices.axefx3 import existing_review,existing_plan,official33_controls as controls
from tests.test_axefx3_official33_build import state

MEASURED_PAIRS={(0,0),(14,1),(121,2),(267,3)}
SCOPE=[dict(model=model,channel='ABCD'[channel]) for model,channel in sorted(MEASURED_PAIRS)]


def context():
    now=state();now['bulk']['58'][0]=0
    for pid,c in extension.CANDIDATES.items():now['bulk']['58'][pid]=c.raw(0. if pid==97 else 1.)
    now['status'][4]['bypassed']=False
    maps=[dict(scene=n,name=f'Original {n}',status=deepcopy(now['status'])) for n in range(1,9)]
    return now,maps


def test_three_controls_are_separate_from_the_fixed_new_build_grammar():
    assert len(controls.CONTROLS)==72
    assert not any((58,pid) in controls.CONTROLS for pid in extension.CANDIDATES)
    for pid,c in extension.CANDIDATES.items():assert edits.control(58,pid)==c


@pytest.mark.parametrize('pid,value,raw',[(47,.5,22903),(47,1.,32767),(47,2.,42631),
 (77,.5,22903),(77,1.,32767),(77,1.5,38537),(97,-3.,24575),(97,0.,32767),(97,3.,40959)])
def test_native_anchor_words_and_physical_set_domains(pid,value,raw):
    from fm9.protocol import decode_f32_septets
    c=extension.CANDIDATES[pid];frame=c.frame(value)
    assert abs(c.raw(value)-raw)<=1
    assert abs(decode_f32_septets(frame[12:17])-value)<.00001
    assert frame[4]==16 and frame[6]==9 and frame[8]==58 and frame[10]==pid


@pytest.mark.parametrize('pid,value',[(47,0.),(47,2.1),(77,.4),(77,1.6),(97,-3.1),(97,3.1),(47,True),(77,float('nan')),(97,float('inf'))])
def test_outside_measured_safe_range_or_bad_value_is_not_encoded(pid,value):
    with pytest.raises(ValueError):extension.CANDIDATES[pid].frame(value)


def test_available_reference_contains_exact_names_values_and_original_scene_coverage():
    now,maps=context();rows=[r for r in edits.available(now,maps) if r['param_id'] in extension.CANDIDATES and r['effect_id']==58]
    assert len(rows)==3 and all(r['channel']=='A' and r['active_scenes']==list(range(1,9)) for r in rows)
    assert {r['parameter'] for r in rows}=={'DISTORT_TRIM','DISTORT_MVTRIM','DISTORT_HITREBLE'}
    assert {r['parameter']:r['current'] for r in rows}=={'DISTORT_TRIM':1.,'DISTORT_MVTRIM':1.,'DISTORT_HITREBLE':0.}


@pytest.mark.parametrize('fault',['mk1','firmware','model','modifier','channel'])
def test_unqualified_context_never_exposes_extended_parameters(fault):
    now,maps=context()
    if fault=='mk1':now['variant']='mk1'
    if fault=='firmware':now['firmware']='33.01'
    if fault=='model':now['bulk']['58'][0]=14
    if fault=='modifier':
        for slot,pid in enumerate(extension.CANDIDATES):now['modifiers'][slot][8:10]=[58,pid]
    if fault=='channel':
        now['bulk']['58'][142]=0  # model0/B is not implied by model0/A and model14/B.
        for m in maps:
            for b in m['status']:
                if b['effect_id']==58:b['channel']=1
    assert not any(r['effect_id']==58 and r['param_id'] in extension.CANDIDATES for r in edits.available(now,maps))


def test_release_gate_refuses_lookup_and_planning(monkeypatch):
    monkeypatch.setattr(extension,'RELEASED',False);now,maps=context()
    with pytest.raises(ValueError):edits.control(58,47)
    assert not any(r['effect_id']==58 and r['param_id'] in extension.CANDIDATES for r in edits.available(now,maps))


def test_compiled_delta_and_opaque_preservation_are_not_a_model_or_level_write():
    now,maps=context();survey=dict(state=now,maps=maps)
    raw=dict(summary='Use input trim and treble shaping without changing output or amp level.',
        changes=[dict(effect_id=58,channel='A',parameter='DISTORT_TRIM',value=1.1,reason='Slightly more preamp saturation.')],
        scene_goals=[dict(scene=n,target='Retain role with a little more saturation.') for n in range(1,9)])
    plan=existing_plan.compile_design(raw,survey);after=deepcopy(now)
    after['bulk']['58'][47]=extension.CANDIDATES[47].raw(1.1)
    existing_plan.expected_final(now,after,plan)
    existing_review.scalar_expected(now,after,plan['changes'][0])
    after['bulk']['58'][21]+=1
    with pytest.raises(ValueError):existing_review.scalar_expected(now,after,plan['changes'][0])


def test_parameter_specific_gate_rechecked_against_actual_state():
    now,maps=context();assert edits.model_supported(now,58,0,param_id=47)
    now['bulk']['58'][0]=14
    assert not edits.model_supported(now,58,0,param_id=47)
    assert edits.model_supported(now,58,0,param_id=1)  # Older measured Gain remains available.


def test_per_control_pairs_never_imply_a_model_channel_cross_product(monkeypatch):
    now,_=context()
    monkeypatch.setattr(extension,'QUALIFIED_CONTEXTS',{
        47:frozenset({(0,0),(14,1)}),77:frozenset({(0,0)}),97:frozenset({(0,0)})})
    now['bulk']['58'][142]=14
    assert extension.qualified(now,1,param_id=47)
    assert not extension.qualified(now,1,param_id=77)
    assert not extension.qualified(now,1)
    now['bulk']['58'][0]=14
    now['bulk']['58'][142]=0
    assert not extension.qualified(now,0,param_id=47)
    assert not extension.qualified(now,1,param_id=47)


@pytest.mark.parametrize('pairs',[{}, {47:frozenset({(0,0)})}])
def test_missing_control_qualification_cannot_be_bulk_qualified(monkeypatch,pairs):
    now,_=context();monkeypatch.setattr(extension,'QUALIFIED_CONTEXTS',pairs)
    assert not extension.qualified(now,0)
    assert not extension.qualified(now,0,param_id=77)


@pytest.mark.parametrize('channel',[-1,4,True,'A',0.0,None])
def test_only_strict_channel_indices_are_qualified(channel):
    now,_=context();assert not extension.qualified(now,channel,param_id=47)


@pytest.mark.parametrize('param_id',[True,47.0,'47',48,-1])
def test_only_explicit_integer_parameter_ids_are_qualified(param_id):
    now,_=context();assert not extension.qualified(now,0,param_id=param_id)
    with pytest.raises(ValueError):extension.reference(param_id)


def test_human_names_units_and_exact_contexts_reach_the_typed_plan():
    now,maps=context()
    raw=dict(summary='Keep the original sound with a little more upper-frequency detail.',
        changes=[dict(effect_id=58,channel='A',parameter='DISTORT_HITREBLE',value=1.,
                      reason='A modest treble lift without changing the output level.')],
        scene_goals=[dict(scene=n,target='Preserve role with added treble detail.') for n in range(1,9)])
    row=existing_plan.compile_design(raw,dict(state=now,maps=maps))['changes'][0]
    assert row['label']=='High Treble' and row['unit']=='dB'
    assert row['qualified_contexts']==SCOPE
    assert row['musical_purpose']==extension.reference(97)['musical_purpose']
    # A caller cannot mutate the process qualification matrix through its reference.
    row['qualified_contexts'].append(dict(model=14,channel='B'))
    assert extension.reference(97)['qualified_contexts']==SCOPE


def test_entire_amp_catalog_has_only_the_explicit_extended_control_pairs():
    now,_=context()
    for model in range(336):
        for channel in range(4):
            now['bulk']['58'][channel*142]=model
            for pid in extension.CANDIDATES:
                assert extension.qualified(now,channel,param_id=pid)==((model,channel) in MEASURED_PAIRS)


def test_four_original_channel_pairs_reach_a_single_twelve_change_plan():
    now,maps=context()
    for model,channel in MEASURED_PAIRS:
        now['bulk']['58'][channel*142]=model
        for pid,c in extension.CANDIDATES.items():
            now['bulk']['58'][channel*142+pid]=c.raw(0. if pid==97 else 1.)
    for m in maps:
        next(b for b in m['status'] if b['effect_id']==58)['channel']=(m['scene']-1)//2
    rows=[r for r in edits.available(now,maps) if r['effect_id']==58 and r['param_id'] in extension.CANDIDATES]
    assert len(rows)==12
    for row in rows:
        channel='ABCD'.index(row['channel'])
        assert row['active_scenes']==row['affected_scenes']==[channel*2+1,channel*2+2]
    raw=dict(summary='Preserve four models and all eight original scene roles with three small scalar changes per channel.',
        changes=[dict(effect_id=58,channel=r['channel'],parameter=r['parameter'],
            value={47:1.1,77:.9,97:1.}[r['param_id']],reason='Small preamp and treble adjustment; preserve protected levels.') for r in rows],
        scene_goals=[dict(scene=n,target='Keep the existing model and scene role with subtle extra drive and treble.') for n in range(1,9)])
    plan=existing_plan.compile_design(raw,dict(state=now,maps=maps))
    assert len(plan['changes'])==12 and {r['channel'] for r in plan['changes']}==set('ABCD')
    after=deepcopy(now)
    for row in plan['changes']:
        ctrl=extension.CANDIDATES[row['param_id']]
        after['bulk']['58']['ABCD'.index(row['channel'])*142+ctrl.pid]=ctrl.raw(row['value'])
    existing_plan.expected_final(now,after,plan)
    assert [after['bulk']['58'][ch*142] for ch in range(4)]==[0,14,121,267]
