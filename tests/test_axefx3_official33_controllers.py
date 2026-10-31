"""Closed controller reviews: no live accounts, ports or hardware qualification."""
from copy import deepcopy
from unittest.mock import Mock
import threading
import pytest
from devices.axefx3 import official33_controllers as controls,official33_build as build
from devices.axefx3 import official33_ops as ops,official33_controls as codec
from tests.test_axefx3_official33_build import state,reg


@pytest.fixture
def context(monkeypatch):
    class Device:pass
    dev=Device();dev.reg=reg();dev._lock=threading.RLock();dev.outp=Mock()
    now=state()
    for ch in range(4):now['bulk']['102'][ch*15+6]=52427
    for index,eid in enumerate((94,102,110)):
        now['modifiers'][index]=ops.default_modifier(eid);now['modifiers'][index][0]=12
    monkeypatch.setattr(codec,'RELEASED',True)
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    clock=[0.];reviews=controls.Reviews(clock=lambda:clock[0],pause=lambda _:None)
    def send(message):
        frame=message.bytes()
        for op in reviews_ops[0]:
            if op.kind not in ('source','auto'):continue
            if op.frame(now)==frame:
                now['modifiers'][ops.owner(now,op.eid)][0 if op.kind=='source' else 10]=op.value
                return
        raise AssertionError('Unexpected frame')
    reviews_ops=[()];dev.outp.send.side_effect=send
    return dev,now,reviews,clock,reviews_ops


@pytest.mark.parametrize('eid',[94,102,110])
def test_source_only_preserves_all_other_state_and_consumes_review(context,eid):
    dev,now,reviews,clock,operations=context;initial=deepcopy(now)
    ticket=reviews.prepare(dev,dict(effect_id=eid,source=13,auto_engage='Off'))
    operations[0]=reviews.pending['ops'];dev.outp.send.assert_not_called()
    result=reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)
    assert result['ok'] and not result['stored'] and dev.outp.send.call_count==1
    initial['modifiers'][ops.owner(initial,eid)][0]=13;assert now==initial
    with pytest.raises(ValueError):reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)


@pytest.mark.parametrize('damage',['expired','changed','not_muted','unconfirmed','wrong_device'])
def test_stale_or_unconfirmed_controller_review_never_writes(context,damage):
    dev,now,reviews,clock,operations=context
    ticket=reviews.prepare(dev,dict(effect_id=94,source=13))
    if damage=='expired':clock[0]=121
    elif damage=='changed':now['scenes'][7][1]='Changed'
    other=type(dev)() if damage=='wrong_device' else dev
    with pytest.raises(ValueError):reviews.send(other,ticket['token'],external_audio_muted=damage!='not_muted',target_confirmed=damage!='unconfirmed')
    dev.outp.send.assert_not_called()


def test_custom_curve_and_volume_auto_are_not_replaced(context):
    dev,now,reviews,clock,operations=context
    now['modifiers'][0][3]=4
    with pytest.raises(ValueError,match='curve'):reviews.prepare(dev,dict(effect_id=94,source=13))
    with pytest.raises(ValueError,match='Only wah'):reviews.prepare(dev,dict(effect_id=102,source=13,auto_engage='Fast Pos'))
    dev.outp.send.assert_not_called()


def test_failed_verification_latches_connection_and_does_not_retry(context):
    dev,now,reviews,clock,operations=context
    ticket=reviews.prepare(dev,dict(effect_id=110,source=13));dev.outp.send.side_effect=None
    result=reviews.send(dev,ticket['token'],external_audio_muted=True,target_confirmed=True)
    assert not result['ok'] and dev in reviews.uncertain and dev.outp.send.call_count==1
    with pytest.raises(ValueError,match='Reconnect'):reviews.prepare(dev,dict(effect_id=110,source=13))
    assert build.uncertain(dev)
    with pytest.raises(ValueError,match='Reconnect'):
        build.Reviews().prepare(dev,{},now)


def test_non_ascii_token_is_refused_without_server_type_error(context):
    dev,now,reviews,clock,operations=context
    reviews.prepare(dev,dict(effect_id=110,source=13))
    assert not reviews.owns('\u00e9'*40)
    with pytest.raises(ValueError):reviews.send(dev,'\u00e9'*40,external_audio_muted=True,target_confirmed=True)
    dev.outp.send.assert_not_called()
