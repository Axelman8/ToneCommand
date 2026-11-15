"""Closed 33.02 grid qualification, not an application or AI capability.

Only a detached Compressor 1/Drive 1 horizontal round trip on empty329/S1.
No parameter, model, level, scene, recall, Store, controller or memory SET.
Older measured literals are hypotheses until independent native acceptance.
"""
from copy import deepcopy
import hashlib
import time

import mido

from fm9.device import ReadOnly
from . import firmware_identity, readonly_protocol as wire
from .live_observation import LiveReader, ObservationOutput, extra_read
from .official_grid_fixture import sequence, verify as verify_grid


_STEPS = sequence('horizontal')
_LITERALS = frozenset(frame for frame, _ in _STEPS)
_LIFETIME_SECONDS = 900


def verify(before, after, action):
    """Retain the newer reader's per-block count metadata during topology edits."""
    wanted_counts = dict(before['broadcast_counts'])
    kind, *args = action
    if kind == 'insert':
        eid = str(args[0])
        if eid in wanted_counts or after['broadcast_counts'].get(eid) != len(after['bulk'][eid]):
            raise ValueError('Only the newly counted complete block may be added')
        wanted_counts[eid] = len(after['bulk'][eid])
    elif kind == 'delete':
        del wanted_counts[str(args[0])]
    if wanted_counts != after['broadcast_counts']:
        raise ValueError('Unrequested broadcast count metadata changed')
    old, new = deepcopy(before), deepcopy(after)
    del old['broadcast_counts'], new['broadcast_counts']
    verify_grid(old, new, action)


class _QualificationOutput(ObservationOutput):
    """Only read requests or a consumed exact one-use fixture permission."""
    def __init__(self, port, chassis):
        super().__init__(port, chassis)
        self._permit = None

    def send(self, message):
        frame = tuple(message.bytes()) if message.type == 'sysex' else ()
        if wire.allowed(list(frame), self._chassis) or extra_read(list(frame)):
            return super().send(message)
        permit, self._permit = self._permit, None
        if (permit is None or frame not in _LITERALS or permit[0] != frame
                or time.monotonic() >= permit[1] or self._chassis != 'mk2'):
            raise ReadOnly('Only a fresh one-use 33.02 grid fixture step is allowed')
        self.guard.check(frame[5])
        self._port.send(mido.Message('sysex', data=frame[1:-1]))


class Connection(LiveReader):
    """Opt-in developer connection; default capabilities remain read-only."""
    @staticmethod
    def _output(port, chassis):
        return _QualificationOutput(port, chassis)


class GridRoundTrip:
    """Fixed ten steps, complete readback and sticky failure, never retries SETs.

    The caller can release/reacquire MIDI for an independent editor inspection
    at a settled checkpoint. Rebinding only accepts a fresh Connection and
    requires the same complete checkpoint before another step can be sent.
    """
    _operations = _STEPS

    def _init_scope(self, dev, expected_preset, external_audio_muted, pause):
        if (type(expected_preset) is not int or expected_preset != 329
                or external_audio_muted is not True):
            raise ReadOnly('Explicit muted test329 is required')
        self.dev = self._connection(dev)
        self.pause = pause
        self.index = 0
        self.uncertain = False
        self.history = []
        self.deadline = time.monotonic() + _LIFETIME_SECONDS

    def __init__(self, dev, *, expected_preset, external_audio_muted, pause=time.sleep):
        self._init_scope(dev, expected_preset, external_audio_muted, pause)
        self.original = self._snapshot()
        if (self.original['grid'] or set(self.original['bulk']) != {'200', '201'}
                or any(w[0] != 0 or w[8] != 0 for w in self.original['modifiers'])):
            raise ReadOnly('Empty329 without assigned modifiers is required')
        self.current = deepcopy(self.original)

    @staticmethod
    def _connection(dev):
        if (not isinstance(dev, Connection) or dev._closed
                or getattr(dev, '_qualification3302_uncertain', False)
                or not isinstance(dev.outp, _QualificationOutput)):
            raise ReadOnly('Fresh qualification connection required after any uncertainty')
        return dev

    def _snapshot(self):
        self._connection(self.dev)
        now = self.dev.capture(max_reads=3).data()
        if (hashlib.sha256(bytes(now['identity'])).hexdigest()
                != firmware_identity.RELEASE3302_IDENTITY_SHA256
                or now['variant'] != 'mk2' or now['preset'][0] != 329 or now['scene'] != 1
                or len(now['bulk']['200']) != 1525 or len(now['bulk']['201']) != 350):
            raise ReadOnly('Exact 33.02 Mark II identity and329/S1 context required')
        return now

    def rebind(self, dev):
        """After editor inspection, recheck the same held checkpoint, no SET."""
        if self.uncertain or self.complete or time.monotonic() >= self.deadline:
            raise ReadOnly('Fixture is stopped, complete or expired')
        self.dev = self._connection(dev)
        success = False
        try:
            if self._snapshot() != self.current:
                raise ReadOnly('Editor checkpoint changed; no further fixture output')
            success = True
        finally:
            if not success:
                self.uncertain = True
                self.dev._qualification3302_uncertain = True

    @property
    def complete(self):
        return not self.uncertain and self.index == len(self._operations)

    def advance(self):
        if self.uncertain or self.complete:
            raise ReadOnly('Fixture is stopped or complete')
        success = False
        try:
            with self.dev._lock:
                if time.monotonic() >= self.deadline:
                    raise ReadOnly('Fixture permission expired')
                if self._snapshot() != self.current:
                    raise ReadOnly('Concurrent state change; no further output')
                frame, action = self._operations[self.index]
                self.index += 1  # Consume before output, even if the send fails.
                self.dev.outp._permit = (frame, self.deadline)
                try:
                    self.dev.outp.send(mido.Message('sysex', data=frame[1:-1]))
                finally:
                    self.dev.outp._permit = None
                for _ in range(6):
                    self.pause(.15)
                    after = self._snapshot()
                    try:
                        verify(self.current, after, action)
                    except (ValueError, KeyError, StopIteration):
                        continue
                    break
                else:
                    raise ReadOnly('Fixture state did not settle; no repeat SET or automatic rollback')
                self.current = after
                self.history.append(dict(index=self.index, action=action))
                if self.complete and self.current != self.original:
                    raise ReadOnly('Full original state was not restored')
                success = True
                return deepcopy(after)
        finally:
            if not success:
                self.uncertain = True
                self.dev._qualification3302_uncertain = True


class CompressorCleanup(GridRoundTrip):
    """Explicit removal of the independently inspected, detached test Comp1.

    This is not an automatic rollback. The caller must retain the full empty
    pre-test state. A fresh connection must differ by exactly this one block,
    with no cables or other parameter, modifier, system or identity changes.
    """
    _operations = _STEPS[8:]

    def __init__(self, dev, *, original, expected_preset, external_audio_muted, pause=time.sleep):
        self._init_scope(dev, expected_preset, external_audio_muted, pause)
        current = self._snapshot()
        if (original.get('grid') or set(original.get('bulk', {})) != {'200', '201'}
                or set(original.get('broadcast_counts', {})) != {'200', '201'}):
            raise ReadOnly('Complete original empty baseline is required for explicit cleanup')
        verify(original, current, ('insert', 46, 5, 1))
        self.original, self.current = deepcopy(original), current
