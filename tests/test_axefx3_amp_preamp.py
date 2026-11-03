"""Pure preamp candidates remain unqualified until native/editor proof."""
from copy import deepcopy
import pytest
from fm9.protocol import decode_f32_septets
from devices.axefx3 import amp_preamp as preamp
from tests.test_axefx3_official33_build import state


@pytest.mark.parametrize('pid,value,wire,raw',[
    (122,12.,12.,32767),(105,4.,4.,21845),(6,10.,10.,0),(48,2.6,.26,17039),
    (67,40000.,40000.,65534),(66,40000.,40000.,65534),(42,.155,.155,37846),
    (106,100.,1.,32767),(8,750.,750.,37619),(96,1.,1.,1),
    (122,6.,6.,16384),(122,18.,18.,49150),(105,2.,2.,7282),
    (48,2.,.2,13107),(48,4.,.4,26214),(106,50.,.5,16384),(96,0.,0.,0)])
def test_candidate_set_units_and_bulk_domains(pid,value,wire,raw):
    c=preamp.CANDIDATES[pid];frame=c.frame(value)
    assert frame[4]==16 and frame[5]==1 and frame[8]==58 and frame[10]==pid
    assert frame[6]==(0x52 if pid==96 else 9)
    assert decode_f32_septets(frame[12:17])==pytest.approx(wire,rel=1e-6)
    assert c.raw(value)==raw


@pytest.mark.parametrize('pid',list(preamp.CANDIDATES))
@pytest.mark.parametrize('value',[True,float('inf'),float('nan'),'1',None])
def test_unknown_or_nonfinite_values_are_never_settable(pid,value):
    with pytest.raises(ValueError):preamp.CANDIDATES[pid].frame(value)


@pytest.mark.parametrize('pid,bad',[(122,0.),(122,19.),(105,1.),(6,201.),(48,4.1),
    (67,9999.),(66,40001.),(42,.2),(106,101.),(8,499.),(96,.5)])
def test_candidate_probe_bounds_are_not_all_metadata_bounds(pid,bad):
    with pytest.raises(ValueError):preamp.CANDIDATES[pid].frame(bad)


@pytest.mark.parametrize('pid,text,value,match',[(122,'12.00 dB',12.,True),(105,'4.000',4.,True),
    (6,'80.0 Hz',80.,True),(48,'2.60',2.6,True),(67,'9999.8 Hz',10000.,True),
    (66,'20000 Hz',20000.,True),(42,'0.155',.1548,True),(106,'50.0 %',50.,True),
    (8,'750.0 Hz',750.,True),(96,'ON',1.,True),(96,'off',0.,True),
    (96,'1',1.,False),(96,'ON later',1.,False),(6,'80 kHz',80.,False),
    (48,'2.60 dB',2.6,False),(67,'9990 Hz',10000.,False),(42,'0.156',.1548,False),
    (106,'50 percent',50.,False),(8,None,750.,False)])
def test_independent_display_has_measured_units_and_quantization(pid,text,value,match):
    assert preamp.display_matches(pid,text,value)==match


def test_each_control_only_qualifies_its_explicit_model0_a_context():
    now=state();now['bulk']['58'][0]=0
    assert all(preamp.qualified(now,0,param_id=p) for p in preamp.CANDIDATES)
    for model in range(336):
        for channel in range(4):
            now['bulk']['58'][channel*142]=model
            assert all(preamp.qualified(now,channel,param_id=p)==((model,channel)==(0,0)) for p in preamp.CANDIDATES)


def test_per_control_context_needs_release_and_exact_firmware_and_raw_word(monkeypatch):
    now=state();now['bulk']['58'][0]=0
    monkeypatch.setattr(preamp,'RELEASED',True)
    monkeypatch.setattr(preamp,'QUALIFIED_CONTEXTS',{6:frozenset({(0,0)})})
    assert preamp.qualified(now,0,param_id=6)
    assert not preamp.qualified(now,0,param_id=8) and not preamp.qualified(now,0)
    for fault in ('firmware','variant','channel','model','raw','length'):
        bad=deepcopy(now);ch=0
        if fault=='firmware':bad['firmware']='33.01'
        if fault=='variant':bad['variant']='mk1'
        if fault=='channel':ch=1
        if fault=='model':bad['bulk']['58'][0]=14
        if fault=='raw':bad['bulk']['58'][6]=65535
        if fault=='length':bad['bulk']['58'].pop()
        assert not preamp.qualified(bad,ch,param_id=6)


def test_reference_names_only_the_measured_context():
    for pid in preamp.CANDIDATES:
        r=preamp.reference(pid);assert r['label'] and r['musical_purpose']
        assert r['qualified_contexts']==[dict(model=0,channel='A')]
    assert preamp.reference(96)['value_labels']=={'0':'Off','1':'On'}
    assert preamp.reference(106)['unit']=='%'


def edit_context():
    from tests.test_axefx3_amp_gain_color import edit_context as base
    now,maps=base()
    values={122:12.,105:4.,6:10.,48:2.6,67:40000.,66:40000.,42:.155,106:100.,8:750.,96:1.}
    for pid,value in values.items():now['bulk']['58'][pid]=preamp.CANDIDATES[pid].raw(value)
    return now,maps


def test_ten_parameter_delta_preserves_every_unrequested_word_and_scene_map():
    from devices.axefx3 import existing_controls as edits,existing_plan,existing_review
    now,maps=edit_context();rows=[r for r in edits.available(now,maps) if r['effect_id']==58 and r['param_id'] in preamp.CANDIDATES]
    assert len(rows)==10
    values={122:6.,105:2.,6:80.,48:2.,67:10000.,66:10000.,42:.125,106:50.,8:500.,96:0.}
    raw=dict(summary='Purposeful preamp shaping while preserving the existing preset.',
        changes=[dict(effect_id=58,channel='A',parameter=r['parameter'],value=values[r['param_id']],reason='Use the qualified preamp control without changing other settings.') for r in rows],
        scene_goals=[dict(scene=n,target='Keep the original scene function with preamp shaping.') for n in range(1,9)])
    p=existing_plan.compile_design(raw,dict(state=now,maps=maps));after=deepcopy(now)
    for row in p['changes']:
        c=preamp.CANDIDATES[row['param_id']];single=deepcopy(now);single['bulk']['58'][c.pid]=c.raw(row['value'])
        existing_review.scalar_expected(now,single,row);after['bulk']['58'][c.pid]=single['bulk']['58'][c.pid]
    existing_plan.expected_final(now,after,p)
    assert after['status']==now['status'] and after['modifiers']==now['modifiers']


@pytest.mark.parametrize('fault',['release','model','chassis','modifier','reserved'])
def test_no_unqualified_or_owned_preamp_target_is_offered(fault,monkeypatch):
    from devices.axefx3 import existing_controls as edits
    now,maps=edit_context()
    if fault=='release':monkeypatch.setattr(preamp,'RELEASED',False)
    if fault=='model':now['bulk']['58'][0]=14
    if fault=='chassis':now['variant']='mk1'
    for i,pid in enumerate(preamp.CANDIDATES):
        if fault=='modifier':now['modifiers'][i][8:10]=[58,pid]
        if fault=='reserved':now['bulk']['58'][pid]=65535
    assert not any(r['effect_id']==58 and r['param_id'] in preamp.CANDIDATES for r in edits.available(now,maps))
    if fault=='release':
        assert edits.control(58,74).name=='DISTORT_DRIVE2'
        with pytest.raises(ValueError):edits.control(58,6)


@pytest.mark.parametrize('pid,value,text',[(6,80.,'80.0 Hz'),(67,10000.,'9999.8 Hz'),
    (42,.125,'0.125'),(106,50.,'50.0 %'),(96,0.,'OFF')])
def test_executor_dispatches_to_the_preamp_specific_display_verifier(pid,value,text):
    from unittest.mock import Mock
    from devices.axefx3.existing_review import verify_display
    dev=Mock();row=dict(effect_id=58,param_id=pid,value=value);dev.read_display_text.return_value=text
    verify_display(dev,row)
    dev.read_display_text.return_value='ON later' if pid==96 else 'garbage'
    with pytest.raises(ValueError):verify_display(dev,row)


def test_preamp_addresses_are_unique_and_not_new_build_parameters():
    from devices.axefx3 import existing_controls as edits,official33_controls as fixed
    for pid in preamp.CANDIDATES:
        assert edits.amp_extension(58,pid) is preamp and (58,pid) not in fixed.CONTROLS
