"""Bound receive work before copying MIDI data, without sending anything."""
import math
import time


MAX_MESSAGES = 4096
MAX_FRAME_BYTES = 8192
MAX_TOTAL_BYTES = 65536


class Budget:
    """One deadline/counter shared by pending drain and the complete reply."""
    def __init__(self, timeout):
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not .01 <= timeout <= 5:
            raise ValueError('A bounded III receive timeout from .01 to 5 seconds is required')
        self.deadline = time.monotonic() + timeout
        self.messages = 0
        self.bytes = 0

    def check(self):
        if time.monotonic() >= self.deadline:
            raise ValueError('III receive deadline exceeded; stop without retrying a write')

    def pending(self, port, *, allow_quiet_timeout=False):
        # A quiet reply timeout keeps the existing unreadable/None contract.
        # Draining before an output is strict, and active traffic cannot use
        # this exception to extend a deadline or evade message/byte limits.
        if allow_quiet_timeout:
            if time.monotonic() >= self.deadline:
                return
        else:
            self.check()
        seen = False
        for message in port.iter_pending():
            self.check()
            seen = True
            self.messages += 1
            if self.messages > MAX_MESSAGES:
                raise ValueError('III incoming MIDI traffic limit exceeded')
            if message.type == 'sysex':
                size = len(message.data)
                if size > MAX_FRAME_BYTES or self.bytes + size > MAX_TOTAL_BYTES:
                    raise ValueError('III receive frame or total byte limit exceeded before copying')
                self.bytes += size
            yield message
        if seen or not allow_quiet_timeout:
            self.check()
