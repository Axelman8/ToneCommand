"""Coverage is evidence, never authority, and has no physical side effects."""
from copy import deepcopy
import json
import subprocess
import sys

import pytest
from devices.axefx3 import effect_coverage as coverage, settings_map


def test_full_device_inventory_is_not_a_blanket_parameter_claim():
    result = coverage.report(settings_map.FIRMWARE, 'mk2')
    assert result['summary']['device_families'] == 43
    assert result['summary']['component_table_rows'] == 26
    assert result['summary']['profile_qualified_rows'] == 26
    assert result['summary']['selected_caller_rows'] == 0
    assert result['summary']['native_parameter_total'] is None
    assert not result['summary']['all_parameters_supported']
    assert not result['summary']['all_effects_supported']
    assert all(not row['complete'] and not row['hardware_write_authorized'] for row in result['blocks'])
    assert len({row['family'] for row in result['blocks']}) == 43
    assert next(row for row in result['blocks'] if row['family'] == 'DISTORT')['device_instances'] == 2
    assert next(row for row in result['blocks'] if row['family'] == 'PITCH')['device_instances'] == 2


@pytest.mark.parametrize('firmware,chassis', [('33.02','mk2'), ('33.03','mk2'),
    (settings_map.FIRMWARE,'mk1'), ('32.06','mk2'), ('97.00','mk1')])
def test_no_implicit_firmware_or_mk1_promotion(firmware, chassis):
    result = coverage.report(firmware, chassis, caller_targets=settings_map.PARAMS)
    assert result['summary']['component_table_rows'] == 26
    assert result['summary']['profile_qualified_rows'] == 0
    assert result['summary']['selected_caller_rows'] == 0
    assert not result['hardware_write_authorized']


def test_candidates_and_caller_declarations_have_separate_denominators():
    targets = [('PHASER',5), ('GEQ',0)]
    result = coverage.report(settings_map.FIRMWARE,'mk2',
        candidates=[('GLOBAL',5), ('PHASER',5), ('PHASER',5), ('PHASER',99)], caller_targets=targets)
    assert result['summary']['shared_registry_candidates'] == 2
    assert result['summary']['selected_caller_rows'] == 2
    phaser = next(row for row in result['blocks'] if row['family'] == 'PHASER')
    assert phaser['shared_registry_candidate_count'] == 2
    row = next(row for row in phaser['component_parameters'] if row['shared_parameter_id'] == 5)
    assert row['native_word'] == 5 and not row['current_context_verified']
    assert phaser['full_builder_support'].startswith('not assessed')


def test_reports_do_not_mutate_evidence_or_share_mutable_results():
    before = deepcopy(dict(settings_map.PARAMS))
    first = coverage.report(settings_map.FIRMWARE,'mk2')
    first['blocks'][0]['required_context']['required_words'].clear()
    second = coverage.report(settings_map.FIRMWARE,'mk2')
    assert second['blocks'][0]['required_context']['required_words']
    assert dict(settings_map.PARAMS) == before
    assert not second['hardware_written'] and not second['permissions_changed']
    json.dumps(second, allow_nan=False)


@pytest.mark.parametrize('keys', [[('GLOBAL',5)], [('PHASER',True)], [('PHASER',999)],
    [('PHASER',5,0)], [{'family':'PHASER','param':5}], ['PHASER']])
def test_malformed_or_unmeasured_caller_keys_refuse(keys):
    with pytest.raises(ValueError):
        coverage.report(settings_map.FIRMWARE,'mk2',caller_targets=keys)


def test_external_actions_feedback_and_nam_are_not_ordinary_tone_parameters():
    rows = coverage.report(settings_map.FIRMWARE,'mk2')['blocks']
    assert {row['family'] for row in rows if row['deferred_until_last']} == {'NAM'}
    assert {'FDBKSEND','FDBKRET','MIDIBLOCK','NAM','TONEMATCH'} == {
        row['family'] for row in rows if row['separate_review']}


def test_cli_runs_without_a_device_or_settings_changes():
    result = subprocess.run([sys.executable,'-m','tools.axefx3_effect_coverage',
        '--firmware',settings_map.FIRMWARE,'--chassis','mk2'],capture_output=True,text=True,check=True)
    report = json.loads(result.stdout)
    assert report['summary']['shared_registry_candidates'] > 1000
    assert report['summary']['component_table_rows'] == 26
    assert not report['permissions_changed'] and not report['hardware_written']
