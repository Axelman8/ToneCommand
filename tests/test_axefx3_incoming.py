"""Bounded pending iteration, including clock floods and pre-copy limits."""
from types import SimpleNamespace
import mido
import pytest

from devices.axefx3 import incoming, protocol
from devices.axefx3.adapter import AxeFxIII
from devices.axefx3.readonly_adapter import AxeFxIII as ReadOnlyIII
from devices.axefx3.amp_writer import AmpWriter
from tests.test_axefx3_adapter import Ports
from tests.test_axefx3_amp_writer import AmpPorts


@pytest.mark.parametrize('timeout', [True, False, 0, -.1, .001, 5.1, float('nan'), float('inf'), None, '1'])
def test_timeout_has_an_explicit_finite_bound(timeout):
    with pytest.raises(ValueError, match='bounded'):
        incoming.Budget(timeout)


def test_realtime_messages_consume_the_shared_traffic_limit(monkeypatch):
    monkeypatch.setattr(incoming, 'MAX_MESSAGES', 3)
    budget = incoming.Budget(1)
    def pending():
        while True:
            yield mido.Message('clock')
    with pytest.raises(ValueError, match='traffic'):
        list(budget.pending(SimpleNamespace(iter_pending=pending)))
    assert budget.messages == 4


def test_oversized_frame_is_not_copied_or_decoded():
    class Huge:
        def __len__(self):
            return incoming.MAX_FRAME_BYTES + 1
        def __iter__(self):
            pytest.fail('Oversized data must not be copied')
    port = SimpleNamespace(iter_pending=lambda: iter([SimpleNamespace(type='sysex', data=Huge())]))
    with pytest.raises(ValueError, match='before copying'):
        list(incoming.Budget(1).pending(port))


def test_byte_limit_carries_across_pending_batches(monkeypatch):
    monkeypatch.setattr(incoming, 'MAX_TOTAL_BYTES', 10)
    message = mido.Message('sysex', data=[0] * 6)
    port = SimpleNamespace(iter_pending=lambda: iter([message]))
    budget = incoming.Budget(1)
    assert list(budget.pending(port)) == [message]
    with pytest.raises(ValueError, match='before copying'):
        list(budget.pending(port))
    assert budget.bytes == 6


def test_slow_empty_drain_cannot_escape_the_deadline(monkeypatch):
    ticks = [0.]
    monkeypatch.setattr(incoming.time, 'monotonic', lambda: ticks[0])
    budget = incoming.Budget(1)
    def pending():
        ticks[0] = 2.
        yield from ()
    with pytest.raises(ValueError, match='deadline'):
        list(budget.pending(SimpleNamespace(iter_pending=pending)))


def test_expired_quiet_reply_remains_unreadable_not_a_success(monkeypatch):
    ticks = [0.]
    monkeypatch.setattr(incoming.time, 'monotonic', lambda: ticks[0])
    budget = incoming.Budget(1)
    ticks[0] = 2.
    def forbidden():
        pytest.fail('No input access after the reply deadline')
    assert list(budget.pending(SimpleNamespace(iter_pending=forbidden), allow_quiet_timeout=True)) == []


def test_empty_quiet_poll_does_not_race_a_second_deadline_check(monkeypatch):
    ticks = iter([0., .999, 1.001])
    monkeypatch.setattr(incoming.time, 'monotonic', lambda: next(ticks))
    budget = incoming.Budget(1)
    port = SimpleNamespace(iter_pending=lambda: iter(()))
    assert list(budget.pending(port, allow_quiet_timeout=True)) == []
    assert next(ticks) == 1.001


@pytest.fixture(params=['full_request', 'readonly_request', 'full_bulk', 'amp_bulk'])
def connection(request):
    if request.param == 'amp_bulk':
        ports = AmpPorts()
        dev = AmpWriter((ports.inp, ports.outp))
        port = ports.inp
        read = lambda: dev._bulk(58, timeout=.05)
    else:
        ports = Ports()
        adapter = ReadOnlyIII if request.param == 'readonly_request' else AxeFxIII
        dev = adapter(ports=(ports, ports))
        port = ports
        if request.param == 'full_bulk':
            read = lambda: dev.bulk_read(70, timeout=.05)
        elif request.param == 'full_request':
            read = lambda: dev._request(protocol.envelope(8, []), tuple, timeout=.05)
        else:
            read = lambda: dev._request(8, [], tuple, timeout=.05)
    try:
        yield dev, ports, port, read
    finally:
        dev.close()


@pytest.mark.parametrize('phase', ['drain', 'reply'])
def test_each_reader_checks_deadline_inside_an_infinite_clock_iterator(connection, monkeypatch, phase):
    dev, ports, port, read = connection
    ticks = [0.]
    before = len(ports.sent)
    monkeypatch.setattr(incoming.time, 'monotonic', lambda: ticks[0])
    def pending():
        if phase == 'drain' or len(ports.sent) > before:
            while True:
                ticks[0] += .01
                yield mido.Message('clock')
    monkeypatch.setattr(port, 'iter_pending', pending)
    with pytest.raises(ValueError, match='deadline'):
        read()
    assert ticks[0] <= .07
    assert len(ports.sent) == before + (phase == 'reply')


def test_closed_full_bulk_does_not_drain_or_send(connection, monkeypatch):
    dev, ports, port, read = connection
    before = len(ports.sent)
    dev.close()
    def forbidden():
        pytest.fail('Closed connections must not touch the input')
    monkeypatch.setattr(port, 'iter_pending', forbidden)
    from fm9.device import FM9NotFound
    with pytest.raises(FM9NotFound, match='closed'):
        read()
    assert len(ports.sent) == before


def test_slow_parser_cannot_return_success_after_deadline(monkeypatch):
    ports = Ports(); dev = AxeFxIII(ports=(ports, ports))
    ticks = [0.]
    monkeypatch.setattr(incoming.time, 'monotonic', lambda: ticks[0])
    def slow_parser(data):
        ticks[0] = 2.
        return 'late result'
    try:
        with pytest.raises(ValueError, match='deadline'):
            dev._request(protocol.envelope(8, []), slow_parser, timeout=1)
    finally:
        dev.close()
