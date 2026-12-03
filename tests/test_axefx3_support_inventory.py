"""Inventory cannot turn another device's names or metadata into SET rights."""
from copy import deepcopy
import json
import subprocess
import sys

import pytest
from devices.axefx3 import metadata_inventory as metadata, support_inventory as inventory
from devices.axefx3 import official33_controls as controls
from tests.test_axefx3_amp_refresh import cache, scratchpad_cache

FW='33.01.20261031'


def test_complete_parser_retains_facts_but_never_private_slot_names():
    result=metadata.inspect(scratchpad_cache())
    assert not result['hardware_written'] and not result['permissions_changed']
    assert not result['firmware_identified']
    assert 'PRIVATE IR' not in json.dumps(result) and 'PRIVATE NAM' not in json.dumps(result)
    amp=next(s for s in result['sections'] if s['family']=='DISTORT')
    assert len(amp['public_models'])==336
    assert amp['parameters'][1]['metadata_maximum']==10
    assert 'maximum' not in amp['parameters'][1]  # Not a verified display-range claim.


@pytest.mark.parametrize('data',[b'',b'bad',cache()[:-1],cache()+b'bad',bytearray(cache())])
def test_invalid_or_mutable_cache_refuses_partial_inventory(data):
    with pytest.raises(ValueError):metadata.inspect(data)


def test_private_tables_are_not_counted_as_editable_parameters():
    result=metadata.inspect(cache())
    assert result['parameter_records']==2
    cabinet=next(s for s in result['sections'] if s['family']=='CABINET')
    assert cabinet['parameters']==[] and cabinet['public_models'] is None


@pytest.mark.parametrize('chassis',['mk1','mk2'])
def test_current_official_inventory_separates_four_different_denominators(chassis):
    before=deepcopy(controls.CONTROLS)
    result=inventory.report(FW,chassis,metadata=metadata.inspect(cache()),
        fm9_parameters=[dict(family='DISTORT',paramId=11,name='DISTORT_DRIVE')])
    assert result['summary']['device_block_families']==43
    assert result['summary']['official_bounded_block_families']==14
    assert result['summary']['official_numeric_controls']==72
    assert result['summary']['fm9_candidate_parameters']==1
    assert result['summary']['all_parameters_supported'] is False
    assert controls.CONTROLS==before and not result['permissions_changed']
    amp=next(r for r in result['blocks'] if r['family']=='DISTORT')
    assert amp['device_instances']==2 and amp['official_instances']==[1]
    assert len(amp['official_model_choices'])==336
    assert len(amp['official_numeric_controls'])==8
    assert amp['physical_mk1_acceptance']=='not independently established'
    # FM9's Gain pid11 never replaces the measured III Gain pid1.
    assert controls.control(58,1).name=='DISTORT_DRIVE'
    assert not amp['hardware_write_authorized']


@pytest.mark.parametrize('firmware',['97.00','33.01','33.01.20990101','32.06','33.00-beta.20261006'])
def test_other_profiles_are_not_inherited_by_the_official_inventory(firmware):
    result=inventory.report(firmware,'mk2',metadata=metadata.inspect(cache()))
    assert result['summary']['official_numeric_controls']==0
    assert not any(row['official_bounded_route'] for row in result['blocks'])
    assert all('this inventory has no qualified writer for this firmware' in row['gaps'] for row in result['blocks'])
    # Historical support is separate, not asserted absent from all other paths.
    assert not result['hardware_write_authorized']


def test_shared_implementation_is_not_shared_nam_storage_or_mk1_native_acceptance():
    from devices.axefx3 import official33_drive
    mk1=inventory.report(FW,'mk1');mk2=inventory.report(FW,'mk2')
    assert [{k:v for k,v in row.items() if k!='existing_only_extended_controls'} for row in mk1['blocks'] if row['family']!='FUZZ']==[
        {k:v for k,v in row.items() if k!='existing_only_extended_controls'} for row in mk2['blocks'] if row['family']!='FUZZ']
    first=next(r for r in mk1['blocks'] if r['family']=='FUZZ')
    second=next(r for r in mk2['blocks'] if r['family']=='FUZZ')
    assert first['official_model_choices']=={'8':'T808 Mod'}
    assert len(second['official_model_choices'])==(5 if official33_drive.RELEASED else 1)
    assert {k:v for k,v in first.items() if k not in ('official_model_choices','gaps')}=={
        k:v for k,v in second.items() if k not in ('official_model_choices','gaps')}
    assert not any(r['existing_only_extended_controls'] for r in mk1['blocks'])
    assert sum(len(r['existing_only_extended_controls']) for r in mk2['blocks'])==28
    assert mk2['summary']['existing_only_extended_controls']==28
    assert mk1['summary']['existing_only_extended_controls']==0
    assert not mk1['storage']['user2_cabs'] and mk2['storage']['user2_cabs']
    assert not mk1['storage']['nam_writes'] and not mk2['storage']['nam_writes']
    assert mk1['storage']['preset_count']==512 and mk2['storage']['preset_count']==1024


def test_missing_cache_is_unknown_not_a_fictitious_zero_parameter_family():
    result=inventory.report(FW,'mk2')
    assert result['summary']['cache_parameter_records'] is None
    assert all(row['metadata_parameters'] is None for row in result['blocks'])


def test_current_3302_compatibility_is_not_reported_as_missing_or_qualified():
    from devices.axefx3.firmware_identity import RELEASE3302_KEY
    result=inventory.report(RELEASE3302_KEY,'mk2')
    assert result['profile_mode']=='explicit_compatibility_available'
    assert result['compatibility_confirmation_required'] is True
    assert result['summary']['compatibility_bounded_block_families']==14
    assert result['summary']['compatibility_numeric_controls']==72
    assert result['summary']['official_bounded_block_families']==0
    assert result['summary']['existing_only_extended_controls']==0
    assert not result['hardware_write_authorized'] and not result['permissions_changed']
    assert not any(row['complete'] for row in result['blocks'])
    amp=next(row for row in result['blocks'] if row['family']=='DISTORT')
    assert len(amp['compatibility_numeric_controls'])==8
    assert len(amp['compatibility_model_choices'])==336
    assert amp['compatibility_instances']==[1] and not amp['official_instances']
    assert 'no complete current official builder' not in amp['gaps']
    phaser=next(row for row in result['blocks'] if row['family']=='PHASER')
    assert not phaser['compatibility_bounded_route'] and not phaser['compatibility_numeric_controls']


def test_other_profiles_never_inherit_compatibility_counts():
    for firmware in ('33.02','33.03','33.02.20990101','97.00'):
        result=inventory.report(firmware,'mk2')
        assert result['summary']['compatibility_numeric_controls']==0
        assert result['compatibility_confirmation_required'] is False
        assert not result['hardware_write_authorized']


def test_global_and_external_midi_operations_are_not_tone_parameters():
    result=inventory.report(FW,'mk2')
    midi=next(row for row in result['blocks'] if row['family']=='MIDIBLOCK')
    assert not midi['official_bounded_route'] and not midi['official_numeric_controls']
    assert 'globals' in result['separate_operations']
    assert not result['hardware_write_authorized']


def test_command_line_runs_without_a_device_or_private_cache(tmp_path):
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    result=subprocess.run([sys.executable,'-m','tools.axefx3_support_inventory',
        '--firmware',FW,'--chassis','mk2'],cwd=root,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr
    parsed=json.loads(result.stdout)
    assert parsed['summary']['fm9_candidate_parameters']==2052
    assert not parsed['hardware_written'] and 'metadata' not in parsed


def test_released_flag_is_observed_not_promoted(monkeypatch):
    monkeypatch.setattr(controls,'RELEASED',False)
    assert inventory.report(FW,'mk2')['summary']['official_numeric_controls']==0


def test_extended_inventory_reports_exact_pairs_without_promoting_a_family():
    result=inventory.report(FW,'mk2')
    amp=next(row for row in result['blocks'] if row['family']=='DISTORT')
    rows=amp['existing_only_extended_controls']
    assert {r['label'] for r in rows}=={'Input Trim','Master Vol Trim','High Treble','Normal Gain','Bright Cap','Bright','Boost','Cut','Fat',
        'Boost Level','Saturation Drive','Low Cut Frequency','Tube Hardness','Triode 1 Plate Freq','Triode 2 Plate Freq',
        'Preamp Bias','Preamp Bias Excursion','Tonestack Freq','Preamp Sag',
        'Negative Feedback','Presence Frequency','Depth Frequency','Master Vol Cap','XFormer Drive',
        'XFormer Matching','Speaker Impedance','PI Bias Excursion','Cathode Time Const'}
    expected=[dict(model=m,channel=c) for m,c in ((0,'A'),(14,'B'),(121,'C'),(267,'D'))]
    old_labels={'Input Trim','Master Vol Trim','High Treble'}
    common=old_labels|{'Boost Level','Saturation Drive','Low Cut Frequency','Tube Hardness','Triode 2 Plate Freq','Preamp Sag',
        'Bright Cap','Bright','Boost','Cut','Fat'}
    partial={'Triode 1 Plate Freq':expected[:3],
        'Preamp Bias Excursion':[expected[0],expected[1],expected[3]],'Tonestack Freq':expected[:2]}
    assert all(r['qualified_contexts']==(expected if r['label'] in common else partial.get(r['label'],expected[:1])) for r in rows)
    assert len(amp['official_numeric_controls'])==8
    assert not result['permissions_changed'] and not result['hardware_write_authorized']


def test_unreleased_gain_group_does_not_remove_older_measured_controls(monkeypatch):
    from devices.axefx3 import amp_gain_color
    monkeypatch.setattr(amp_gain_color,'RELEASED',False)
    result=inventory.report(FW,'mk2')
    assert result['summary']['existing_only_extended_controls']==22


def test_unreleased_power_group_retains_all_nineteen_earlier_controls(monkeypatch):
    from devices.axefx3 import amp_power
    monkeypatch.setattr(amp_power,'RELEASED',False)
    assert inventory.report(FW,'mk2')['summary']['existing_only_extended_controls']==19


def test_cache_model_drift_is_visible_but_never_replaces_qualified_choices():
    facts=metadata.inspect(cache())
    amp=next(s for s in facts['sections'] if s['family']=='DISTORT')
    original=amp['public_models']['0'];amp['public_models']['0']='Changed cache name'
    result=inventory.report(FW,'mk2',metadata=facts)
    row=next(r for r in result['blocks'] if r['family']=='DISTORT')
    assert row['official_model_choices']['0']==original
    assert 'model ordinal/name differs between cache and loaded choices' in row['gaps']
    assert not result['permissions_changed'] and not result['hardware_written']
