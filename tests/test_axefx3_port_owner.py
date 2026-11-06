"""Backport the reviewed OS lease to both physical III adapters, fake MIDI."""
from pathlib import Path
import subprocess
import sys

import pytest

from devices.axefx3 import port_owner, protocol
from devices.axefx3.adapter import AxeFxIII
from devices.axefx3.readonly_adapter import AxeFxIII as ReadOnlyIII
from fm9 import midi_transport
from fm9.device import FM9NotFound
from tests.test_axefx3_adapter import Ports


class Pair:
    def __init__(self):
        self.bus = Ports()
        self.closes = []
        self.inp = self.Port(self, 'in')
        self.outp = self.Port(self, 'out')

    class Port:
        def __init__(self, pair, name):
            self.pair, self.name = pair, name

        def iter_pending(self):
            return self.pair.bus.iter_pending()

        def send(self, message):
            self.pair.bus.send(message)

        def close(self):
            self.pair.closes.append(self.name)


@pytest.fixture
def owner_file(tmp_path, monkeypatch):
    path = tmp_path/'exclusive.lock'
    monkeypatch.setattr(port_owner, '_lock_path', lambda: path)
    return path


@pytest.mark.parametrize('first,second', [(AxeFxIII, ReadOnlyIII), (ReadOnlyIII, AxeFxIII)])
def test_all_physical_adapter_types_share_one_owner(owner_file, monkeypatch, first, second):
    opened = []
    def opening(*args):
        pair = Pair(); opened.append(pair)
        return pair.inp, pair.outp
    monkeypatch.setattr(midi_transport, 'open_ports', opening)
    app = first()
    try:
        with pytest.raises(FM9NotFound, match='owned'):
            second()
        assert len(opened) == 1 and opened[0].closes == []
    finally:
        app.close()
    app.close()
    assert opened[0].closes == ['in', 'out']
    reader = second()
    try:
        assert len(opened) == 2
    finally:
        reader.close()


@pytest.mark.parametrize('adapter', [AxeFxIII, ReadOnlyIII])
def test_failed_port_open_releases_lease(owner_file, monkeypatch, adapter):
    def fail(*args):
        raise midi_transport.TransportError('fake open failed')
    monkeypatch.setattr(midi_transport, 'open_ports', fail)
    with pytest.raises((midi_transport.TransportError, FM9NotFound)):
        adapter()
    lease = port_owner.acquire(); lease.close()


@pytest.mark.parametrize('adapter', [AxeFxIII, ReadOnlyIII])
def test_failed_identification_closes_both_and_releases(owner_file, monkeypatch, adapter):
    pair = Pair()
    monkeypatch.setattr(midi_transport, 'open_ports', lambda *a: (pair.inp, pair.outp))
    monkeypatch.setattr(adapter, 'firmware_label', lambda self: '')
    with pytest.raises(FM9NotFound):
        adapter()
    assert pair.closes == ['in', 'out']
    lease = port_owner.acquire(); lease.close()


@pytest.mark.parametrize('adapter', [AxeFxIII, ReadOnlyIII])
@pytest.mark.parametrize('failures', [('in',), ('out',), ('in', 'out')])
def test_even_two_dead_handles_release_and_cannot_be_reused(owner_file, monkeypatch, adapter, failures):
    pair = Pair()
    monkeypatch.setattr(midi_transport, 'open_ports', lambda *a: (pair.inp, pair.outp))
    app = adapter()
    for name in failures:
        def fail(name=name):
            pair.closes.append(name)
            raise OSError('fake dead '+name)
        (pair.inp if name == 'in' else pair.outp).close = fail
    with pytest.raises(OSError):
        app.close()
    assert pair.closes == ['in', 'out'] and app._closed
    app.close()
    before = len(pair.bus.sent)
    with pytest.raises(FM9NotFound, match='closed'):
        app.current_preset()
    with pytest.raises(FM9NotFound, match='closed'):
        app._send(protocol.envelope(8, []))
    assert len(pair.bus.sent) == before and pair.closes == ['in', 'out']
    lease = port_owner.acquire(); lease.close()


@pytest.mark.parametrize('adapter', [AxeFxIII, ReadOnlyIII])
def test_injected_ports_never_take_a_physical_lease(monkeypatch, adapter):
    def forbidden():
        pytest.fail('Injected test ports must not take the OS lease')
    monkeypatch.setattr(port_owner, 'acquire', forbidden)
    pair = Pair(); app = adapter(ports=(pair.inp, pair.outp))
    app.close()
    assert pair.closes == ['in', 'out']


def test_owner_path_independent_of_temporary_roots(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: tmp_path))
    first = port_owner._lock_path()
    for key in ('TEMP', 'TMP', 'TMPDIR'):
        monkeypatch.setenv(key, str(tmp_path/key))
    assert port_owner._lock_path() == first
    assert first.parent == tmp_path/'.tonecommand'/'locks'


def test_other_process_refused_then_allowed_after_handoff(owner_file):
    code = '''
import sys
from pathlib import Path
from devices.axefx3 import port_owner
from fm9.device import FM9NotFound
port_owner._lock_path=lambda:Path(sys.argv[1])
try:lease=port_owner.acquire()
except FM9NotFound:raise SystemExit(23)
else:lease.close()
'''
    def child():
        return subprocess.run([sys.executable, '-c', code, str(owner_file)],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30)
    lease = port_owner.acquire()
    try:
        assert child().returncode == 23
    finally:
        lease.close()
    result = child()
    assert result.returncode == 0, result.stderr
