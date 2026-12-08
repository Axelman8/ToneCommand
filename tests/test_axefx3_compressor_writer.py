"""Independent injected traffic, not native hardware qualification."""
from dataclasses import replace
import ast
import json
from pathlib import Path
import struct
import threading

import mido
import pytest

from devices.axefx3 import protocol as p
from devices.axefx3.compressor_writer import CompressorEdit,CompressorWriter,CompressorReadbackError,display_query
from fm9.device import ReadOnly
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_live_observation import ObservationPorts


class CompressorPorts(ObservationPorts):
    def __init__(self):
        super().__init__();self.identity=RELEASE3302
        self.cells.append((5,0,46,False,0))
        channel=[0]*37;channel[0]=19660;channel[11]=65534;channel[4]=13107
        self.words[46]=channel*4
        self.writes,self.behavior,self.channel,self.bypassed=[],'apply',0,True

    def send(self,message):
        f=message.bytes()
        if f[5]==1 and f[6:8] in ([9,0],[82,0]):
            self.writes.append(f)
            if self.behavior=='raise':raise OSError('Unknown send outcome')
            if self.behavior=='ignore':return
            assert f[8:10]==[46,0] and f[10] in (0,11) and f[11]==0
            raw=sum(b<<(7*i) for i,b in enumerate(f[12:17]))
            value=struct.unpack('<f',raw.to_bytes(4,'little'))[0]
            self.words[46][f[10]]=round((value+60)/80*65534) if f[10]==0 and f[6]==9 else round(value*65534)
            if self.behavior=='other_channel':self.words[46][37]+=1
            if self.behavior=='other_param':self.words[46][4]+=1
            if self.behavior=='system':self.words[200][0]-=1
            if self.behavior=='modifier':self.words[34][24]-=1
            if self.behavior=='channel':self.channel=1
            if self.behavior=='bypass':self.bypassed=False
            return
        if f[5:10]==[1,16,0,46,0]:
            self.sent.append(f);pid=f[10]
            text=(f'{self.words[46][0]/65534*80-60:.1f} dB' if pid==0
                  else f'{self.words[46][11]/65534*100:.1f} %')
            if self.behavior=='wrong_units':text+=' Hz'
            if self.behavior=='display_wrong':text='999.0 %'
            raw=(text+'\0Retained').encode().ljust(28,b'\0')
            if self.behavior=='no_nul':raw=b'7'*28
            bits=''.join(f'{b:08b}' for b in raw)
            data=[int(bits[i:i+7],2) for i in range(0,224,7)]
            if self.behavior=='short':data.pop()
            self.queue.append(mido.Message('sysex',data=p.envelope(1,
                [16,0,46,0,pid,0,*([0]*7),len(data),0,*data,*([0]*5)])[1:-1]))
            return
        return super().send(message)

    def answer(self,f):
        if f[5]==19:return [p.envelope(19,[46,0,64+2*self.channel+int(self.bypassed),
            58,0,64,78,1,64,72,1,16,73,1,16])[1:-1]]
        return super().answer(f)


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.compressor_writer.time.sleep',lambda _:None)
    ports=CompressorPorts();dev=CompressorWriter((ports.inp,ports.outp))
    yield dev,ports
    dev.close()


@pytest.mark.parametrize('control,value,pid',[('threshold',-30,0),('mix',75,11)])
def test_review_write_display_and_whole_observed_preservation(device,control,value,pid):
    dev,ports=device;before=dev.capture().data()
    review=dev.review_compressor(CompressorEdit(323,control,value))
    assert review.preview()['leaves_bypassed'] and review.preview()['shared_channel'] and not ports.writes
    assert dev.apply_compressor(review,external_audio_muted=True)==dict(verified=True,sent=True,stored=False)
    after=dev.capture().data();after['bulk']['46'][pid]=before['bulk']['46'][pid]
    assert after==before and len(ports.writes)==1 and not dev.capabilities().verifies_writes
    with pytest.raises(ReadOnly):dev.apply_compressor(review,external_audio_muted=True)


@pytest.mark.parametrize('control,value',[('threshold',-36),('mix',100)])
def test_matching_value_is_readonly_noop(device,control,value):
    dev,ports=device;review=dev.review_compressor(CompressorEdit(323,control,value))
    assert not dev.apply_compressor(review,external_audio_muted=True)['sent'] and not ports.writes


def test_mix_zero_is_a_true_normalized_set_not_a_zero_get(device):
    dev,ports=device;edit=CompressorEdit(323,'mix',0)
    review=dev.review_compressor(edit)
    assert dev.apply_compressor(review,external_audio_muted=True)['sent']
    assert ports.words[46][11]==0 and ports.writes[0][6:17]==[82,0,46,0,11,0,*([0]*5)]
    assert CompressorEdit(323,'mix',-0.).frame()==edit.frame()
    with pytest.raises(ReadOnly):dev._send(p.envelope(1,[9,0,46,0,11,0,*([0]*9)]))


def test_model_display_get_is_not_in_the_final_read_surface(device):
    dev,ports=device;before=len(ports.sent)
    with pytest.raises(ReadOnly):dev._send(display_query(12))
    assert len(ports.sent)==before


def test_threshold_zero_has_its_distinct_signed_normalized_setter(device):
    dev,ports=device;edit=CompressorEdit(323,'threshold',0)
    review=dev.review_compressor(edit)
    assert dev.apply_compressor(review,external_audio_muted=True)['sent']
    frame=ports.writes[0]
    raw=sum(b<<(7*i) for i,b in enumerate(frame[12:17]))
    assert frame[6:12]==[82,0,46,0,0,0]
    assert struct.unpack('<f',raw.to_bytes(4,'little'))[0]==.75
    assert edit.frame()==CompressorEdit(323,'threshold',-0.).frame()


@pytest.mark.parametrize('pid',[6,16])
def test_automatic_modes_and_their_modifiers_refuse_before_write(device,pid):
    dev,ports=device;ports.words[46][pid]=1
    with pytest.raises(ReadOnly):dev.review_compressor(CompressorEdit(323,'threshold',-30))
    ports.words[46][pid]=0;ports.words[3][8:10]=[46,pid]
    with pytest.raises(ReadOnly):dev.review_compressor(CompressorEdit(323,'threshold',-30))
    assert not ports.writes


@pytest.mark.parametrize('fault',['model','layout','channel','modifier','identity','target',
    'active','undefined','wrong_units','display_wrong','short','no_nul'])
def test_unqualified_preflight_sends_nothing(device,fault):
    dev,ports=device
    if fault=='model':ports.words[46][12]=1
    elif fault=='layout':ports.words[46].pop()
    elif fault=='channel':ports.channel=1
    elif fault=='modifier':ports.words[3][8:10]=[46,0]
    elif fault=='identity':ports.identity=tuple(p.envelope(8,[33,2])[1:-1])
    elif fault=='target':ports.preset=324
    elif fault=='active':ports.bypassed=False
    elif fault=='undefined':ports.words[46][0]=65535
    else:ports.behavior=fault
    with pytest.raises((ReadOnly,ValueError)):dev.review_compressor(CompressorEdit(323,'threshold',-30))
    assert not ports.writes


@pytest.mark.parametrize('fault',['raise','ignore','other_channel','other_param','system','modifier','channel','bypass'])
def test_uncertain_write_latches_without_retry_or_automatic_restore(device,fault):
    dev,ports=device;review=dev.review_compressor(CompressorEdit(323,'threshold',-30));ports.behavior=fault
    with pytest.raises(CompressorReadbackError):dev.apply_compressor(review,external_audio_muted=True)
    assert dev._uncertain and len(ports.writes)==1
    with pytest.raises(ReadOnly):dev.review_compressor(CompressorEdit(323,'mix',75))
    assert len(ports.writes)==1


@pytest.mark.parametrize('control,value',[('threshold',.1),('threshold',-60.1),('threshold',-36.01),('mix',100.1),
    ('level',0),('threshold',True),('mix',float('nan')),('mix',float('inf')),('mix','25'),('mix',.01)])
def test_values_are_strict_and_not_clamped(control,value):
    with pytest.raises(ValueError):CompressorEdit(323,control,value)


@pytest.mark.parametrize('preset',[True,-1,1024,323.,'323'])
def test_bad_target(preset):
    with pytest.raises(ValueError):CompressorEdit(preset,'mix',75)


@pytest.mark.parametrize('chassis',['mk1','turbo','unknown'])
def test_unqualified_chassis_refuses_before_open(monkeypatch,chassis):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    with pytest.raises(ReadOnly):CompressorWriter(chassis=chassis)


def test_foreign_expired_review_and_explicit_mute(device,monkeypatch):
    dev,ports=device;review=dev.review_compressor(CompressorEdit(323,'threshold',-30))
    with pytest.raises(ReadOnly):dev.apply_compressor(replace(review),external_audio_muted=True)
    for mute in (False,1,None):
        with pytest.raises(ReadOnly):dev.apply_compressor(review,external_audio_muted=mute)
    monkeypatch.setattr('devices.axefx3.compressor_writer.time.monotonic',lambda:review.expires+1)
    with pytest.raises(ReadOnly):dev.apply_compressor(review,external_audio_muted=True)
    assert not ports.writes


def test_direct_cross_thread_and_replayed_output_is_refused(device):
    dev,ports=device;edit=CompressorEdit(323,'mix',75)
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
    source=(root/'devices/axefx3/compressor_writer.py').read_text(encoding='utf-8')
    broad=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.ExceptHandler)
        and isinstance(n.type,ast.Name) and n.type.id=='Exception']
    records=json.loads((root/'tests/data/broad_except_audit.json').read_text(encoding='utf-8'))['component_blocks']
    own=[r for r in records if r['file']=='devices/axefx3/compressor_writer.py']
    assert len(broad)==len(own)==1 and own[0]['function']=='CompressorWriter.apply_compressor'
