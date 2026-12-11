"""Explicit compatibility is neither general firmware approval nor a write."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from devices.axefx3 import official33_scope as scope, official33_build as build
from devices.axefx3 import official33_plan as plans, official33_ops as ops,firmware_identity as identity
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_official33_build import reg,design,state


class Device:
    def __init__(self):
        self.reg=reg();self.reg.firmware=identity.RELEASE3302_KEY
        self._request=Mock(return_value=RELEASE3302)
        self.outp=SimpleNamespace(send=Mock())


def test_confirmation_enables_only_this_exact_connection_without_writing():
    dev=Device();other=Device()
    assert not build.supported(dev)
    result=scope.confirm(dev,dev.reg.firmware,'mk2',True)
    assert result['acknowledged'] and result['hardware_written'] is False
    assert build.supported(dev) and not build.supported(other)
    dev.outp.send.assert_not_called()
    dev.reg.hardware_variant='mk1'
    assert not build.supported(dev)


@pytest.mark.parametrize('firmware,variant,ack',[
    ('33.02','mk2',True),(identity.RELEASE3302_KEY,'mk1',True),
    (identity.RELEASE3302_KEY,'mk2',False),(identity.RELEASE3302_KEY,'mk2',1)])
def test_wrong_or_implicit_confirmation_never_enables(firmware,variant,ack):
    dev=Device()
    with pytest.raises(ValueError):scope.confirm(dev,firmware,variant,ack)
    assert not build.supported(dev)
    dev.outp.send.assert_not_called()


def test_changed_full_identity_is_not_just_a_warning():
    dev=Device();dev._request.return_value=tuple(RELEASE3302[:-1])+(0,)
    with pytest.raises(ValueError):scope.confirm(dev,dev.reg.firmware,'mk2',True)
    assert not build.supported(dev)


def test_eight_scenes_use_old_bounded_ops_but_not_held_controller_or_drive_permissions(monkeypatch):
    monkeypatch.setattr(scope,'CONTROLLERS3302',False)
    from devices.axefx3 import official33_drive
    monkeypatch.setattr(official33_drive,'RELEASE3302',False)
    dev=Device();scope.confirm(dev,dev.reg.firmware,'mk2',True)
    raw=design(8);plan=plans.compile_design(dev.reg,raw)
    assert len(plan['scenes'])==8
    initial=state(True);initial['firmware']=dev.reg.firmware
    operations=build.operations(plan,initial)
    assert [o.value for o in operations if o.kind=='verify']==list(range(1,9))
    assert not {o.kind for o in operations}&{'source','allocate','auto','scope','store','delete'}
    raw['controllers']=[dict(target='wah',source='External 2',auto_engage='Off')]
    raw['scenes'][0]['effects']=['wah']
    with pytest.raises(ValueError,match='controller'):plans.compile_design(dev.reg,raw)
    with pytest.raises(ValueError,match='Controller'):ops.Operation('allocate',94).frame(initial)
    raw=design(8);raw['voices'][0]['drive']['model']='Rat Distortion'
    with pytest.raises(ValueError,match='Drive'):plans.compile_design(dev.reg,raw)


def test_unknown_builds_and_shared_adapter_whitelists_are_not_promoted():
    dev=Device();dev.reg.firmware='33.03'
    with pytest.raises(ValueError):scope.confirm(dev,'33.03','mk2',True)
    assert not build.supported(dev)
    from devices.axefx3.registry import SUPPORTED_FIRMWARE
    assert identity.RELEASE3302_KEY not in SUPPORTED_FIRMWARE


def test_explicit_mk1_optin_does_not_claim_mk2_memory_or_physical_qualification():
    dev=Device();dev.reg.hardware_variant='mk1'
    result=scope.confirm(dev,dev.reg.firmware,'mk1',True)
    assert build.supported(dev) and result['variant']=='mk1'
    from devices.axefx3.profile import memory_policy
    assert not memory_policy(dev.reg.firmware,'mk1')['user2_cabs']
    assert not memory_policy(dev.reg.firmware,'mk1')['nam_writes']
    assert not scope.controllers(dev.reg.firmware)


def test_new_exact_read_only_snapshot_is_not_a_write_grant():
    from devices.axefx3 import official33_state
    from fm9.protocol import BlockStatus
    dev=Device();initial=state(True)
    dev.current_preset=lambda:(329,'<EMPTY>');dev.current_scene=lambda:1
    dev.status_dump=lambda:[BlockStatus(effect_id=e,channel=0,bypassed=False,channels_supported=1) for e in (200,201)]
    dev.read_grid=lambda:[];dev.bulk_read=lambda e:initial['bulk'][str(e)]
    dev.read_modifier=lambda n:[0]*25;dev.scene_name=lambda n:(n,'')
    snapshot=official33_state.snapshot(dev)
    assert snapshot['firmware']==identity.RELEASE3302_KEY
    assert not build.supported(dev)
    dev.outp.send.assert_not_called()
