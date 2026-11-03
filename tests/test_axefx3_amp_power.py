"""Power-amp codecs need explicit context qualification, not catalog offsets."""
from copy import deepcopy
import pytest
from fm9.protocol import decode_f32_septets
from devices.axefx3 import amp_power as power
from tests.test_axefx3_official33_build import state


@pytest.mark.parametrize('pid,value,wire,raw',[(24,2.,.02,13107),(25,.5,.5,22903),
    (29,150.,150.,31268),(31,10.,.00001,21845),(46,1.,1.,43689),(51,.5,.5,0),
    (127,.5,.5,0),(114,50.,.5,16384),(94,2.,.002,9864)])
def test_measured_physical_set_and_bulk_values(pid,value,wire,raw):
    c=power.CANDIDATES[pid];f=c.frame(value)
    assert f[4:12]==[16,1,9,0,58,0,pid,0]
    assert decode_f32_septets(f[12:17])==pytest.approx(wire,rel=1e-6)
    assert c.raw(value)==raw


@pytest.mark.parametrize('pid',list(power.CANDIDATES))
@pytest.mark.parametrize('value',[0.,True,False,None,'1',float('inf'),float('nan')])
def test_unmeasured_zero_and_untyped_or_nonfinite_values_refused(pid,value):
    with pytest.raises(ValueError):power.CANDIDATES[pid].frame(value)


@pytest.mark.parametrize('pid,value',[(24,1.9),(24,4.1),(25,.49),(25,2.1),(29,149.),(29,351.),
    (31,101.),(46,.9),(46,4.1),(51,2.1),(127,2.1),(114,49.),(114,151.),(94,1.9),(94,10.1)])
def test_only_bounded_measured_ranges_are_exposed(pid,value):
    with pytest.raises(ValueError):power.CANDIDATES[pid].frame(value)


@pytest.mark.parametrize('pid,text,value',[(24,'2.00',2.),(25,'0.500',.5),(29,'150.00 Hz',150.),
    (31,'10.0 pF',10.),(46,'1.000',1.),(51,'0.500',.5),(127,'0.500',.5),(114,'50.0 %',50.),(94,'2.00 ms',2.)])
def test_independent_display_matches_the_actual_unit(pid,text,value):
    assert power.display_matches(pid,text,value)
    assert not power.display_matches(pid,text+' unexpected',value)
    assert not power.display_matches(pid,None,value)


@pytest.mark.parametrize('pid,text,value',[(25,'0.500 Hz',.5),(31,'0.01 nF',10.),(94,'0.002 s',2.),
    (114,'0.5',50.),(24,'0.02',2.),(46,'1.0 dB',1.),(127,'0.5 ohm',.5)])
def test_wire_units_do_not_masquerade_as_display_units(pid,text,value):
    assert not power.display_matches(pid,text,value)


def test_explicit_model0_a_context_only_with_release_and_exact_firmware(monkeypatch):
    now=state();now['bulk']['58'][0]=0;monkeypatch.setattr(power,'RELEASED',False)
    assert not power.qualified(now,0)
    monkeypatch.setattr(power,'RELEASED',True)
    for model in range(336):
        for ch in range(4):
            now['bulk']['58'][ch*142]=model
            assert all(power.qualified(now,ch,param_id=pid)==((model,ch)==(0,0)) for pid in power.CANDIDATES)
    now=state();now['bulk']['58'][0]=0
    for fault in ('variant','firmware','shape','raw','channel'):
        bad=deepcopy(now);ch=0
        if fault=='variant':bad['variant']='mk1'
        if fault=='firmware':bad['firmware']='33.01'
        if fault=='shape':bad['bulk']['58'].pop()
        if fault=='raw':bad['bulk']['58'][24]=65535
        if fault=='channel':ch=False
        assert not power.qualified(bad,ch,param_id=24)


def test_references_distinguish_frequency_ratio_pf_percent_and_ms():
    assert power.reference(25)['unit']=='' and 'not a literal' in power.reference(25)['musical_purpose']
    assert power.reference(31)['unit']=='pF' and power.reference(94)['unit']=='ms'
    assert power.reference(114)['unit']=='%'
    assert all(power.reference(pid)['qualified_contexts']==[dict(model=0,channel='A')] for pid in power.CANDIDATES)
    with pytest.raises(ValueError):power.reference(True)


def test_nine_change_existing_plan_preserves_other_fields_and_scene_maps(monkeypatch):
    from tests.test_axefx3_amp_preamp import edit_context
    from devices.axefx3 import existing_controls as edits,existing_plan,existing_review
    monkeypatch.setattr(power,'RELEASED',True)
    now,maps=edit_context()
    original={24:3.2,25:1.,29:250.,31:1.,46:2.5,51:1.,127:1.,114:100.,94:5.}
    target={24:2.,25:.5,29:150.,31:10.,46:1.,51:.5,127:.5,114:50.,94:2.}
    for pid,value in original.items():now['bulk']['58'][pid]=power.CANDIDATES[pid].raw(value)
    rows=[r for r in edits.available(now,maps) if r['effect_id']==58 and r['param_id'] in power.CANDIDATES]
    assert len(rows)==9 and all(r['channel']=='A' and r['active_scenes']==list(range(1,9)) for r in rows)
    design=dict(summary='Shape the existing power-amp response without replacing the preset.',
        changes=[dict(effect_id=58,channel='A',parameter=r['parameter'],value=target[r['param_id']],reason='Use the measured power-amp control while preserving all other settings.') for r in rows],
        scene_goals=[dict(scene=n,target='Keep each existing scene role with power-amp shaping.') for n in range(1,9)])
    plan=existing_plan.compile_design(design,dict(state=now,maps=maps));after=deepcopy(now)
    for row in plan['changes']:
        pid=row['param_id'];c=power.CANDIDATES[pid];single=deepcopy(now);single['bulk']['58'][pid]=c.raw(row['value'])
        existing_review.scalar_expected(now,single,row);after['bulk']['58'][pid]=single['bulk']['58'][pid]
    existing_plan.expected_final(now,after,plan)
    assert after['status']==now['status'] and after['modifiers']==now['modifiers']


@pytest.mark.parametrize('fault',['release','modifier','model','reserved','chassis'])
def test_owned_or_unqualified_power_controls_are_not_offered(fault,monkeypatch):
    from tests.test_axefx3_amp_preamp import edit_context
    from devices.axefx3 import existing_controls as edits
    now,maps=edit_context();monkeypatch.setattr(power,'RELEASED',fault!='release')
    if fault=='model':now['bulk']['58'][0]=14
    if fault=='chassis':now['variant']='mk1'
    for index,pid in enumerate(power.CANDIDATES):
        if fault=='modifier':now['modifiers'][index][8:10]=[58,pid]
        if fault=='reserved':now['bulk']['58'][pid]=65535
    assert not any(r['effect_id']==58 and r['param_id'] in power.CANDIDATES for r in edits.available(now,maps))
    if fault=='release':
        with pytest.raises(ValueError):edits.control(58,24)
        assert edits.control(58,47).name=='DISTORT_TRIM'


@pytest.mark.parametrize('pid,value,text',[(24,2.,'2.00'),(25,.5,'0.500'),(29,150.,'150.00 Hz'),
    (31,10.,'10.0 pF'),(114,50.,'50.0 %'),(94,2.,'2.00 ms')])
def test_executor_dispatches_to_power_amp_display_units(pid,value,text):
    from unittest.mock import Mock
    from devices.axefx3.existing_review import verify_display
    dev=Mock();row=dict(effect_id=58,param_id=pid,value=value);dev.read_display_text.return_value=text
    verify_display(dev,row);dev.read_display_text.return_value=text+' unsupported'
    with pytest.raises(ValueError):verify_display(dev,row)


def test_power_addresses_are_unique_and_not_added_to_fixed_new_build():
    from devices.axefx3 import existing_controls as edits,official33_controls as fixed
    assert all(edits.amp_extension(58,pid) is power and (58,pid) not in fixed.CONTROLS for pid in power.CANDIDATES)
