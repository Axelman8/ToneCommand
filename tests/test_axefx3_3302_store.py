"""Exact-child Store admission; fake transport is not native persistence proof."""
from copy import deepcopy
from unittest.mock import Mock
import pytest
from devices.axefx3 import official_store as store,official33_scope as scope,firmware_identity as identity
from tests.test_axefx3_official_store import rig
from tests.axefx3_3302_identity import RELEASE3302


@pytest.fixture
def child(rig,monkeypatch):
    class Device:pass
    dev=Device();dev.__dict__.update(rig.dev.__dict__);rig.dev=dev
    dev.reg.firmware=identity.RELEASE3302_KEY;rig.now['firmware']=identity.RELEASE3302_KEY
    dev._request=Mock(return_value=RELEASE3302)
    monkeypatch.setattr(store,'RELEASE3302',True)
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    return rig


def test_exact_child_preparation_is_read_only_and_store_has_separate_permanent_consent(child):
    before=deepcopy(child.now);preview=child.reviews.prepare(child.dev,133)
    assert preview['firmware']==identity.RELEASE3302_KEY and preview['permanent'] and preview['readonly']
    assert not child.writes and not child.surveys
    for mute,permanent in ((False,True),(True,False),(1,True),(True,1)):
        with pytest.raises(PermissionError):child.reviews.send(child.dev,preview['token'],mute,permanent)
    result=child.reviews.send(child.dev,preview['token'],True,True)
    assert result['stored'] and not result['reloaded'] and result['scene_maps_verified']==8
    assert child.writes==[store.frame(133)] and len(child.surveys)==2 and child.now==before
    with pytest.raises(ValueError):child.reviews.send(child.dev,preview['token'],True,True)
    assert len(child.writes)==1


@pytest.mark.parametrize('fault',['held','integer_flag','no_consent','mk1','unknown_variant','short_version','unknown_firmware','uncertain','parent_held'])
def test_unqualified_child_never_stores_or_prepares(child,monkeypatch,fault):
    if fault=='held':monkeypatch.setattr(store,'RELEASE3302',False)
    if fault=='integer_flag':monkeypatch.setattr(store,'RELEASE3302',1)
    if fault=='no_consent':scope._consents.pop(child.dev)
    if fault=='mk1':child.dev.reg.hardware_variant='mk1'
    if fault=='unknown_variant':child.dev.reg.hardware_variant=None
    if fault=='short_version':child.dev.reg.firmware='33.02'
    if fault=='unknown_firmware':child.dev.reg.firmware='33.03.20261211'
    if fault=='uncertain':child.dev._official33_uncertain=True
    if fault=='parent_held':monkeypatch.setattr(store,'RELEASED',False)
    with pytest.raises(ValueError):child.reviews.prepare(child.dev,133)
    assert not child.writes and not child.surveys


@pytest.mark.parametrize('fault',['held','no_consent','destination','state','allowlist','expired'])
def test_child_rechecks_lost_qualification_and_every_fresh_boundary_before_store(child,monkeypatch,fault):
    preview=child.reviews.prepare(child.dev,133)
    if fault=='held':monkeypatch.setattr(store,'RELEASE3302',False)
    if fault=='no_consent':scope._consents.pop(child.dev)
    if fault=='destination':child.stored[0]=type(child.stored[0])(133,'Other saved tone')
    if fault=='state':child.now['bulk']['200'][0]+=1
    if fault=='allowlist':monkeypatch.setattr(store,'get_store_slots',lambda:set())
    if fault=='expired':child.clock[0]=600
    with pytest.raises(ValueError):child.reviews.send(child.dev,preview['token'],True,True)
    assert not child.writes


def test_parent_store_remains_available_when_child_held(rig,monkeypatch):
    monkeypatch.setattr(store,'RELEASE3302',False)
    assert store.supported(rig.dev)
    preview=rig.reviews.prepare(rig.dev,133)
    assert rig.reviews.send(rig.dev,preview['token'],True,True)['stored']


def test_child_registered_store_api_has_the_same_consent_single_use_and_busy_boundaries(child,monkeypatch):
    from tests.test_axefx3_official_store import test_registered_store_api_requires_explicit_consent_and_no_other_review
    test_registered_store_api_requires_explicit_consent_and_no_other_review(child,monkeypatch)


@pytest.mark.parametrize('held',[False,1])
def test_held_store_flag_removes_only_store_inheritance_without_cache_alias(monkeypatch,held):
    from devices.axefx3 import firmware_policy
    monkeypatch.setattr(store,'RELEASE3302',True)
    accepted=firmware_policy.report(identity.RELEASE3302_KEY,'mk2')
    assert 'preset_store' in accepted['inherited']
    monkeypatch.setattr(store,'RELEASE3302',held)
    result=firmware_policy.report(identity.RELEASE3302_KEY,'mk2')
    assert 'preset_store' not in result['inherited'] and 'preset_store' in result['information_required']
    assert [n for n in accepted['inherited'] if n!='preset_store']==result['inherited']
    assert firmware_policy._EDGES[identity.RELEASE3302_KEY]['contracts']['preset_storage'] is True


def test_scope_text_distinguishes_store_from_automatic_ai_storage(child):
    description=scope.describe(child.dev)
    assert 'separate permanent confirmation' in description['scope']
    assert 'Measured Dyna-Cab1/A/IR1 shared by all scenes. No NAM.' in description['scope']
    assert 'No NAM or Dyna-Cabs' not in description['scope']


@pytest.mark.parametrize('failure',['output','readback','post_survey'])
def test_child_uncertainty_never_resends_reloads_or_restores(child,monkeypatch,failure):
    preview=child.reviews.prepare(child.dev,133)
    def output(message):
        child.writes.append(message.bytes())
        if failure=='output':raise OSError('Unknown delivery')
        if failure!='readback':child.stored[0]=type(child.stored[0])(133,child.now['preset'][1])
    child.dev.outp.send=output
    if failure=='post_survey':
        def survey(*a,**kw):
            if child.writes:raise ValueError('Mismatch after permanent Store')
            return dict(state=deepcopy(child.now),maps=[])
        monkeypatch.setattr(store.existing_state,'survey',survey)
    with pytest.raises((ValueError,OSError)):child.reviews.send(child.dev,preview['token'],True,True)
    assert child.writes==[store.frame(133)] and child.dev._official33_uncertain
    with pytest.raises(ValueError):child.reviews.prepare(child.dev,133)
