"""33.02 observation is not 33.02 parameter, model or storage permission."""
import hashlib
import pytest

from devices.axefx3 import firmware_identity as identity,observed_firmware,protocol,profile
from devices.axefx3.adapter import AxeFxIII as FullIII
from devices.axefx3.readonly_adapter import AxeFxIII as SharedIII
from devices.axefx3.registry import SUPPORTED_FIRMWARE
from fm9.device import ReadOnly
from fm9 import protocol as shared
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_firmware_identity import IdentityPorts


def test_exact_observed_identity_is_display_data_only():
    assert protocol.valid_reply(list(RELEASE3302))
    assert hashlib.sha256(bytes(RELEASE3302)).hexdigest()==identity.RELEASE3302_IDENTITY_SHA256
    assert identity.identify(RELEASE3302)==identity.RELEASE3302_KEY
    assert observed_firmware.display_label(RELEASE3302)==identity.RELEASE3302_KEY
    assert identity.RELEASE3302_KEY not in SUPPORTED_FIRMWARE
    for chassis in ('mk1','mk2'):
        policy=profile.memory_policy(identity.RELEASE3302_KEY,chassis)
        assert not policy['write_supported'] and not policy['nam_writes']
    assert not profile.memory_policy(identity.RELEASE3302_KEY,'mk1')['user2_cabs']
    assert profile.memory_policy(identity.RELEASE3302_KEY,'mk2')['user2_cabs']


@pytest.mark.parametrize('position',range(len(RELEASE3302)))
def test_no_changed_byte_or_repaired_checksum_inherits_the_label(position):
    changed=list(RELEASE3302);changed[position]^=1
    if position<len(changed)-1:changed[-1]=shared.checksum(changed[:-1])
    assert identity.identify(changed) is None
    assert observed_firmware.observed_build(changed) is None


@pytest.mark.parametrize('adapter',[FullIII,SharedIII])
def test_both_readers_name_the_build_but_refuse_mutation(adapter):
    ports=IdentityPorts(RELEASE3302);dev=adapter((ports,ports))
    try:
        assert dev.firmware_label()==identity.RELEASE3302_KEY
        assert not dev.capabilities().verifies_writes and not dev.capabilities().can_rename
        before=len(ports.sent)
        with pytest.raises((ReadOnly,PermissionError,ValueError)):
            dev._send(protocol.envelope(0x0A,[58,0,1]))
        assert len(ports.sent)==before
    finally:dev.close()
