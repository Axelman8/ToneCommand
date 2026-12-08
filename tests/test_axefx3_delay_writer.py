"""Independent fake traffic, not physical hardware qualification."""
from copy import deepcopy
from dataclasses import replace
import ast
import json
from pathlib import Path
import struct
import threading

import mido
import pytest

from devices.axefx3 import protocol as p
from devices.axefx3.delay_writer import DelayEdit,DelayWriter,DelayReadbackError,display_query
from devices.axefx3.adapter import ReadOnlyOutput
from fm9.device import ReadOnly
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_live_observation import ObservationPorts


class DelayPorts(ObservationPorts):
    def __init__(self):
        super().__init__()
        self.identity=RELEASE3302
        self.cells.append((5,0,70,False,0))
        channel=[0]*89
        channel[2]=1307;channel[4]=32767;channel[5]=channel[6]=36044
        channel[17]=9830;channel[18]=52427;channel[26]=2044
        channel[75]=22903
        self.words[70]=channel*4
        self.writes,self.unsafe_gets=[],[]
        self.behavior,self.channel,self.bypassed='apply',0,True

    def send(self,message):
        f=message.bytes()
        if f[5]==1 and f[6:8] in ([9,0],[82,0]):
            self.writes.append(f)
            if self.behavior=='raise':raise OSError('Unknown send outcome')
            if self.behavior=='ignore':return
            assert f[8:10]==[70,0] and f[10] in (2,4,17) and f[11]==0
            bits=sum(b<<(7*i) for i,b in enumerate(f[12:17]))
            value=struct.unpack('<f',bits.to_bytes(4,'little'))[0]
            pid=f[10]
            if f[6]==82:
                assert pid in (4,17)
                self.words[70][pid]=round(value*65534)
            elif pid==2:self.words[70][pid]=round((value*1000-1)/15999*65534)
            elif pid==4:self.words[70][pid]=round((value*100+100)/200*65534)
            else:self.words[70][pid]=round(value*65534)
            if self.behavior=='other_channel':self.words[70][91]+=1
            if self.behavior=='other_param':self.words[70][18]+=1
            if self.behavior=='system':self.words[200][0]-=1
            if self.behavior=='modifier':self.words[34][24]-=1
            if self.behavior=='tempo':self.words[70][9]=1
            if self.behavior=='channel':self.channel=1
            if self.behavior=='bypass':self.bypassed=False
            return
        if f[5:10]==[1,16,0,70,0]:
            self.sent.append(f);pid=f[10]
            if pid==0:self.unsafe_gets.append(f)
            word=self.words[70][pid]
            if pid==9:text='NONE' if word==0 else '1/4'
            elif pid==2:text=f'{1+word/65534*15999:.0f} ms'
            elif pid==4:text=f'{word/65534*200-100:.1f} %'
            else:text=f'{word/65534*100:.1f} %'
            if self.behavior=='wrong_units':text+=' Hz'
            if self.behavior=='display_wrong' and pid!=9:text='9999.0 %'
            raw=(text+'\0Retained').encode().ljust(28,b'\0')
            if self.behavior=='no_nul':raw=b'7'*28
            bits=''.join(f'{b:08b}' for b in raw)
            data=[int(bits[i:i+7],2) for i in range(0,224,7)]
            if self.behavior=='short':data.pop()
            self.queue.append(mido.Message('sysex',data=p.envelope(1,
                [16,0,70,0,pid,0,*([0]*7),len(data),0,*data,*([0]*5)])[1:-1]))
            return
        return super().send(message)

    def answer(self,f):
        if f[5]==19:return [p.envelope(19,[70,0,64+2*self.channel+int(self.bypassed),
            58,0,64,78,1,64,72,1,16,73,1,16])[1:-1]]
        return super().answer(f)


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.delay_writer.time.sleep',lambda _:None)
    ports=DelayPorts();dev=DelayWriter((ports.inp,ports.outp))
    yield dev,ports
    dev.close()


@pytest.mark.parametrize('control,value,pid',[('time',450,2),('feedback',20,4),('mix',25,17)])
def test_review_write_display_and_whole_observed_preservation(device,control,value,pid):
    dev,ports=device;before=dev.capture().data()
    edit=DelayEdit(323,control,value);review=dev.review_delay(edit)
    assert review.preview()['leaves_bypassed'] and review.preview()['shared_channel']
    assert not ports.writes
    assert dev.apply_delay(review,external_audio_muted=True)==dict(verified=True,sent=True,stored=False)
    after=dev.capture().data();after['bulk']['70'][pid]=before['bulk']['70'][pid]
    assert after==before and len(ports.writes)==1 and not ports.unsafe_gets
    assert not dev.capabilities().verifies_writes
    with pytest.raises(ReadOnly):dev.apply_delay(review,external_audio_muted=True)


@pytest.mark.parametrize('control,value',[('time',320),('feedback',0),('mix',15)])
def test_matching_current_value_is_noop(device,control,value):
    dev,ports=device
    review=dev.review_delay(DelayEdit(323,control,value))
    assert not dev.apply_delay(review,external_audio_muted=True)['sent'] and not ports.writes


@pytest.mark.parametrize('control,pid,zero_float,expected',[('feedback',4,.5,32767),('mix',17,0.,0)])
def test_true_zero_uses_control_specific_normalized_setter(device,control,pid,zero_float,expected):
    dev,ports=device;ports.words[70][pid]=40000
    edit=DelayEdit(323,control,0.)
    review=dev.review_delay(edit)
    assert dev.apply_delay(review,external_audio_muted=True)['sent']
    assert ports.words[70][pid]==expected
    f=ports.writes[0]
    raw=sum(b<<(7*i) for i,b in enumerate(f[12:17]))
    assert f[6]==82 and struct.unpack('<f',raw.to_bytes(4,'little'))[0]==zero_float
    assert DelayEdit(323,control,-0.).frame()==edit.frame()
    with pytest.raises(ReadOnly):dev._send(p.envelope(1,[9,0,70,0,pid,0,*([0]*9)]))


def test_model_display_query_is_refused_even_as_a_get(device):
    dev,ports=device;before=len(ports.sent)
    with pytest.raises(ReadOnly):dev._text(0)
    with pytest.raises(ReadOnly):dev._send(display_query(0))
    with pytest.raises(ReadOnly):dev.outp.send(mido.Message('sysex',data=display_query(0)[1:-1]))
    assert len(ports.sent)==before and not ports.unsafe_gets


@pytest.mark.parametrize('chassis',['mk1','turbo','unknown'])
def test_unqualified_chassis_is_refused_before_open(monkeypatch,chassis):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    with pytest.raises(ReadOnly):DelayWriter(chassis=chassis)


def test_undefined_target_word_is_not_a_valid_maximum(device):
    dev,ports=device;ports.words[70][2]=65535
    with pytest.raises(ReadOnly):dev.review_delay(DelayEdit(323,'time',450))
    assert not ports.writes


@pytest.mark.parametrize('fault',['model','mode','layout','channel','modifier','tempo_modifier','identity',
    'target','tempo','active','wrong_units','display_wrong','short','no_nul'])
def test_unqualified_preflight_never_sends(device,fault):
    dev,ports=device
    if fault=='model':ports.words[70][0]=1
    elif fault=='mode':ports.words[70][1]=1
    elif fault=='layout':ports.words[70].pop()
    elif fault=='channel':ports.channel=1
    elif fault=='modifier':ports.words[3][8:10]=[70,2]
    elif fault=='tempo_modifier':ports.words[3][8:10]=[70,9]
    elif fault=='identity':ports.identity=tuple(p.envelope(8,[33,2])[1:-1])
    elif fault=='target':ports.preset=324
    elif fault=='tempo':ports.words[70][9]=1
    elif fault=='active':ports.bypassed=False
    else:ports.behavior=fault
    with pytest.raises((ReadOnly,ValueError)):
        dev.review_delay(DelayEdit(323,'time',450))
    assert not ports.writes and not ports.unsafe_gets


@pytest.mark.parametrize('fault',['raise','ignore','other_channel','other_param','system','modifier','tempo','channel','bypass'])
def test_uncertain_write_latches_and_never_retries_or_restores(device,fault):
    dev,ports=device;review=dev.review_delay(DelayEdit(323,'time',450));ports.behavior=fault
    with pytest.raises(DelayReadbackError):dev.apply_delay(review,external_audio_muted=True)
    assert dev._uncertain and len(ports.writes)==1
    with pytest.raises(ReadOnly):dev.review_delay(DelayEdit(323,'mix',20))
    assert len(ports.writes)==1


@pytest.mark.parametrize('control,value',[('time',0),('time',2001),('time',1.1),('feedback',-1),
    ('feedback',35.1),('mix',50.1),('level',0),('mix',True),('time',float('nan')),('mix',float('inf')),
    ('mix','25'),('mix',.01)])
def test_values_are_strict_and_not_clamped(control,value):
    with pytest.raises(ValueError):DelayEdit(323,control,value)


@pytest.mark.parametrize('preset',[True,-1,1024,323.,'323'])
def test_bad_target(preset):
    with pytest.raises(ValueError):DelayEdit(preset,'mix',20)


def test_foreign_expired_review_and_explicit_mute(device,monkeypatch):
    dev,ports=device;review=dev.review_delay(DelayEdit(323,'time',450))
    with pytest.raises(ReadOnly):dev.apply_delay(replace(review),external_audio_muted=True)
    for mute in (False,1,None):
        with pytest.raises(ReadOnly):dev.apply_delay(review,external_audio_muted=mute)
    monkeypatch.setattr('devices.axefx3.delay_writer.time.monotonic',lambda:review.expires+1)
    with pytest.raises(ReadOnly):dev.apply_delay(review,external_audio_muted=True)
    assert not ports.writes


def test_cross_thread_direct_and_replayed_frames_are_refused(device):
    dev,ports=device;edit=DelayEdit(323,'mix',20)
    with pytest.raises(ReadOnly):dev._send(edit.frame())
    denied=[]
    with dev.outp._once(edit):
        def cross():
            try:dev._send(edit.frame())
            except ReadOnly:denied.append(True)
        thread=threading.Thread(target=cross);thread.start();thread.join()
        assert denied==[True]
        dev._send(edit.frame())
        with pytest.raises(ReadOnly):dev._send(edit.frame())
    assert len(ports.writes)==1


def test_uncertainty_handler_is_explicitly_audited():
    root=Path(__file__).resolve().parents[1]
    source=(root/'devices/axefx3/delay_writer.py').read_text(encoding='utf-8')
    broad=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.ExceptHandler)
        and isinstance(n.type,ast.Name) and n.type.id=='Exception']
    records=json.loads((root/'tests/data/broad_except_audit.json').read_text(encoding='utf-8'))['component_blocks']
    own=[r for r in records if r['file']=='devices/axefx3/delay_writer.py']
    assert len(broad)==len(own)==1 and own[0]['function']=='DelayWriter.apply_delay'
