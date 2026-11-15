"""Synthetic boundary checks, not evidence of physical33.02 acceptance."""
from copy import deepcopy
from types import SimpleNamespace
import threading
import time

import mido
import pytest

from devices.axefx3 import qualification3302 as q, readonly_protocol as wire
from fm9.device import ReadOnly
from tests.axefx3_3302_identity import RELEASE3302


def test_real_reader_dispatch_and_qualification_output_share_read_packet_types(monkeypatch):
    from tests.test_axefx3_live_observation import ObservationPorts
    monkeypatch.setattr('fm9.midi_transport.open_ports',
        lambda *a, **k: pytest.fail('Physical MIDI forbidden'))
    ports = ObservationPorts()
    ports.identity, ports.preset = RELEASE3302, 329
    dev = q.Connection((ports.inp, ports.outp), chassis='mk2')
    try:
        actual = dev.capture().data()
        assert actual['identity'] == list(RELEASE3302) and actual['preset'][0] == 329
        assert not dev.capabilities().verifies_writes
        assert ports.sent and all(wire.allowed(f, 'mk2') or q.extra_read(f) for f in ports.sent)
    finally:
        dev.close()


def state():
    return dict(identity=list(RELEASE3302), variant='mk2', firmware='33.02',
        preset=[329, '<EMPTY>'], scene=1, status=[], grid=[],
        bulk={'200': [0] * 1525, '201': [0] * 350}, broadcast_counts={'200': 1525, '201': 350},
        modifiers=[[0] * 25 for _ in range(32)], scenes=[[n, ''] for n in range(1, 9)])


def device(current=None, *, fail=False, corrupt=False):
    current = state() if current is None else current
    dev = object.__new__(q.Connection)
    dev._closed, dev._chassis, dev._lock = False, 'mk2', threading.RLock()
    sent = []

    def send(message):
        sent.append(message.bytes())
        if fail:
            raise OSError('Ambiguous native send')
        action = next(action for frame, action in q._STEPS if list(frame) == message.bytes())
        kind, *args = action
        if kind == 'insert':
            eid, row, col = args
            current['bulk'][str(eid)] = [7, 8]
            current['broadcast_counts'][str(eid)] = 2
            current['status'].append(dict(effect_id=eid, channel=0, bypassed=False, channels_supported=4))
            current['status'].sort(key=lambda b: b['effect_id'])
            current['grid'].append(dict(row=row-1, col=col-1, effect_id=eid, is_shunt=False, cable_in_mask=0))
        elif kind == 'delete':
            eid, = args
            del current['bulk'][str(eid)]
            del current['broadcast_counts'][str(eid)]
            current['status'] = [b for b in current['status'] if b['effect_id'] != eid]
            current['grid'] = [c for c in current['grid'] if c['effect_id'] != eid]
        elif kind == 'edge':
            eid, _, _, mask = args
            next(c for c in current['grid'] if c['effect_id'] == eid)['cable_in_mask'] = mask
        current['grid'].sort(key=lambda c: (c['row'], c['col']))
        if corrupt:
            current['bulk']['200'][0] += 1

    dev.outp = q._QualificationOutput(SimpleNamespace(send=send), 'mk2')
    dev.capture = lambda **kw: SimpleNamespace(data=lambda: deepcopy(current))
    return dev, current, sent


@pytest.mark.parametrize('preset,muted', [(True, True), (328, True), (329, False), (329, 1)])
def test_explicit_scope(preset, muted):
    with pytest.raises(ReadOnly):
        q.GridRoundTrip(None, expected_preset=preset, external_audio_muted=muted)


@pytest.mark.parametrize('change', ['identity', 'variant', 'preset', 'scene', 'grid', 'modifier', 'system'])
def test_wrong_or_nonempty_context_has_no_output(change):
    dev, now, sent = device()
    if change == 'identity': now['identity'][6] ^= 1
    elif change == 'variant': now['variant'] = 'mk1'
    elif change == 'preset': now['preset'][0] = 328
    elif change == 'scene': now['scene'] = 2
    elif change == 'grid': now['grid'] = [dict(effect_id=58)]
    elif change == 'modifier': now['modifiers'][4][8] = 46
    else: now['bulk']['201'].pop()
    with pytest.raises(ReadOnly):
        q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True)
    assert not sent


def test_fixed_order_full_round_trip_and_no_production_capability():
    dev, current, sent = device()
    original = deepcopy(current)
    run = q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True, pause=lambda _: None)
    while not run.complete: run.advance()
    assert current == original and run.index == 10
    assert sent == [list(frame) for frame, _ in q._STEPS]
    assert not dev.capabilities().verifies_writes
    with pytest.raises(ReadOnly): run.advance()


@pytest.mark.parametrize('fail,corrupt', [(True, False), (False, True)])
def test_ambiguous_output_or_unrelated_change_stops_without_retry(fail, corrupt):
    dev, _, sent = device(fail=fail, corrupt=corrupt)
    run = q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True, pause=lambda _: None)
    with pytest.raises((OSError, ReadOnly)): run.advance()
    assert run.uncertain and run.index == 1 and len(sent) == 1
    with pytest.raises(ReadOnly): run.advance()
    with pytest.raises(ReadOnly):
        q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True)
    assert len(sent) == 1


def test_expiry_and_concurrent_change_refuse_before_first_set():
    for change in ('time', 'state'):
        dev, now, sent = device()
        run = q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True)
        if change == 'time': run.deadline = time.monotonic() - 1
        else: now['scenes'][7][1] = 'Other'
        with pytest.raises(ReadOnly): run.advance()
        assert not sent and run.uncertain


@pytest.mark.parametrize('frame', [*map(lambda step: step[0], q._STEPS),
    tuple(wire.envelope(0x0A, [58, 0, 1])), tuple(wire.envelope(1, [9, 0] + [0] * 13)),
    tuple(wire.envelope(1, [0x52, 0] + [0] * 13))])
def test_direct_output_has_no_unarmed_write_authority(frame):
    dev, _, sent = device()
    with pytest.raises(ReadOnly): dev.outp.send(mido.Message('sysex', data=frame[1:-1]))
    assert not sent


def test_permission_consumed_before_ambiguous_send_or_wrong_frame():
    dev, _, sent = device(fail=True)
    frame = q._STEPS[0][0]
    dev.outp._permit = (frame, time.monotonic() + 10)
    with pytest.raises(OSError): dev.outp.send(mido.Message('sysex', data=frame[1:-1]))
    with pytest.raises(ReadOnly): dev.outp.send(mido.Message('sysex', data=frame[1:-1]))
    assert len(sent) == 1
    dev.outp._permit = (frame, time.monotonic() + 10)
    wrong = q._STEPS[1][0]
    with pytest.raises(ReadOnly): dev.outp.send(mido.Message('sysex', data=wrong[1:-1]))
    assert dev.outp._permit is None and len(sent) == 1


def test_rebind_needs_unchanged_held_editor_checkpoint():
    dev, _, _ = device()
    run = q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True, pause=lambda _: None)
    run.advance()
    replacement, now, _ = device(deepcopy(run.current))
    run.rebind(replacement)
    now['scenes'][0][1] = 'Changed'
    with pytest.raises(ReadOnly): run.rebind(replacement)
    assert run.uncertain and replacement._qualification3302_uncertain


def test_count_metadata_is_never_dropped_or_inferred_for_unrelated_blocks():
    dev, _, _ = device()
    run = q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True, pause=lambda _: None)
    before = deepcopy(run.current)
    run.advance()
    added = run.advance()
    q.verify(before, added, ('insert', 46, 5, 1))
    for key in ('46', '200', '201'):
        corrupt = deepcopy(added)
        corrupt['broadcast_counts'][key] += 1
        with pytest.raises(ValueError): q.verify(before, corrupt, ('insert', 46, 5, 1))
    corrupt = deepcopy(added)
    corrupt['bulk']['201'][0] = 33
    with pytest.raises(ValueError): q.verify(before, corrupt, ('insert', 46, 5, 1))


def test_explicit_cleanup_requires_exact_detached_comp_and_restores_complete_baseline():
    dev, _, _ = device()
    build = q.GridRoundTrip(dev, expected_preset=329, external_audio_muted=True, pause=lambda _: None)
    build.advance()
    current = build.advance()
    fresh, after, sent = device(deepcopy(current))
    clean = q.CompressorCleanup(fresh, original=build.original, expected_preset=329,
        external_audio_muted=True, pause=lambda _: None)
    while not clean.complete: clean.advance()
    assert after == build.original and len(sent) == 2 and clean.index == 2
    for field in ('bulk', 'modifiers', 'grid'):
        wrong = deepcopy(current)
        if field == 'bulk': wrong[field]['200'][0] = 8
        elif field == 'modifiers': wrong[field][0][24] = 9
        else: wrong[field][0]['cable_in_mask'] = 32
        foreign, _, calls = device(wrong)
        with pytest.raises(ValueError):
            q.CompressorCleanup(foreign, original=build.original, expected_preset=329,
                external_audio_muted=True)
        assert not calls
