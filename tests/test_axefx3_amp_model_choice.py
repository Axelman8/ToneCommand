"""Independent synthetic model-reset traffic, not hardware acceptance."""
import ast
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import struct
import threading

import mido
import pytest

from devices.axefx3 import protocol as p
from devices.axefx3.amp_model_choice import AmpModelChoice, AmpModelWriter, ModelReadbackError
from devices.axefx3.adapter import ReadOnlyOutput
from fm9.device import ReadOnly
from fm9.safety import BrickGuardRefusal
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_live_observation import ObservationPorts


class ModelPorts(ObservationPorts):
    def __init__(self):
        super().__init__()
        self.identity = RELEASE3302
        self.words[58] = [0] * 568
        self.words[58][21] = round(.68 * 65534)
        self.words[58][28] = 1
        self.writes, self.behavior, self.bypassed, self.channel = [], 'apply', True, 0

    def send(self, message):
        frame = message.bytes()
        if frame[5:8] == [1, 9, 0]:
            self.writes.append(frame)
            if self.behavior == 'raise':raise OSError('Transport outcome unknown')
            if self.behavior == 'ignore':return
            assert frame[8:12] == [58, 0, 0, 0]
            bits = sum(b << (7*i) for i,b in enumerate(frame[12:17]))
            ordinal = int(struct.unpack('<f',bits.to_bytes(4,'little'))[0])
            assert ordinal in (0,14)
            self.words[58][0] = ordinal
            # Changing model intentionally resets unrelated voicing in A.
            self.words[58][1:5] = [1234,5678,8765,4321]
            if self.behavior == 'channel_b':self.words[58][142] += 1
            if self.behavior == 'opaque':self.words[206][0] -= 1
            if self.behavior == 'system':self.words[200][0] -= 1
            if self.behavior == 'modifier':self.words[34][24] -= 1
            if self.behavior == 'level':self.words[58][21] -= 1
            if self.behavior == 'bypass_word':self.words[58][28] = 0
            if self.behavior == 'engage':self.bypassed = False
            if self.behavior == 'identity':self.identity = tuple(p.envelope(8,[33,2])[1:-1])
            if self.behavior == 'wrong_model':self.words[58][0] = 0
            return
        if frame[5:12] == [1,16,0,58,0,21,0]:
            self.sent.append(frame)
            level=self.words[58][21]/65534*100-80
            text = 'BAD' if self.behavior == 'bad_display' else f'{level:.2f} dB'
            if self.behavior == 'wrong_unit':text=f'{level:.2f} Hz'
            bits=''.join(f'{b:08b}' for b in (text+'\0').encode().ljust(28,b'\0'))
            bits=bits.ljust((len(bits)+6)//7*7,'0')
            data=[int(bits[i:i+7],2) for i in range(0,len(bits),7)]
            tail=[0]*5
            if self.behavior=='bad_padding':tail[0]=1
            if self.behavior=='short_level':data.pop()
            self.queue.append(mido.Message('sysex',data=p.envelope(1,
                [16,0,58,0,21,0,*([0]*7),len(data),0,*data,*tail])[1:-1]))
            return
        super().send(message)

    def answer(self,frame):
        if frame[5] == 19:
            return [p.envelope(19,[58,0,64+2*self.channel+int(self.bypassed),
                78,1,64,72,1,16,73,1,16])[1:-1]]
        return super().answer(frame)


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.amp_model_choice.time.sleep',lambda _:None)
    ports=ModelPorts()
    dev=AmpModelWriter((ports.inp,ports.outp))
    yield dev,ports
    dev.close()


def choice(name='Brit 800 2204 High'):
    return AmpModelChoice(323,name)


@pytest.mark.parametrize('preset',[True,-1,1024,323.,'323'])
def test_invalid_preset(preset):
    with pytest.raises(ValueError):AmpModelChoice(preset,'59 Bassguy Bright')


@pytest.mark.parametrize('name',['Brit 800','brit 800 2204 high','Brit 800 2204 High ',
    'NAM','Double Verb Vibrato',14,None,True])
def test_exact_two_model_scope_not_all_catalog_authority(name):
    with pytest.raises(ValueError):AmpModelChoice(323,name)


def test_fresh_review_changes_only_declared_a_reset_region(device):
    dev,ports=device
    original=dev.capture().data()
    review=dev.review_model(choice())
    assert not ports.writes
    assert review.preview()['resets_amp_channel_voicing'] is True
    assert review.preview()['before']=='59 Bassguy Bright'
    assert dev.apply_model(review,external_audio_muted=True,acknowledge_channel_reset=True)==dict(
        verified=True,sent=True,stored=False)
    assert len(ports.writes)==1 and ports.words[58][0]==14
    # Exact target/float encoding, verified independently of frame().
    assert ports.writes[0][6:12]==[9,0,58,0,0,0]
    assert ports.writes[0][12:17]==[0,0,0,11,4]
    after=dev.capture().data()
    assert after['bulk']['58'][1:5]!=original['bulk']['58'][1:5]
    after['bulk']['58'][:142]=original['bulk']['58'][:142]
    assert after==original
    assert not dev.capabilities().verifies_writes and not dev.capabilities().stores_presets
    with pytest.raises(ReadOnly):dev.apply_model(review,external_audio_muted=True,acknowledge_channel_reset=True)
    assert len(ports.writes)==1


def test_selecting_matching_model_is_a_read_only_noop_with_no_reset(device):
    dev,ports=device
    original=deepcopy(ports.words)
    review=dev.review_model(choice('59 Bassguy Bright'))
    assert dev.apply_model(review,external_audio_muted=True,acknowledge_channel_reset=True)==dict(
        verified=True,sent=False,stored=False)
    assert not ports.writes and ports.words==original


@pytest.mark.parametrize('bad',['wrong_unit','bad_padding','short_level'])
def test_native_level_units_and_fixed_record_shape_fail_closed(device,bad):
    dev,ports=device
    ports.behavior=bad
    with pytest.raises(ReadOnly):dev.review_model(choice())
    assert not ports.writes


def test_discrete_zero_model_selection_is_not_a_zero_get(device):
    dev,ports=device
    ports.words[58][0]=14
    review=dev.review_model(choice('59 Bassguy Bright'))
    assert dev.apply_model(review,external_audio_muted=True,acknowledge_channel_reset=True)['sent']
    assert ports.words[58][0]==0 and len(ports.writes)==1
    assert ports.writes[0][6:17]==[9,0,58,0,0,0,0,0,0,0,0]


@pytest.mark.parametrize('muted,reset',[(False,False),(True,False),(False,True),(1,True),(True,1)])
def test_both_explicit_consents_required(device,muted,reset):
    dev,ports=device
    review=dev.review_model(choice())
    with pytest.raises(ReadOnly):dev.apply_model(review,external_audio_muted=muted,acknowledge_channel_reset=reset)
    assert not ports.writes


@pytest.mark.parametrize('fault',['active','channel','short','unknown_model','amp_modifier_none',
    'amp_modifier_other_param','level_loud','level_unreadable','wrong_identity','changed_system','changed_preset'])
def test_preflight_refuses_changes_before_any_write(device,fault):
    dev,ports=device
    review=dev.review_model(choice())
    if fault=='active':ports.bypassed=False
    elif fault=='channel':ports.channel=1
    elif fault=='short':ports.words[58].pop()
    elif fault=='unknown_model':ports.words[58][0]=4
    elif fault=='amp_modifier_none':ports.words[3][8:10]=[58,1]
    elif fault=='amp_modifier_other_param':ports.words[3][8:10]=[58,99]
    elif fault=='level_loud':ports.words[58][21]=round(.8*65534)
    elif fault=='level_unreadable':ports.behavior='bad_display'
    elif fault=='wrong_identity':ports.identity=tuple(p.envelope(8,[33,2])[1:-1])
    elif fault=='changed_system':ports.words[201][0]-=1
    else:ports.preset=324
    with pytest.raises((ReadOnly,ValueError)):dev.apply_model(review,external_audio_muted=True,acknowledge_channel_reset=True)
    assert not ports.writes


@pytest.mark.parametrize('fault',['raise','ignore','channel_b','opaque','system','modifier',
    'level','bypass_word','engage','identity','wrong_model'])
def test_unknown_outcome_latches_and_never_retries_or_restores(device,fault):
    dev,ports=device
    review=dev.review_model(choice())
    ports.behavior=fault
    with pytest.raises(ModelReadbackError):dev.apply_model(review,external_audio_muted=True,acknowledge_channel_reset=True)
    assert len(ports.writes)==1 and dev._uncertain
    with pytest.raises(ReadOnly):dev.review_model(choice('59 Bassguy Bright'))
    assert len(ports.writes)==1


def test_expired_forged_and_replaced_reviews_are_refused(device,monkeypatch):
    dev,ports=device
    old=dev.review_model(choice())
    fresh=dev.review_model(choice())
    for bad in (old,replace(fresh),None):
        with pytest.raises(ReadOnly):dev.apply_model(bad,external_audio_muted=True,acknowledge_channel_reset=True)
    monkeypatch.setattr('devices.axefx3.amp_model_choice.time.monotonic',lambda:fresh.expires+1)
    with pytest.raises(ReadOnly):dev.apply_model(fresh,external_audio_muted=True,acknowledge_channel_reset=True)
    assert not ports.writes


@pytest.mark.parametrize('chassis',['mk1','turbo','unknown'])
def test_non_mk2_refused_before_open(chassis,monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No ports should open'))
    with pytest.raises(ReadOnly):AmpModelWriter(chassis=chassis)


def test_no_staging_level_bypass_store_or_unreviewed_model_output(device):
    dev,ports=device
    frames=[choice().frame(),p.envelope(1,[9,0,58,0,21,0]+[0]*9),
        p.envelope(1,[9,0,58,0,28,0]+[0]*9),p.envelope(1,[0x52,0]+[0]*13)]
    for frame in frames:
        with pytest.raises((ReadOnly,BrickGuardRefusal)):dev.outp.send(mido.Message('sysex',data=frame[1:-1]))
        with pytest.raises((ReadOnly,BrickGuardRefusal)):ReadOnlyOutput(ports.outp,'mk2').send(mido.Message('sysex',data=frame[1:-1]))
    with pytest.raises(ReadOnly):dev.outp.send(mido.Message('program_change',program=0))
    assert not ports.writes


def test_single_use_frame_permit_is_thread_and_exact_frame_bound(device):
    dev,ports=device
    failures=[]
    with dev.outp._once(choice()):
        def other():
            try:dev.outp.send(mido.Message('sysex',data=choice().frame()[1:-1]))
            except ReadOnly:failures.append(True)
        thread=threading.Thread(target=other);thread.start();thread.join()
        with pytest.raises(ReadOnly):dev.outp.send(mido.Message('sysex',data=choice('59 Bassguy Bright').frame()[1:-1]))
        dev.outp.send(mido.Message('sysex',data=choice().frame()[1:-1]))
        with pytest.raises(ReadOnly):dev.outp.send(mido.Message('sysex',data=choice().frame()[1:-1]))
    assert failures==[True] and len(ports.writes)==1


def test_uncertainty_handler_is_audited():
    root=Path(__file__).resolve().parents[1]
    records=json.loads((root/'tests/data/broad_except_audit.json').read_text(encoding='utf-8'))['component_blocks']
    matches=[r for r in records if r['file']=='devices/axefx3/amp_model_choice.py']
    tree=ast.parse((root/'devices/axefx3/amp_model_choice.py').read_text(encoding='utf-8'))
    broad=[n for n in ast.walk(tree) if isinstance(n,ast.ExceptHandler)
        and isinstance(n.type,ast.Name) and n.type.id=='Exception']
    assert len(broad)==len(matches)==1 and matches[0]['function']=='AmpModelWriter.apply_model'
