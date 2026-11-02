"""Opaque-state preservation and all-scene survey with fake transport only."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
import threading
import pytest
from fm9.safety import sysex_guard
from devices.axefx3 import existing_state as state,official33_controls as c
from devices.axefx3.official33_ops import Operation
from tests.test_axefx3_official33_build import reg,state as fixture


@pytest.fixture
def rig(monkeypatch):
    class Device:pass
    dev=Device();dev.reg=reg();dev._lock=threading.RLock();dev.guard=sysex_guard('Fake existing survey',{1})
    now=fixture();now['preset']=[323,'Preserved reference'];now['scene']=2
    now['bulk']['83']=[123]*132;now['status'].append(dict(effect_id=83,channel=0,bypassed=True,channels_supported=4))
    maps=[]
    for n in range(1,9):
        blocks=deepcopy(now['status'])
        for b in blocks:
            b['channel']=0 if b['effect_id'] in (200,201,37,42) else (n-1)%2
            if b['effect_id']==58:b['bypassed']=False
        maps.append(blocks)
    now['status']=deepcopy(maps[1]);sent=[]
    def send(message):
        frame=message.bytes();n=next(n for n in range(1,9) if c.scene_frame(n)==frame)
        now['scene']=n;now['status']=deepcopy(maps[n-1]);sent.append(n)
    dev.outp=SimpleNamespace(send=send)
    monkeypatch.setattr(state,'snapshot',lambda _:deepcopy(now))
    return dev,now,sent


def test_all_eight_maps_and_original_scene_return_without_parameter_changes(rig):
    dev,now,sent=rig;original=deepcopy(now)
    result=state.survey(dev,323,external_audio_muted=True,target_confirmed=True,pause=lambda _:None)
    assert now==original and result['state']==original
    assert [m['scene'] for m in result['maps']]==list(range(1,9))
    assert sent==[*range(1,9),2] and result['parameter_writes']==0 and not result['stored']
    assert result['maps'][0]['status'][-1]['effect_id']==83


def test_survey_never_guesses_external_mute_or_selected_target(rig):
    dev,now,sent=rig
    with pytest.raises(ValueError):state.survey(dev,323,external_audio_muted=False,target_confirmed=True)
    with pytest.raises(ValueError):state.survey(dev,324,external_audio_muted=True,target_confirmed=True)
    assert not sent


def test_opaque_change_on_scene_recall_stops_without_rewriting_or_rollback(rig):
    dev,now,sent=rig;send=dev.outp.send
    def corrupt(message):send(message);now['bulk']['83'][0]+=1
    dev.outp.send=corrupt
    with pytest.raises(ValueError,match='not independently preserved'):
        state.survey(dev,323,external_audio_muted=True,target_confirmed=True,pause=lambda _:None)
    assert sent==[1] and dev._official33_uncertain and now['scene']==1


def test_survey_cannot_be_used_to_send_a_parameter_operation(rig):
    dev,now,sent=rig
    with pytest.raises(ValueError):state.transition(dev,Operation('param',58,1,5),now)
    assert not sent


def test_port_error_during_recall_is_uncertain_and_never_retried(rig):
    dev,now,sent=rig
    dev.outp.send=Mock(side_effect=OSError('Port failed after send attempt'))
    with pytest.raises(OSError):state.survey(dev,323,external_audio_muted=True,target_confirmed=True,pause=lambda _:None)
    assert dev._official33_uncertain and dev.outp.send.call_count==1


def test_transition_preflight_failure_after_success_latches_without_restore(rig,monkeypatch):
    dev,now,sent=rig
    current=state.transition(dev,Operation('scene',value=1),deepcopy(now),pause=lambda _:None)
    with monkeypatch.context() as patch:
        def fail(_):raise OSError('preflight unavailable after successful recall')
        patch.setattr(state,'snapshot',fail)
        with pytest.raises(OSError):state.transition(dev,Operation('scene',value=2),current)
    assert dev._official33_uncertain and sent==[1] and now['scene']==1
    with pytest.raises(ValueError):state.survey(dev,323,external_audio_muted=True,target_confirmed=True)
    assert sent==[1]


def test_final_survey_read_failure_is_sticky(rig,monkeypatch):
    dev,now,sent=rig;transition=state.transition;snapshot=state.snapshot;returned=[]
    def move(*args,**kwargs):
        result=transition(*args,**kwargs)
        if len(sent)==9:returned.append(True)
        return result
    def read(dev):
        if returned:raise OSError('final survey observation unavailable')
        return snapshot(dev)
    with monkeypatch.context() as patch:
        patch.setattr(state,'transition',move);patch.setattr(state,'snapshot',read)
        with pytest.raises(OSError):state.survey(dev,323,external_audio_muted=True,target_confirmed=True,pause=lambda _:None)
    assert dev._official33_uncertain and sent==[*range(1,9),2]
    with pytest.raises(ValueError):state.survey(dev,323,external_audio_muted=True,target_confirmed=True)
    assert len(sent)==9
