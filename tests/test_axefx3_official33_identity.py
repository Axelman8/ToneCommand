"""Observed release identification and metadata, never write approval."""
import hashlib
import struct
import pytest
from devices.axefx3 import firmware_identity as identity,amp_cache,amp_refresh
from devices.axefx3.registry import Registry,SUPPORTED_FIRMWARE
from fm9 import protocol as shared
from tests.test_axefx3_amp_refresh import cache

RELEASE3300=tuple(bytes.fromhex('00 01 74 10 08 21 00 10 01 11 00 00 4f 63 74 20 33 30 20 32 30 32 36 20 30 38 3a 31 35 3a 31 37 00 00 00 00 00 00 00 00 00 00 00 00 4b'))
# Independently captured actual response, not a beta alias.
RELEASE3301=tuple(bytes.fromhex('00 01 74 10 08 21 01 10 01 11 00 00 4f 63 74 20 33 31 20 32 30 32 36 20 30 35 3a 35 37 3a 32 32 00 00 00 00 00 00 00 00 00 00 00 00 46'))


def test_official3301_is_distinct_and_does_not_approve_a_writer():
    assert hashlib.sha256(bytes(RELEASE3301)).hexdigest()==identity.RELEASE3301_IDENTITY_SHA256
    assert identity.identify(RELEASE3301)==identity.RELEASE3301_KEY
    assert identity.RELEASE3301_KEY not in SUPPORTED_FIRMWARE
    assert Registry(identity.RELEASE3301_KEY).params=={}


def test_previous_official_release_retains_its_distinct_observation():
    assert hashlib.sha256(bytes(RELEASE3300)).hexdigest()==identity.RELEASE3300_IDENTITY_SHA256
    assert identity.identify(RELEASE3300)==identity.RELEASE3300_KEY
    assert identity.RELEASE3300_KEY not in SUPPORTED_FIRMWARE


@pytest.mark.parametrize('position',range(len(RELEASE3301)))
def test_a_different_build_even_with_valid_checksum_is_not_this_release(position):
    raw=list(RELEASE3301);raw[position]^=1
    if position!=len(raw)-1:raw[-1]=shared.checksum(raw[:-1])
    assert identity.identify(raw) is None


def test_nonzero_minor_version_is_metadata_not_write_approval():
    raw=bytearray(cache());raw[:8]=struct.pack('<II',33,1)
    assert len(amp_cache.amp_names(bytes(raw)))==336
    for offset in (0,4):
        bad=raw.copy();bad[offset:offset+4]=struct.pack('<I',65536)
        with pytest.raises(ValueError):amp_cache.amp_names(bytes(bad))


def test_current_release_never_reads_an_old_numerically_higher_beta(tmp_path,monkeypatch):
    monkeypatch.setattr(amp_refresh,'cache_directory',lambda:tmp_path)
    beta=tmp_path/'effectDefinitions_10_97p0.cache';beta.write_bytes(cache())
    assert amp_refresh.cache_for_firmware(identity.RELEASE3301_KEY) is None
    current=tmp_path/'effectDefinitions_10_33p1.cache';raw=bytearray(cache());raw[:8]=struct.pack('<II',33,1);current.write_bytes(raw)
    assert amp_refresh.latest_cache()==beta
    assert amp_refresh.cache_for_firmware(identity.RELEASE3301_KEY)==current
    reg=Registry(identity.RELEASE3301_KEY);reg.hardware_variant='mk2'
    result=amp_refresh.refresh(reg)
    assert result['source_file']==current.name and result['source_count']==336
    assert not result['permissions_changed'] and not result['hardware_written']
    assert reg.params=={}
