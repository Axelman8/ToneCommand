"""Explicit 33.02 Delay 1/A Time, Feedback and Mix component, not app registration.

Existing bypassed Digital Mono only. No block insertion, model, bypass or level,
tempo, channel, scene, modifier, Store or global writes. Whole observed state
survives except the addressed scalar. Physical sound is not measured here.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
import re
import struct
import threading
import time

import mido

from fm9 import protocol as shared
from fm9.device import ReadOnly
from . import protocol
from .live_observation import LiveReader, ObservationOutput


IDENTITY_SHA256 = '7f6b964ac95cdab2512926d6f735a32328e133d76475b1aea7e443cd637ee0e5'
CONTROLS = {'time': (2, 1000, 1, 2000), 'feedback': (4, 100, 0, 35), 'mix': (17, 100, 0, 50)}


def display_query(pid):
    return protocol.envelope(1, [16, 0, 70, 0, pid, 0])


@dataclass(frozen=True)
class DelayEdit:
    """One current-preset proposal, never a transport authorization."""
    preset: int
    control: str
    value: float

    def __post_init__(self):
        if type(self.preset) is not int or self.preset not in range(1024):
            raise ValueError('Pin the current MK2 wire preset, 0..1023')
        if type(self.control) is not str or self.control not in CONTROLS:
            raise ValueError('Only Delay 1/A Time, Feedback or Mix is measured')
        _, _, low, high = CONTROLS[self.control]
        if (type(self.value) not in (int, float) or not math.isfinite(self.value)
                or not low <= self.value <= high
                or abs(self.value * 10 - round(self.value * 10)) > 1e-8
                or (self.control == 'time' and self.value != int(self.value))):
            raise ValueError('Use integer milliseconds or percent tenths; bounded values, explicit zero setter, no clamp')

    @property
    def pid(self):
        return CONTROLS[self.control][0]

    @property
    def scale(self):
        return CONTROLS[self.control][1]

    @property
    def tolerance(self):
        return .51 if self.control == 'time' else .11 if self.control == 'feedback' else .051

    def from_word(self, word):
        if self.control == 'time':
            return 1 + word / 65534 * 15999
        return word / 65534 * (200 if self.control == 'feedback' else 100) - (100 if self.control == 'feedback' else 0)

    def expected_word(self):
        if self.control == 'time':
            return round((self.value - 1) / 15999 * 65534)
        return round((self.value + (100 if self.control == 'feedback' else 0)) / (200 if self.control == 'feedback' else 100) * 65534)

    def frame(self):
        scalar = (.5 if self.control == 'feedback' else 0.0) if self.value == 0 else struct.unpack('<f', struct.pack('<f', self.value))[0] / self.scale
        return protocol.envelope(1, [82 if self.value == 0 else 9, 0, 70, 0, self.pid, 0,
            *shared.encode_f32_septets(scalar), 0, 0, 0, 0])


class DelayReadbackError(RuntimeError):
    """A scalar may have changed; inspect, never retry or auto-restore."""


class _DelayOutput(ObservationOutput):
    def __init__(self, port, chassis):
        super().__init__(port, chassis)
        self._permit = None

    @contextmanager
    def _once(self, edit):
        if type(edit) is not DelayEdit or self._permit is not None:
            raise ReadOnly('One typed DelayEdit required')
        checked = DelayEdit(edit.preset, edit.control, edit.value)
        self._permit = (threading.get_ident(), tuple(checked.frame()))
        try:
            yield
        finally:
            self._permit = None

    def send(self, message):
        frame = tuple(message.bytes()) if message.type == 'sysex' else ()
        if frame in tuple(tuple(display_query(pid)) for pid in (2, 4, 9, 17)):
            self.guard.check(1)
            return self._port.send(mido.Message('sysex', data=frame[1:-1]))
        if self._permit == (threading.get_ident(), frame):
            self.guard.check(1)
            self._permit = None  # Consume before transport, even on failure.
            return self._port.send(mido.Message('sysex', data=frame[1:-1]))
        return super().send(message)


@dataclass(frozen=True)
class DelayReview:
    edit: DelayEdit
    baseline: str
    expires: float

    def preview(self):
        before = json.loads(self.baseline)
        return dict(preset=self.edit.preset, scene=before['state']['scene'],
            block='Delay 1', channel='A', model='Digital Mono',
            control=self.edit.control, before=before['shown'], after=self.edit.value,
            shared_channel=True, stored=False, leaves_bypassed=True,
            warning='Other scenes using Delay A share this scalar. The effect stays bypassed; routing stays unchanged.')


class DelayWriter(LiveReader):
    """Opt-in bounded writer; the ordinary adapter remains read-only."""
    def __init__(self, ports=None, *, chassis='mk2'):
        if chassis != 'mk2':
            raise ReadOnly('Physical MK1 qualification is separate')
        self._review, self._uncertain = None, False
        super().__init__(ports, chassis=chassis)

    @staticmethod
    def _output(port, chassis):
        return _DelayOutput(port, chassis)

    def _send(self, frame):
        self.outp.send(mido.Message('sysex', data=frame[1:-1]))

    def set_chassis(self, chassis):
        if chassis != 'mk2':
            raise ReadOnly('The measured writer connection is pinned to MK2')
        super().set_chassis(chassis)

    def _identity(self):
        if self._closed or self._uncertain or self.chassis != 'mk2':
            raise ReadOnly('Reconnect after uncertainty; exact measured MK2 required')
        if hashlib.sha256(bytes(self._identity_reply())).hexdigest() != IDENTITY_SHA256:
            raise ReadOnly('Exact 33.02 identity differs; no inherited write approval')

    def _text(self, pid):
        if type(pid) is not int or pid not in (2, 4, 9, 17):
            raise ReadOnly('Only measured scalar/tempo display GETs; model GET is not preservation-safe')
        def parse(data):
            if (len(data) != 58 or data[5:11] != [16, 0, 70, 0, pid, 0]
                    or data[18:20] != [32, 0] or data[52:-1] != [0]*5):
                return None
            bits = ''.join(f'{b:07b}' for b in data[20:52])
            raw = bytes(int(bits[i:i+8], 2) for i in range(0, 224, 8))
            return raw.split(b'\0', 1)[0].decode('ascii', errors='strict').strip() if b'\0' in raw else None
        return self._request(1, display_query(pid)[6:-2], parse)

    def _display(self, edit):
        text = self._text(edit.pid)
        if edit.control == 'time':
            match = re.fullmatch(r'(\d{1,5}(?:\.\d{1,3})?) (ms|s)', text or '')
            return float(match[1]) * (1000 if match[2] == 's' else 1) if match else None
        match = re.fullmatch(r'(-?\d{1,3}\.\d{1,2}) %', text or '')
        return float(match[1]) if match else None

    def _observe(self, edit):
        self._identity()
        state = self.capture().data()
        block = [b for b in state['status'] if b['effect_id'] == 70]
        words = state['bulk'].get('70')
        if (state['preset'][0] != edit.preset or len(block) != 1
                or block[0]['channel'] != 0 or block[0]['channels_supported'] != 4
                or not block[0]['bypassed']
                or words is None or len(words) != 356 or words[0:2] != [0, 0]
                or not 0 <= words[edit.pid] <= 65534):
            raise ReadOnly('Current target and existing bypassed Digital Mono Delay 1/A required')
        if any(words[8:10] in ([70, edit.pid], [70, 9]) for words in state['modifiers']):
            raise ReadOnly('The scalar is modifier-owned, even with source NONE')
        if words[9] != 0 or self._text(9) != 'NONE':
            raise ReadOnly('Verified existing Tempo NONE required; this component never changes it')
        shown = self._display(edit)
        low, high = (1, 16000) if edit.control == 'time' else (-100, 100) if edit.control == 'feedback' else (0, 100)
        if (type(shown) not in (int, float) or not low <= shown <= high
                or abs(edit.from_word(words[edit.pid]) - shown) > edit.tolerance):
            raise ReadOnly('Independent display and whole-block scalar disagree')
        if self.capture().data() != state:
            raise ReadOnly('Complete observed state changed during display read')
        self._identity()
        return dict(state=state, shown=shown)

    def review_delay(self, edit):
        if type(edit) is not DelayEdit:
            raise ValueError('An explicit DelayEdit is required')
        with self._lock:
            self._review = None
            before = self._observe(edit)
            self._review = DelayReview(edit, json.dumps(before, sort_keys=True), time.monotonic()+60)
            return self._review

    def apply_delay(self, review, *, external_audio_muted=False):
        if external_audio_muted is not True:
            raise ReadOnly('Confirm muted external monitoring, not just device level')
        with self._lock:
            if (type(review) is not DelayReview or review is not self._review
                    or time.monotonic() >= review.expires):
                raise ReadOnly('Review is stale, foreign, consumed or expired')
            self._review = None
            before = self._observe(review.edit)
            if json.dumps(before, sort_keys=True) != review.baseline:
                raise ReadOnly('Observed state changed since review')
            edit = review.edit
            expected = edit.expected_word()
            if abs(before['shown']-edit.value) <= edit.tolerance and abs(before['state']['bulk']['70'][edit.pid]-expected) <= 1:
                return dict(verified=True, sent=False, stored=False)
            if time.monotonic() >= review.expires:
                raise ReadOnly('Review expired during preflight')
            success = False
            try:
                with self.outp._once(edit):
                    self._send(edit.frame())
                for _ in range(3):
                    time.sleep(.15)
                    after = self._observe(edit)
                    unchanged = deepcopy(after)
                    actual = unchanged['state']['bulk']['70'][edit.pid]
                    unchanged['state']['bulk']['70'][edit.pid] = before['state']['bulk']['70'][edit.pid]
                    unchanged['shown'] = before['shown']
                    if unchanged != before:
                        raise DelayReadbackError('Other observed state changed; stopped')
                    if abs(after['shown']-edit.value) <= edit.tolerance and abs(actual-expected) <= 1:
                        success = True
                        return dict(verified=True, sent=True, stored=False)
                raise DelayReadbackError('Scalar not verified; no write retry')
            except Exception as error:
                raise DelayReadbackError('Write may have happened; inspect before reconnecting') from error
            finally:
                if not success:
                    self._uncertain = True
