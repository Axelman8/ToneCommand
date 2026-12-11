"""Passive source display queries do not grant any modifier SET authority."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from devices.axefx3 import protocol
from devices.axefx3.adapter import AxeFxIII
from fm9 import protocol as shared


@pytest.mark.parametrize('eid', [3,4,18,34])
def test_virtual_modifier_source_is_a_literal_passive_query(eid):
    frame=protocol.display_query(eid,0)
    assert frame==protocol.envelope(1,[16,0,*shared.encode14(eid),0,0])
    assert protocol.valid_reply(frame[1:-1])


@pytest.mark.parametrize('eid', [0,1,2,35,36,37,42,58,62,94,102,110,118,16383])
def test_real_model_or_unknown_zero_queries_stay_refused(eid):
    with pytest.raises(ValueError):protocol.display_query(eid,0)


@pytest.mark.parametrize(('eid','pid'), [(True,0),(3,False),(3,-1),(3,16384),(-1,0),(16384,0)])
def test_query_fields_are_typed_and_bounded(eid,pid):
    with pytest.raises(ValueError):protocol.display_query(eid,pid)


@pytest.mark.parametrize('eid',[3,34])
def test_full_adapter_sends_only_read_shape_without_a_set_permit(eid):
    dev=object.__new__(AxeFxIII)
    dev.reg=SimpleNamespace(firmware='33.02.20261113')
    dev._closed=False;dev._approved_frame=None;dev.outp=Mock()
    frame=protocol.display_query(eid,0)
    dev._send(frame)
    assert dev.outp.send.call_count==1
    assert dev.outp.send.call_args.args[0].bytes()==frame
    dev.outp.reset_mock()
    with pytest.raises(PermissionError):dev._send(protocol.param_frame(eid,0,12,opcode=9))
    dev.outp.send.assert_not_called()


def test_unknown_firmware_does_not_inherit_virtual_zero_queries():
    dev=object.__new__(AxeFxIII)
    dev.reg=SimpleNamespace(firmware='99.00')
    dev._closed=False;dev._approved_frame=None;dev.outp=Mock()
    with pytest.raises(PermissionError):dev._send(protocol.display_query(3,0))
    dev.outp.send.assert_not_called()
