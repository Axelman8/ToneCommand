"""Exact compatibility-bound existing edits, with no real MIDI or AI."""
from copy import deepcopy
from dataclasses import dataclass
import threading
from unittest.mock import Mock

import pytest
from fm9.protocol import BlockStatus
from devices.axefx3 import official33_scope as scope,firmware_identity as identity
from devices.axefx3 import existing_state,existing_review,existing_controls
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_firmware_compatibility import Device
from tests.test_axefx3_official33_build import state
from tests.test_axefx3_existing_edit import design,wire
from tests.test_axefx3_existing_state import rig
from tests.test_axefx3_official33_api import workspace


def test_existing_edit_profile_is_not_controller_write_approval():
    dev=Device();other=Device()
    assert not scope.existing_edits(dev)
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    assert scope.existing_edits(dev) and not scope.existing_edits(other)
    assert not scope.controllers(dev.reg.firmware)
    dev.outp.send.assert_not_called()


@pytest.mark.parametrize('chassis',['mk1','turbo',None])
def test_other_chassis_do_not_inherit_the_mk2_existing_edit_profile(chassis):
    dev=Device()
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    dev.reg.hardware_variant=chassis
    assert not scope.existing_edits(dev)


@pytest.mark.parametrize('firmware',['33.02','33.03','33.02.20990101','97.00'])
def test_generic_unknown_or_changed_identity_remains_closed(firmware):
    dev=Device();scope.confirm(dev,dev.reg.firmware,'mk2',True)
    dev.reg.firmware=firmware
    assert not scope.existing_edits(dev)


def test_original_3301_eligibility_is_retained():
    dev=Device();dev.reg.firmware=identity.RELEASE3301_KEY
    assert scope.existing_edits(dev)


@pytest.fixture
def fresh_snapshot(monkeypatch):
    dev=Device();dev._lock=threading.RLock()
    now=state();now['firmware']=identity.RELEASE3302_KEY
    now['identity']=list(RELEASE3302)
    dev.current_preset=lambda:tuple(now['preset'])
    dev.current_scene=lambda:now['scene']
    nav=dict(preset=tuple(now['preset']),scene=now['scene'],
        blocks=[BlockStatus(**b) for b in now['status']],grid=[],
        bulk={int(e):words for e,words in now['bulk'].items()},
        modifiers=[dict(words=w) for w in now['modifiers']],scene_names=now['scenes'])
    read=Mock(side_effect=lambda _:deepcopy(nav))
    monkeypatch.setattr(existing_state.navigation,'snapshot',read)
    return dev,now,nav,read


def test_actual_snapshot_rechecks_full_identity_and_requires_consent(fresh_snapshot):
    dev,now,nav,read=fresh_snapshot
    with pytest.raises(ValueError):existing_state.snapshot(dev)
    read.assert_not_called()
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    result=existing_state.snapshot(dev)
    assert result['identity']==list(RELEASE3302) and result['firmware']==identity.RELEASE3302_KEY
    assert result['bulk']==now['bulk'] and result['modifiers']==now['modifiers']
    assert result['scenes']==now['scenes']
    dev._request.return_value=tuple(RELEASE3302[:-1])+(0,)
    with pytest.raises(ValueError,match='identity'):existing_state.snapshot(dev)
    dev.outp.send.assert_not_called()


def test_opaque_blocks_remain_readable_not_editable(fresh_snapshot):
    dev,now,nav,read=fresh_snapshot
    nav['blocks'].append(BlockStatus(effect_id=83,channel=0,bypassed=True,channels_supported=4))
    nav['bulk'][83]=[65535]*132
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    result=existing_state.snapshot(dev)
    assert result['bulk']['83']==[65535]*132
    with pytest.raises(ValueError):existing_controls.control(83,0)
    dev.outp.send.assert_not_called()


def test_normal_state_exposes_existing_edits_but_not_held_bindings(workspace,monkeypatch):
    monkeypatch.setattr(scope,'CONTROLLERS3302',False)
    client,dev,now,host,ai=workspace
    dev.reg.firmware=identity.RELEASE3302_KEY
    dev._request=Mock(return_value=RELEASE3302)
    now['firmware']=identity.RELEASE3302_KEY;now['identity']=list(RELEASE3302)
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    result=client.get('/api/axefx3/state')
    assert result.status_code==200,result.text
    assert result.json()['existing_edit_supported'] is True
    assert result.json()['controller_bindings_supported'] is False
    assert not result.json().get('nam_selection_supported')
    dev.outp.send.assert_not_called();ai.assert_not_called()


def test_incompatible_existing_route_does_not_claim_mk1_edit_support(workspace,monkeypatch):
    from devices.axefx3 import tone_ui,official33_build
    client,dev,now,host,ai=workspace
    dev.reg.firmware=identity.RELEASE3302_KEY;dev.reg.hardware_variant='mk1'
    dev._request=Mock(return_value=RELEASE3302)
    scope.confirm(dev,dev.reg.firmware,'mk1',True)
    def blocked(_):raise ValueError('Existing block outside fixed route')
    monkeypatch.setattr(official33_build,'snapshot',blocked)
    monkeypatch.setattr(tone_ui.navigation,'snapshot',lambda _:dict(preset=(329,'Test'),scene=1,
        scene_names=now['scenes'],grid=[],blocks=[],bulk={},modifiers=[]))
    data=client.get('/api/axefx3/state').json()
    assert data['connected'] and data['existing_edit_supported'] is False
    dev.outp.send.assert_not_called()


def test_existing_scalar_delta_without_any_registered_receipt_sends_no_scalars(rig,monkeypatch):
    from devices.axefx3 import firmware_policy
    monkeypatch.setattr(firmware_policy,'metadata_pair',lambda *a,**k:(None,None))
    monkeypatch.setattr(firmware_policy,'metadata_signature',lambda *a,**k:('missing-test-cache',))
    monkeypatch.setattr(firmware_policy,'_EDGES',{})
    dev,now,sent=rig
    dev.reg.firmware=identity.RELEASE3302_KEY;now['firmware']=dev.reg.firmware
    dev._request=Mock(return_value=RELEASE3302);now['identity']=list(RELEASE3302)
    scope.confirm(dev,dev.reg.firmware,'mk2',True)
    before=deepcopy(now)
    manager=existing_review.Reviews(clock=lambda:0,pause=lambda _:None)
    scan=manager.scan(dev,expected_preset=323,external_audio_muted=True,target_confirmed=True)
    assert not any(row['param_id'] in (47,77,97) and row['effect_id']==58 for row in scan['editable_parameters'])
    with pytest.raises(ValueError,match='unqualified'):manager.prepare(dev,scan['token'],design())
    assert now==before
