"""Explicit 33.02 Amp 1/A model-reset candidate, not an app capability.

Only model 0 and 14, already bypassed and at most -12 dB. Model loading
replaces the whole A voicing; all other observed state must survive exactly.
No implicit staging writes, re-engage, parameter edits, retry, Undo or Store.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
import re
import threading
import time

import mido

from fm9 import protocol as shared
from fm9.device import ReadOnly
from . import amp_catalog, protocol
from .live_observation import LiveReader, ObservationOutput
from .release3302_amp_writer import IDENTITY_SHA256


MODELS = {0: '59 Bassguy Bright', 14: 'Brit 800 2204 High'}
LEVEL_QUERY = tuple(protocol.envelope(1, [16, 0, 58, 0, 21, 0]))


@dataclass(frozen=True)
class AmpModelChoice:
    preset: int
    name: str

    def __post_init__(self):
        if type(self.preset) is not int or self.preset not in range(1024):
            raise ValueError('Pin the current MK2 preset, 0..1023')
        if type(self.name) is not str or self.name not in MODELS.values():
            raise ValueError('This candidate admits only exact Bassguy Bright or Brit 800 2204 High')
        # Historical inventory checks names/ordinals, NOT current write rights.
        if amp_catalog.ordinal(amp_catalog.FIRMWARE, self.name) != self.ordinal:
            raise ValueError('Catalog differs; no guessed model ID')

    @property
    def ordinal(self):
        return next(i for i, name in MODELS.items() if name == self.name)

    def frame(self):
        return protocol.envelope(1, [9, 0, 58, 0, 0, 0,
            *shared.encode_f32_septets(self.ordinal), 0, 0, 0, 0])


class ModelReadbackError(RuntimeError):
    """The model may have loaded. Inspect, never retry or automatically restore."""


class _ModelOutput(ObservationOutput):
    def __init__(self, port, chassis):
        super().__init__(port, chassis)
        self._permit = None

    @contextmanager
    def _once(self, choice):
        if type(choice) is not AmpModelChoice or self._permit is not None:
            raise ReadOnly('One typed model choice is required')
        self._permit = (threading.get_ident(), tuple(choice.frame()))
        try:
            yield
        finally:
            self._permit = None

    def send(self, message):
        frame = tuple(message.bytes()) if message.type == 'sysex' else ()
        if frame == LEVEL_QUERY:
            self.guard.check(1)
            return self._port.send(mido.Message('sysex', data=frame[1:-1]))
        if self._permit == (threading.get_ident(), frame):
            self.guard.check(1)
            self._permit = None  # Consume before transport, including failures.
            return self._port.send(mido.Message('sysex', data=frame[1:-1]))
        return super().send(message)


@dataclass(frozen=True)
class ModelReview:
    choice: AmpModelChoice
    baseline: str
    expires: float

    def preview(self):
        state = json.loads(self.baseline)['state']
        return dict(preset=self.choice.preset, scene=state['scene'], block='Amp 1',
            channel='A', before=MODELS[state['bulk']['58'][0]], after=self.choice.name,
            resets_amp_channel_voicing=True, leaves_bypassed=True, stored=False,
            warning='Loading another model resets Amp A voicing shared by other scenes. '
                'This step does not voice or engage the new model.')


class AmpModelWriter(LiveReader):
    """Separate opt-in component. Normal adapter, AI and GUI stay unchanged."""
    def __init__(self, ports=None, *, chassis='mk2'):
        if chassis != 'mk2':
            raise ReadOnly('Exact measured MK2 profile required before opening ports')
        self._review, self._uncertain = None, False
        super().__init__(ports, chassis=chassis)

    @staticmethod
    def _output(port, chassis):
        return _ModelOutput(port, chassis)

    def _send(self, frame):
        if tuple(frame) == LEVEL_QUERY:
            return self.outp.send(mido.Message('sysex', data=frame[1:-1]))
        return super()._send(frame)

    def _check_identity(self):
        if self._closed or self._uncertain or self.chassis != 'mk2':
            raise ReadOnly('Closed or uncertain model connection; no more writes')
        if hashlib.sha256(bytes(self._identity_reply())).hexdigest() != IDENTITY_SHA256:
            raise ReadOnly('Exact full 33.02 identity required; no inherited firmware approval')

    def _level(self):
        def parse(data):
            if len(data) != 58 or data[5:11] != [16, 0, 58, 0, 21, 0]:
                return None
            size = shared.decode14(data[18], data[19])
            # Exact 33.02 Level reply: 32 packed septets plus five zero bytes.
            if size != 32 or data[52:-1] != [0]*5:
                return None
            bits = ''.join(f'{b:07b}' for b in data[20:20+size])
            raw = bytes(int(bits[i:i+8], 2) for i in range(0, len(bits)-7, 8))
            text = raw.split(b'\0', 1)[0].decode('ascii', errors='replace').strip()
            match = re.fullmatch(r'(-?\d+(?:\.\d+)?) dB', text)
            return float(match[1]) if match else None
        return self._request(1, list(LEVEL_QUERY[6:-2]), parse)

    def _observe(self, choice):
        self._check_identity()
        state = self.capture().data()
        blocks = [b for b in state['status'] if b['effect_id'] == 58]
        amp = state['bulk'].get('58')
        if (state['preset'][0] != choice.preset or len(blocks) != 1
                or blocks[0]['channel'] != 0 or blocks[0]['channels_supported'] != 4
                or blocks[0]['bypassed'] is not True or amp is None or len(amp) != 568
                or amp[0] not in MODELS):
            raise ReadOnly('Current existing Amp 1/A, bypassed, with a known source model required')
        if any(words[8] == 58 for words in state['modifiers']):
            raise ReadOnly('An Amp-owned modifier forbids a whole-channel reset, even source NONE')
        level = self._level()
        if (type(level) not in (int, float) or not math.isfinite(level)
                or not -60 <= level <= -12 or abs(amp[21] / 65534 * 100 - 80 - level) > .051):
            raise ReadOnly('Independent Amp level readback must agree and be -60..-12 dB')
        if self.capture().data() != state:
            raise ReadOnly('Complete state changed during model preflight')
        self._check_identity()
        return dict(state=state, level=level)

    def review_model(self, choice):
        if type(choice) is not AmpModelChoice:
            raise ValueError('A typed AmpModelChoice is required')
        with self._lock:
            self._review = None
            state = self._observe(choice)
            self._review = ModelReview(choice, json.dumps(state, sort_keys=True), time.monotonic()+60)
            return self._review

    def apply_model(self, review, *, external_audio_muted=False, acknowledge_channel_reset=False):
        if external_audio_muted is not True or acknowledge_channel_reset is not True:
            raise ReadOnly('Confirm external mute and replacement of the shared Amp A voicing')
        with self._lock:
            if (type(review) is not ModelReview or review is not self._review
                    or time.monotonic() >= review.expires):
                raise ReadOnly('Review is expired, foreign, replaced or consumed')
            self._review = None
            before = self._observe(review.choice)
            if json.dumps(before, sort_keys=True) != review.baseline:
                raise ReadOnly('Complete state changed after review')
            if before['state']['bulk']['58'][0] == review.choice.ordinal:
                return dict(verified=True, sent=False, stored=False)
            if time.monotonic() >= review.expires:
                raise ReadOnly('Review expired during preflight')
            success = False
            try:
                with self.outp._once(review.choice):
                    self.outp.send(mido.Message('sysex', data=review.choice.frame()[1:-1]))
                for _ in range(3):
                    time.sleep(.15)
                    after = self._observe(review.choice)
                    actual = after['state']['bulk']['58']
                    wanted = before['state']['bulk']['58']
                    unchanged = deepcopy(after)
                    unchanged['state']['bulk']['58'][:142] = wanted[:142]
                    if (actual[0] == review.choice.ordinal and actual[21] == wanted[21]
                            and actual[28] == wanted[28] and unchanged == before):
                        success = True
                        return dict(verified=True, sent=True, stored=False)
                raise ModelReadbackError('Model/reset preservation not verified; no retry or rollback')
            except Exception as error:
                raise ModelReadbackError('Model may have loaded; inspection required, no retry or Undo') from error
            finally:
                if not success:
                    self._uncertain = True
