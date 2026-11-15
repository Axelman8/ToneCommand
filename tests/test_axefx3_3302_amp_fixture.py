"""Independent fixture model, not a claim that native placement succeeded."""
from copy import deepcopy
from types import SimpleNamespace
import time

import mido
import pytest

from devices.axefx3 import qualification3302_amp as a, qualification3302 as q
from devices.axefx3.amp_writer import AmpEdit
from fm9.device import ReadOnly
from tests.test_axefx3_3302_qualification import state
from tests.test_axefx3_live_observation import ObservationPorts
from tests.axefx3_3302_identity import RELEASE3302


def test_real_reader_uses_read_only_requests_on_fixture_connection():
    ports = ObservationPorts()
    ports.identity, ports.preset = RELEASE3302, 329
    dev = a.Connection((ports.inp, ports.outp), chassis='mk2')
    try:
        assert dev.capture().data()['identity'] == list(RELEASE3302)
        assert not dev.capabilities().verifies_writes
    finally: dev.close()


@pytest.mark.parametrize('explicit_cleanup', [False, True])
def test_four_captured_steps_preserve_complete_state_and_count_metadata(explicit_cleanup):
    original = state()
    current = deepcopy(original)
    dev = object.__new__(a.Connection)
    dev._closed, dev._chassis = False, 'mk2'
    import threading
    dev._lock = threading.RLock()
    calls = []

    def send(message):
        calls.append(message.bytes())
        kind, *args = a._STEPS[len(calls)-1][1]
        if kind == 'insert':
            current['bulk']['58'] = [0] * 568
            current['broadcast_counts']['58'] = 568
            current['status'] = [dict(effect_id=58, channel=0, bypassed=False, channels_supported=4)]
            current['grid'] = [dict(row=0, col=3, effect_id=58, is_shunt=False, cable_in_mask=0)]
        elif kind == 'delete':
            del current['bulk']['58'], current['broadcast_counts']['58']
            current['status'], current['grid'] = [], []

    dev.outp = a._Output(SimpleNamespace(send=send), 'mk2')
    dev.capture = lambda **kw: SimpleNamespace(data=lambda: deepcopy(current))
    fixture = a.Fixture(dev, expected_preset=329, external_audio_muted=True, pause=lambda _: None)
    if explicit_cleanup:
        fixture.advance(); fixture.advance()
        fixture = a.Cleanup(dev, original=original, expected_preset=329,
            external_audio_muted=True, pause=lambda _: None)
    while not fixture.complete: fixture.advance()
    assert len(calls) == 4 and current == original
    assert calls == [list(frame) for frame, _ in a._STEPS]


@pytest.mark.parametrize('frame', [*(frame for frame, _ in a._STEPS),
    AmpEdit(329, 'gain', 3.3).frame(), *(frame for frame, _ in q._STEPS)])
def test_unarmed_or_wrong_family_write_cannot_reach_output(frame):
    calls = []
    out = a._Output(SimpleNamespace(send=calls.append), 'mk2')
    with pytest.raises(ReadOnly): out.send(mido.Message('sysex', data=frame[1:-1]))
    assert not calls
    out._permit = (a._STEPS[0][0], time.monotonic() + 10)
    wrong = q._STEPS[1][0]
    with pytest.raises(ReadOnly): out.send(mido.Message('sysex', data=wrong[1:-1]))
    assert not calls and out._permit is None
