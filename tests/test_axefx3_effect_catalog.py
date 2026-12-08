"""Metadata does not create device capabilities or enable any model write."""
import json
from pathlib import Path
import pytest
from devices.axefx3 import effect_catalog as catalog


def test_complete_read_only_model_counts_and_fresh_mappings():
    assert {family:len(catalog.roster(catalog.FIRMWARE,family)) for family in catalog.FAMILIES} == {'FUZZ':87,'COMP':19,'GEQ':18}
    assert catalog.roster(catalog.FIRMWARE,'FUZZ')[8] == 'T808 Mod'
    values = catalog.roster(catalog.FIRMWARE,'FUZZ')
    values[8] = 'not a model'
    assert catalog.roster(catalog.FIRMWARE,'FUZZ')[8] == 'T808 Mod'
    assert catalog.report(catalog.FIRMWARE)['generic_setter_enabled'] is False
    assert catalog.report(catalog.FIRMWARE)['hardware_verified_in_this_slice'] is False


@pytest.mark.parametrize('firmware', ['33.03','34.00','97.00',None,33])
def test_unrecognized_source_profile_never_inherits_a_catalog(firmware):
    assert catalog.roster(firmware,'FUZZ') == {}


@pytest.mark.parametrize('profile', [catalog.FIRMWARE, '33.02'])
@pytest.mark.parametrize('change', ['ordinal','selector','firmware','duplicate'])
def test_altered_catalog_fails_closed(tmp_path, monkeypatch, change, profile):
    filename = catalog.PROFILES[profile][0]
    source = Path(__file__).resolve().parents[1] / 'devices/axefx3/data' / filename
    value = json.loads(source.read_text(encoding='utf-8'))
    if change == 'ordinal':
        value['families']['FUZZ']['models']['8'] = 'Different name'
    elif change == 'selector':
        value['families']['FUZZ']['selector_pid'] = 1
    elif change == 'firmware':
        value['firmware'] = '99.00'
    folder = tmp_path / 'data'
    folder.mkdir()
    (folder/filename).write_text(
        '{"families":{},"families":{}}' if change=='duplicate' else json.dumps(value), encoding='utf-8')
    monkeypatch.setattr(catalog,'files',lambda package:tmp_path)
    with pytest.raises(ValueError):
        catalog.roster(profile,'FUZZ')


def test_current_catalog_is_explicit_and_does_not_replace_beta_names():
    assert {f: len(catalog.roster('33.02', f)) for f in catalog.FAMILIES} == {
        'FUZZ': 87, 'COMP': 19, 'GEQ': 18}
    current = catalog.roster('33.02', 'FUZZ')
    historical = catalog.roster(catalog.FIRMWARE, 'FUZZ')
    assert (current[31], current[37]) == ('Suhr Riot Ge (L)', 'Suhr Riot LED (R)')
    assert (historical[31], historical[37]) == ('Suhr Riot Ge (R)', 'Suhr Riot LED (L)')
    assert [(n, historical[n], name) for n, name in current.items()
            if historical[n] != name] == [
        (31, 'Suhr Riot Ge (R)', 'Suhr Riot Ge (L)'),
        (37, 'Suhr Riot LED (L)', 'Suhr Riot LED (R)')]
    current[31] = 'caller modification'
    assert catalog.roster('33.02', 'FUZZ')[31] == 'Suhr Riot Ge (L)'
    for family in ('COMP', 'GEQ'):
        assert catalog.roster('33.02', family) == catalog.roster(catalog.FIRMWARE, family)


@pytest.mark.parametrize('profile', [catalog.FIRMWARE, '33.02'])
def test_versioned_report_does_not_claim_hardware_or_write_approval(profile):
    report = catalog.report(profile)
    assert report['source_firmware'] == profile
    assert report['available_profiles'] == [catalog.FIRMWARE, '33.02']
    assert report['generic_setter_enabled'] is False
    assert report['live_list_fetched'] is False
    assert report['hardware_verified_in_this_slice'] is False


@pytest.mark.parametrize('profile', ['33.02.20261113', '33.02-beta', '34.00', None, [], True])
def test_unrecognized_label_does_not_read_metadata_or_grant_support(profile, monkeypatch):
    def forbidden(*args):
        raise AssertionError('Unknown profile must not load a catalog')
    monkeypatch.setattr(catalog, 'files', forbidden)
    assert catalog.roster(profile, 'FUZZ') == {}
    report = catalog.report(profile)
    assert report['source_firmware'] is None
    assert report['families'] == dict.fromkeys(catalog.FAMILIES, 0)
    assert report['generic_setter_enabled'] is False


def test_profile_file_cannot_be_substituted_for_another(tmp_path, monkeypatch):
    import shutil
    source = Path(__file__).resolve().parents[1] / 'devices/axefx3/data'
    (tmp_path/'data').mkdir()
    shutil.copyfile(source/'fw33_effect_models.json',
                    tmp_path/'data'/'fw3302_effect_models.json')
    monkeypatch.setattr(catalog, 'files', lambda package: tmp_path)
    with pytest.raises(ValueError, match='provenance'):
        catalog.roster('33.02', 'FUZZ')
