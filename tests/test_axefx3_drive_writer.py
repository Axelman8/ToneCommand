"""Synthetic independent traffic; physical qualification is recorded separately."""
from copy import deepcopy
from dataclasses import replace
import ast
import json
from pathlib import Path
import struct
import threading

import mido
import pytest

from devices.axefx3 import protocol as p
from devices.axefx3.adapter import ReadOnlyOutput
from devices.axefx3.drive_writer import DriveEdit, DriveWriter, DriveReadbackError
from fm9.device import ReadOnly
from fm9.safety import BrickGuardRefusal
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_live_observation import ObservationPorts


class DrivePorts(ObservationPorts):
    def __init__(self):
        super().__init__()
        self.identity = RELEASE3302
        self.cells.append((5, 0, 118, False, 0))
        self.words[118] = [8, 0, 32767, 0, 65534, 0, 43987, 0, 0, 65534,
            6, 32964, 32767, 32767, 31268, 32767, 0, 1, 32767, 65534, 32767, 1,
            32767, 32767, 32767, 32767, 32767, 32767, 32767, 32767, 32767, 32767,
            18, 1, 18, 1, 32767, 32767, 32767, 0, 0, 1, 32767, 0] * 4
        self.writes, self.behavior, self.channel, self.bypassed = [], 'apply', 0, True

    def send(self, message):
        f = message.bytes()
        if f[5] == 1 and f[6:8] in ([9, 0], [82, 0]):
            self.writes.append(f)
            if self.behavior == 'raise':
                raise OSError('Unknown transport result')
            if self.behavior == 'ignore':
                return
            assert f[8:10] == [118, 0] and f[10] in (1, 2, 4) and f[11] == 0
            bits = sum(b << (7*i) for i, b in enumerate(f[12:17]))
            value = struct.unpack('<f', bits.to_bytes(4, 'little'))[0]
            self.words[118][f[10]] = round(value * 65534)
            if self.behavior == 'other_channel': self.words[118][45] += 1
            if self.behavior == 'other_param': self.words[118][6] += 1
            if self.behavior == 'system': self.words[200][0] -= 1
            if self.behavior == 'other_block': self.words[58][0] -= 1
            if self.behavior == 'modifier': self.words[34][24] -= 1
            if self.behavior == 'channel': self.channel = 1
            if self.behavior == 'bypass': self.bypassed = False
            return
        if f[5:10] == [1, 16, 0, 118, 0]:
            self.sent.append(f)
            pid = f[10]
            scale = 100 if pid == 4 else 10
            value = self.words[118][pid] / 65534 * scale
            if self.behavior == 'display_wrong': value += 1
            text = f'{value:.2f}' + (' %' if pid == 4 else '')
            if self.behavior == 'wrong_units': text += ' Hz'
            # Retained bytes after NUL are normal in the actual fixed buffer.
            raw = (text+'\0Block').encode().ljust(28, b'\0')
            if self.behavior == 'no_nul': raw = b'7' * 28
            bits = ''.join(f'{b:08b}' for b in raw)
            data = [int(bits[i:i+7], 2) for i in range(0, 224, 7)]
            if self.behavior == 'short': data.pop()
            padding = [0]*5
            if self.behavior == 'padding': padding[-1] = 1
            self.queue.append(mido.Message('sysex', data=p.envelope(1,
                [16, 0, 118, 0, pid, 0, *([0]*7), len(data), 0, *data, *padding])[1:-1]))
            return
        super().send(message)

    def answer(self, f):
        if f[5] == 19:
            return [p.envelope(19, [118, 0, 64+2*self.channel+int(self.bypassed),
                58, 0, 64, 78, 1, 64, 72, 1, 16, 73, 1, 16])[1:-1]]
        return super().answer(f)


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports', lambda *a, **k: pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.drive_writer.time.sleep', lambda _: None)
    ports = DrivePorts()
    dev = DriveWriter((ports.inp, ports.outp))
    yield dev, ports
    dev.close()


@pytest.mark.parametrize('control,value,pid,septets', [
    ('drive', 2.5, 1, [0, 0, 0, 116, 3]),
    ('mix', 35, 4, [51, 102, 76, 117, 3])])
def test_review_write_display_and_whole_observed_preservation(device, control, value, pid, septets):
    dev, ports = device
    original = dev.capture().data()
    edit = DriveEdit(323, control, value)
    review = dev.review_drive(edit)
    assert review.preview()['shared_channel'] and review.preview()['leaves_bypassed'] and not ports.writes
    assert dev.apply_drive(review, external_audio_muted=True) == dict(verified=True, sent=True, stored=False)
    assert len(ports.writes) == 1
    assert ports.writes[0][6:12] == [9, 0, 118, 0, pid, 0]
    assert ports.writes[0][12:17] == septets
    after = dev.capture().data()
    after['bulk']['118'][pid] = original['bulk']['118'][pid]
    assert after == original
    assert not dev.capabilities().verifies_writes and not dev.capabilities().stores_presets
    with pytest.raises(ReadOnly): dev.apply_drive(review, external_audio_muted=True)


def test_matching_current_value_is_readonly_noop(device):
    dev, ports = device
    review = dev.review_drive(DriveEdit(323, 'tone', 5))
    assert not dev.apply_drive(review, external_audio_muted=True)['sent']
    assert not ports.writes


@pytest.mark.parametrize('preset', [True, -1, 1024, '323', 323.0])
def test_bad_target(preset):
    with pytest.raises(ValueError): DriveEdit(preset, 'mix', 35)


@pytest.mark.parametrize('control,value', [('level', -12), ('feedback', 2), ('rate', 1),
    ('Drive', 4), ('mix', 100.1), ('mix', -1), ('drive', 10.1),
    ('drive', .01), ('drive', True), ('mix', float('nan')), ('mix', float('inf')),
    ('mix', '35'), ('mix', 35.01)])
def test_no_guessing_clamping_or_unmeasured_control(control, value):
    with pytest.raises(ValueError): DriveEdit(323, control, value)


@pytest.mark.parametrize('fault', ['model', 'layout', 'channel', 'modifier',
    'identity', 'target', 'system', 'wrong_units', 'display_wrong', 'short', 'padding', 'no_nul'])
def test_preflight_fault_sends_nothing(device, fault):
    dev, ports = device
    review = dev.review_drive(DriveEdit(323, 'mix', 35))
    if fault == 'model': ports.words[118][0] = 1
    elif fault == 'layout': ports.words[118].pop()
    elif fault == 'channel': ports.channel = 1
    elif fault == 'modifier': ports.words[3][8:10] = [118, 4]
    elif fault == 'identity': ports.identity = tuple(p.envelope(8, [33, 2])[1:-1])
    elif fault == 'target': ports.preset = 324
    elif fault == 'system': ports.words[200][0] -= 1
    else: ports.behavior = fault
    with pytest.raises((ReadOnly, ValueError)):
        dev.apply_drive(review, external_audio_muted=True)
    assert not ports.writes


@pytest.mark.parametrize('fault', ['raise', 'ignore', 'other_channel', 'other_param',
    'system', 'other_block', 'modifier', 'channel', 'bypass'])
def test_uncertain_write_latches_and_never_retries_or_restores(device, fault):
    dev, ports = device
    review = dev.review_drive(DriveEdit(323, 'drive', 2.5))
    ports.behavior = fault
    with pytest.raises(DriveReadbackError):
        dev.apply_drive(review, external_audio_muted=True)
    assert dev._uncertain and len(ports.writes) == 1
    with pytest.raises(ReadOnly): dev.review_drive(DriveEdit(323, 'mix', 35))
    assert len(ports.writes) == 1


def test_foreign_replaced_expired_review_and_explicit_mute(device, monkeypatch):
    dev, ports = device
    old = dev.review_drive(DriveEdit(323, 'mix', 35))
    new = dev.review_drive(DriveEdit(323, 'mix', 40))
    for bad in (old, replace(new), None):
        with pytest.raises(ReadOnly): dev.apply_drive(bad, external_audio_muted=True)
    for consent in (False, 1, None):
        with pytest.raises(ReadOnly): dev.apply_drive(new, external_audio_muted=consent)
    monkeypatch.setattr('devices.axefx3.drive_writer.time.monotonic', lambda: new.expires+1)
    with pytest.raises(ReadOnly): dev.apply_drive(new, external_audio_muted=True)
    assert not ports.writes


@pytest.mark.parametrize('chassis', ['mk1', 'unknown', 'turbo'])
def test_unqualified_chassis_refused_before_open(chassis, monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports', lambda *a, **k: pytest.fail('No MIDI'))
    with pytest.raises(ReadOnly): DriveWriter(chassis=chassis)


def test_direct_and_cross_thread_mutations_refused(device):
    dev, ports = device
    edit = DriveEdit(323, 'mix', 35)
    frames = [edit.frame(), p.envelope(1, [9, 0, 118, 0, 12, 0]+[0]*9),
        p.envelope(1, [82, 0]+[0]*13), p.envelope(12, [0])]
    for frame in frames:
        for out in (dev.outp, ReadOnlyOutput(ports.outp, 'mk2')):
            with pytest.raises((ReadOnly, BrickGuardRefusal)):
                out.send(mido.Message('sysex', data=frame[1:-1]))
    with pytest.raises(ReadOnly): dev.outp.send(mido.Message('control_change', control=7, value=127))
    denied = []
    with dev.outp._once(edit):
        def foreign():
            try: dev.outp.send(mido.Message('sysex', data=edit.frame()[1:-1]))
            except ReadOnly: denied.append(True)
        thread = threading.Thread(target=foreign)
        thread.start(); thread.join()
        dev.outp.send(mido.Message('sysex', data=edit.frame()[1:-1]))
        with pytest.raises(ReadOnly): dev.outp.send(mido.Message('sysex', data=edit.frame()[1:-1]))
    assert denied == [True] and len(ports.writes) == 1


def test_uncertainty_handler_is_explicitly_audited():
    root = Path(__file__).resolve().parents[1]
    source = (root/'devices/axefx3/drive_writer.py').read_text(encoding='utf-8')
    broad = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ExceptHandler)
        and isinstance(n.type, ast.Name) and n.type.id == 'Exception']
    records = json.loads((root/'tests/data/broad_except_audit.json').read_text(encoding='utf-8'))['component_blocks']
    own = [r for r in records if r['file'] == 'devices/axefx3/drive_writer.py']
    assert len(broad) == len(own) == 1
    assert own[0]['function'] == 'DriveWriter.apply_drive'


@pytest.mark.parametrize('control,pid', [('drive',1),('tone',2),('mix',4)])
def test_zero_is_an_explicit_set_not_the_zero_get_sentinel(device, control, pid):
    dev, ports = device
    ports.words[118][pid] = 32767
    edit = DriveEdit(323, control, 0.)
    review = dev.review_drive(edit)
    assert dev.apply_drive(review, external_audio_muted=True)['sent']
    assert ports.words[118][pid] == 0 and len(ports.writes) == 1
    assert ports.writes[0][6:17] == [82,0,118,0,pid,0,*([0]*5)]
    assert DriveEdit(323, control, -0.0).frame() == edit.frame()
    literal_get_sentinel = p.envelope(1, [9,0,118,0,pid,0,*([0]*9)])
    with pytest.raises(ReadOnly): dev.outp.send(mido.Message('sysex', data=literal_get_sentinel[1:-1]))
    assert len(ports.writes) == 1


def test_active_drive_is_refused_before_any_scalar_write(device):
    dev, ports = device
    ports.bypassed = False
    with pytest.raises(ReadOnly): dev.review_drive(DriveEdit(323, 'tone', 6))
    assert not ports.writes


