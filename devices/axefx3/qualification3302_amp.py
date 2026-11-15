"""Captured detached Amp1 fixture, not general placement or app permission."""
from copy import deepcopy
import time

import mido

from fm9.device import ReadOnly
from . import qualification3302 as base, readonly_protocol as wire, row_fixture
from .live_observation import ObservationOutput, extra_read


_STEPS = (
    (tuple(row_fixture.select(1, 4)), ('select',)),
    (tuple(row_fixture.insert(1, 4)), ('insert', 58, 1, 4)),
    (tuple(row_fixture.select(1, 4)), ('select',)),
    (tuple(row_fixture.delete(1, 4)), ('delete', 58)),
)
_LITERALS = frozenset(frame for frame, _ in _STEPS)


class _Output(base._QualificationOutput):
    def send(self, message):
        frame = tuple(message.bytes()) if message.type == 'sysex' else ()
        if wire.allowed(list(frame), self._chassis) or extra_read(list(frame)):
            return ObservationOutput.send(self, message)
        permit, self._permit = self._permit, None
        if (permit is None or frame not in _LITERALS or permit[0] != frame
                or time.monotonic() >= permit[1] or self._chassis != 'mk2'):
            raise ReadOnly('Only one fresh captured detached Amp fixture step is allowed')
        self.guard.check(frame[5])
        self._port.send(mido.Message('sysex', data=frame[1:-1]))


class Connection(base.Connection):
    @staticmethod
    def _output(port, chassis):
        return _Output(port, chassis)


class Fixture(base.GridRoundTrip):
    """Fixed row1/column4, full original preservation and no input/output.

    After inspection, a separate Gain/Mid writer may explicitly change and
    restore the detached Amp. The fixture cannot resume removal unless the
    complete held post-insertion checkpoint matches again.
    """
    _operations = _STEPS


class Cleanup(Fixture):
    """Explicit removal only after complete restoration of the detached Amp.

    The retained original empty baseline must differ from a fresh full read
    by exactly one disconnected Amp1 at row1/column4. No scalar SET, arbitrary
    recovery, automatic rollback or removal of an unrelated node is permitted.
    """
    _operations = _STEPS[2:]

    def __init__(self, dev, *, original, expected_preset, external_audio_muted, pause=time.sleep):
        self._init_scope(dev, expected_preset, external_audio_muted, pause)
        current = self._snapshot()
        if (original.get('grid') or set(original.get('bulk', {})) != {'200', '201'}
                or set(original.get('broadcast_counts', {})) != {'200', '201'}):
            raise ReadOnly('Complete original empty baseline is required')
        base.verify(original, current, ('insert', 58, 1, 4))
        self.original, self.current = deepcopy(original), current
