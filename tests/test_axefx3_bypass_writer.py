"""Independent fake traffic, not physical hardware qualification."""
from copy import deepcopy
from dataclasses import replace
import threading

import mido
import pytest

from devices.axefx3 import protocol as p
from devices.axefx3.bypass_writer import BypassEdit, BypassWriter, FIXTURES
from devices.axefx3.scene_observation import SceneRecall
from fm9.device import ReadOnly
from fm9.protocol import encode14
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_scene_observation import ScenePorts


class BypassPorts(ScenePorts):
    def __init__(self):
        super().__init__()
        self.identity, self.scene = RELEASE3302, 0
        self.bypass_writes, self.fault = [], ''
        self.states = {sc:{eid:bool((sc+eid)%2) for eid in FIXTURES} for sc in range(8)}
        for eid,(_,count,model) in FIXTURES.items():
            self.words[eid]=[0]*count
            if model is not None: self.words[eid][0]=model
        for eid in range(3,35): self.words[eid][8:10]=[0,0]
        self.cells=[(0,n,eid,False,0 if n==0 else 64)
                    for n,eid in enumerate([58,206,*FIXTURES])]
        self.query_fault = ''
        self.target_channel = 0

    def send(self,message):
        frame=message.bytes()
        if frame[5]==10 and frame[8] in (0,1):
            self.bypass_writes.append(frame)
            if self.fault=='raise': raise OSError('Unknown send outcome')
            if self.fault=='ignore': return
            eid=frame[6]|frame[7]<<7
            self.states[self.scene][eid]=bool(frame[8])
            if self.fault=='other_scene':
                other=(self.scene+1)%8
                self.states[other][eid]=not self.states[other][eid]
            if self.fault=='other_effect': self.states[self.scene][46]=not self.states[self.scene][46]
            if self.fault=='bulk': self.words[200][0]-=1
            if self.fault=='modifier': self.words[34][24]-=1
            if self.fault=='identity': self.identity=tuple(p.envelope(8,[33,2])[1:-1])
            return
        return super().send(message)

    def answer(self,frame):
        if frame[5]==19:
            body=[]
            for eid in [58,206,*FIXTURES,200,201]:
                channels=1 if eid in (200,201) else 4
                bypassed=self.states[self.scene].get(eid,False)
                channel=self.target_channel if eid in FIXTURES else 0
                body.extend([*encode14(eid),channels*16+channel*2+int(bypassed)])
            return [p.envelope(19,body)[1:-1]]
        if frame[5]==10 and frame[8]==127:
            eid=frame[6]|frame[7]<<7
            value=int(self.states[self.scene][eid])
            if self.query_fault=='value': value=127
            if self.query_fault=='target': eid=58
            result=p.envelope(10,[*encode14(eid),value])[1:-1]
            if self.query_fault=='trailing': result=p.envelope(10,[*encode14(eid),value,0])[1:-1]
            return [result]
        return super().answer(frame)


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.bypass_writer.time.sleep',lambda _:None)
    ports=BypassPorts();dev=BypassWriter((ports.inp,ports.outp))
    yield dev,ports
    dev.close()


def test_official_bypass_frame_is_literal_not_a_borrowed_editor_scalar():
    assert BypassEdit(329,1,118,True).frame()==[240,0,1,116,16,10,118,0,1,104,247]
    assert BypassEdit(329,1,118,False).frame()==[240,0,1,116,16,10,118,0,0,105,247]
    assert not p.allowed(BypassEdit(329,1,118,False).frame(),'mk2')


@pytest.mark.parametrize('eid',list(FIXTURES))
def test_one_exact_bypass_and_restore_preserve_all_other_scene_maps_and_words(device,eid):
    dev,ports=device
    original=dev.capture().data(); maps=deepcopy(ports.states)
    old=ports.states[0][eid]
    review=dev.review_bypass(BypassEdit(323,1,eid,not old),external_audio_muted=True,target_confirmed=True)
    assert not ports.bypass_writes
    assert review.preview()['other_scenes_preserved'] and not review.preview()['stored']
    assert dev.apply_bypass(review,external_audio_muted=True)==dict(
        verified=True,sent=True,stored=False,all_scene_maps_preserved=True)
    assert len(ports.bypass_writes)==1 and ports.scene==0
    assert all(ports.states[n]==maps[n] for n in range(1,8))
    restore=dev.review_bypass(BypassEdit(323,1,eid,old),external_audio_muted=True,target_confirmed=True)
    dev.apply_bypass(restore,external_audio_muted=True)
    assert ports.states==maps and dev.capture().data()==original
    assert len(ports.bypass_writes)==2
    assert not dev.capabilities().verifies_writes and not dev.capabilities().stores_presets
    with pytest.raises(ReadOnly): dev.apply_bypass(restore,external_audio_muted=True)
    assert len(ports.bypass_writes)==2


def test_matching_state_is_noop_after_full_survey(device):
    dev,ports=device
    review=dev.review_bypass(BypassEdit(323,1,118,False),external_audio_muted=True,target_confirmed=True)
    assert dev.apply_bypass(review,external_audio_muted=True)['sent'] is False
    assert not ports.bypass_writes


@pytest.mark.parametrize('fault',['raise','ignore','other_scene','other_effect','bulk','modifier','identity'])
def test_uncertain_write_is_consumed_once_and_never_automatically_restored(device,fault):
    dev,ports=device
    review=dev.review_bypass(BypassEdit(323,1,118,True),external_audio_muted=True,target_confirmed=True)
    ports.fault=fault
    with pytest.raises((ReadOnly,ValueError,OSError,RuntimeError)):
        dev.apply_bypass(review,external_audio_muted=True)
    assert len(ports.bypass_writes)==1 and dev._uncertain
    with pytest.raises(ReadOnly): dev.apply_bypass(review,external_audio_muted=True)
    assert len(ports.bypass_writes)==1


@pytest.mark.parametrize('fault',['value','target','trailing'])
def test_malformed_bypass_query_never_becomes_a_false_or_true_default(device,fault):
    dev,ports=device; ports.query_fault=fault
    with pytest.raises(ReadOnly):
        dev.review_bypass(BypassEdit(323,1,118,True),external_audio_muted=True,target_confirmed=True)
    assert not ports.bypass_writes and not ports.recalls


@pytest.mark.parametrize('kwargs',[{},dict(external_audio_muted=True),dict(target_confirmed=True),
    dict(external_audio_muted=1,target_confirmed=True)])
def test_mute_and_target_are_strict_before_any_review_io(device,kwargs):
    dev,ports=device; before=len(ports.sent)
    with pytest.raises(ReadOnly): dev.review_bypass(BypassEdit(323,1,118,True),**kwargs)
    assert len(ports.sent)==before and not ports.recalls and not ports.bypass_writes


@pytest.mark.parametrize('field,value',[('preset',True),('preset',1024),('scene',0),('scene',True),
    ('effect_id',94),('effect_id',102),('effect_id',110),('effect_id',58),('effect_id',True),
    ('bypassed',1),('bypassed','false')])
def test_bad_proposals_are_rejected_without_transport(field,value):
    args=dict(preset=323,scene=1,effect_id=118,bypassed=True);args[field]=value
    with pytest.raises(ValueError): BypassEdit(**args)


@pytest.mark.parametrize('fault',['modifier','channel','count','model','target','scene','identity'])
def test_unqualified_context_never_reaches_a_bypass_write(device,fault):
    dev,ports=device
    if fault=='modifier': ports.words[34][8:10]=[118,7]
    if fault=='channel': ports.target_channel=1
    if fault=='count': ports.words[118].pop()
    if fault=='model': ports.words[118][0]=9
    if fault=='target': ports.preset+=1
    if fault=='scene': ports.scene=1
    if fault=='identity': ports.identity=tuple(p.envelope(8,[33,2])[1:-1])
    with pytest.raises(ReadOnly):
        dev.review_bypass(BypassEdit(323,1,118,True),external_audio_muted=True,target_confirmed=True)
    assert not ports.bypass_writes


def test_foreign_stale_and_replayed_reviews_do_not_send(device,monkeypatch):
    dev,ports=device
    review=dev.review_bypass(BypassEdit(323,1,118,True),external_audio_muted=True,target_confirmed=True)
    with pytest.raises(ReadOnly): dev.apply_bypass(replace(review),external_audio_muted=True)
    with pytest.raises(ReadOnly): dev.apply_bypass(review)
    monkeypatch.setattr('devices.axefx3.bypass_writer.time.monotonic',lambda:review.expires+1)
    with pytest.raises(ReadOnly): dev.apply_bypass(review,external_audio_muted=True)
    assert not ports.bypass_writes


def test_changed_other_scene_since_review_is_refused_before_set(device):
    dev,ports=device
    review=dev.review_bypass(BypassEdit(323,1,118,True),external_audio_muted=True,target_confirmed=True)
    ports.states[7][70]=not ports.states[7][70]
    with pytest.raises(ReadOnly): dev.apply_bypass(review,external_audio_muted=True)
    assert not ports.bypass_writes


def test_direct_frames_cross_thread_wrong_targets_and_overlapping_permits_are_refused(device):
    dev,ports=device; edit=BypassEdit(323,1,118,True)
    with pytest.raises(ReadOnly): dev._send(edit.frame())
    with dev.outp._bypass_once(edit):
        errors=[]
        def cross():
            try:dev._send(edit.frame())
            except ReadOnly:errors.append(True)
        thread=threading.Thread(target=cross);thread.start();thread.join()
        assert errors==[True]
        with pytest.raises(ReadOnly):dev._send(BypassEdit(323,1,70,True).frame())
        with pytest.raises(ReadOnly):
            with dev.outp._scene_once(SceneRecall(2)):pytest.fail('Overlapping scene permit')
        dev._send(edit.frame())
        with pytest.raises(ReadOnly):dev._send(edit.frame())
    assert len(ports.bypass_writes)==1
    with dev.outp._scene_once(SceneRecall(2)):
        with pytest.raises(ReadOnly):
            with dev.outp._bypass_once(edit):pytest.fail('Overlapping bypass permit')
    with pytest.raises(ReadOnly):dev.outp.send(mido.Message('program_change',program=1))
