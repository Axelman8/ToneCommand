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
from devices.axefx3.geq_writer import GEQEdit,GEQWriter,GEQReadbackError,display_query
from fm9.device import ReadOnly
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_live_observation import ObservationPorts


class GEQPorts(ObservationPorts):
    def __init__(self):
        super().__init__();self.identity=RELEASE3302
        self.cells.append((5,0,50,False,0))
        channel=[0]*20;channel[:10]=[32767]*10
        channel[11]=52427;channel[12]=32767;channel[15]=4;channel[16]=32767
        self.words[50]=channel*4
        self.writes,self.behavior,self.channel,self.bypassed=[],'apply',0,True

    def send(self,message):
        f=message.bytes()
        if f[5]==1 and f[6:8] in ([9,0],[82,0]):
            self.writes.append(f)
            if self.behavior=='raise':raise OSError('Unknown send outcome')
            if self.behavior=='ignore':return
            assert f[8:10]==[50,0] and f[10] in range(10) and f[11]==0
            raw=sum(b<<(7*i) for i,b in enumerate(f[12:17]))
            value=struct.unpack('<f',raw.to_bytes(4,'little'))[0]
            self.words[50][f[10]]=round((value+12)/24*65534) if f[6]==9 else round(value*65534)
            if self.behavior=='other_channel':self.words[50][20]+=1
            if self.behavior=='other_param':self.words[50][11]+=1
            if self.behavior=='system':self.words[200][0]-=1
            if self.behavior=='modifier':self.words[34][24]-=1
            if self.behavior=='channel':self.channel=1
            if self.behavior=='bypass':self.bypassed=False
            return
        if f[5:10]==[1,16,0,50,0]:
            self.sent.append(f);pid=f[10]
            text=f'{self.words[50][pid]/65534*24-12:.2f}'
            if self.behavior=='wrong_units':text+=' dB'
            if self.behavior=='display_wrong':text='99.00'
            raw=(text+'\0Retained').encode().ljust(28,b'\0')
            if self.behavior=='no_nul':raw=b'7'*28
            bits=''.join(f'{b:08b}' for b in raw)
            data=[int(bits[i:i+7],2) for i in range(0,224,7)]
            if self.behavior=='short':data.pop()
            self.queue.append(mido.Message('sysex',data=p.envelope(1,
                [16,0,50,0,pid,0,*([0]*7),len(data),0,*data,*([0]*5)])[1:-1]))
            return
        return super().send(message)

    def answer(self,f):
        if f[5]==19:return [p.envelope(19,[50,0,64+2*self.channel+int(self.bypassed),
            58,0,64,78,1,64,72,1,16,73,1,16])[1:-1]]
        return super().answer(f)


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.geq_writer.time.sleep',lambda _:None)
    ports=GEQPorts();dev=GEQWriter((ports.inp,ports.outp))
    yield dev,ports
    dev.close()


@pytest.mark.parametrize('pid',range(10))
def test_each_band_write_display_and_whole_observed_preservation(device,pid):
    dev,ports=device;before=dev.capture().data()
    edit=GEQEdit(323,f'band{pid+1}',-3.2 if pid%2==0 else 4.7)
    review=dev.review_geq(edit)
    assert review.preview()['leaves_bypassed'] and review.preview()['shared_channel'] and not ports.writes
    assert dev.apply_geq(review,external_audio_muted=True)==dict(verified=True,sent=True,stored=False)
    after=dev.capture().data();after['bulk']['50'][pid]=before['bulk']['50'][pid]
    assert after==before and len(ports.writes)==1 and not dev.capabilities().verifies_writes
    with pytest.raises(ReadOnly):dev.apply_geq(review,external_audio_muted=True)


@pytest.mark.parametrize('pid',range(10))
def test_each_matching_value_is_readonly_noop(device,pid):
    dev,ports=device;review=dev.review_geq(GEQEdit(323,f'band{pid+1}',0))
    assert not dev.apply_geq(review,external_audio_muted=True)['sent'] and not ports.writes


@pytest.mark.parametrize('pid',range(10))
def test_each_zero_is_distinct_normalized_set_not_zero_get(device,pid):
    dev,ports=device;ports.words[50][pid]=round(15/24*65534)
    edit=GEQEdit(323,f'band{pid+1}',0);review=dev.review_geq(edit)
    assert dev.apply_geq(review,external_audio_muted=True)['sent']
    frame=ports.writes[0];raw=sum(b<<(7*i) for i,b in enumerate(frame[12:17]))
    assert frame[6:12]==[82,0,50,0,pid,0] and struct.unpack('<f',raw.to_bytes(4,'little'))[0]==.5
    assert ports.words[50][pid]==32767 and edit.frame()==GEQEdit(323,f'band{pid+1}',-0.).frame()


def test_model_display_get_is_not_in_final_read_surface(device):
    dev,ports=device;before=len(ports.sent)
    with pytest.raises(ReadOnly):dev._send(display_query(15))
    assert len(ports.sent)==before


@pytest.mark.parametrize('fault',['model','layout','channel','modifier','identity','target',
    'active','undefined','wrong_units','display_wrong','short','no_nul'])
def test_unqualified_preflight_sends_nothing(device,fault):
    dev,ports=device
    if fault=='model':ports.words[50][15]=3
    elif fault=='layout':ports.words[50].pop()
    elif fault=='channel':ports.channel=1
    elif fault=='modifier':ports.words[3][8:10]=[50,0]
    elif fault=='identity':ports.identity=tuple(p.envelope(8,[33,2])[1:-1])
    elif fault=='target':ports.preset=324
    elif fault=='active':ports.bypassed=False
    elif fault=='undefined':ports.words[50][0]=65535
    else:ports.behavior=fault
    with pytest.raises((ReadOnly,ValueError)):dev.review_geq(GEQEdit(323,'band1',-3))
    assert not ports.writes


@pytest.mark.parametrize('fault',['raise','ignore','other_channel','other_param','system','modifier','channel','bypass'])
def test_uncertain_write_latches_without_retry_or_automatic_restore(device,fault):
    dev,ports=device;review=dev.review_geq(GEQEdit(323,'band1',-3));ports.behavior=fault
    with pytest.raises(GEQReadbackError):dev.apply_geq(review,external_audio_muted=True)
    assert dev._uncertain and len(ports.writes)==1
    with pytest.raises(ReadOnly):dev.review_geq(GEQEdit(323,'band2',3))
    assert len(ports.writes)==1


@pytest.mark.parametrize('control,value',[('band0',0),('band11',0),('level',0),('band1',-12.1),
    ('band1',12.1),('band1',.01),('band1',True),('band1',float('nan')),('band1',float('inf')),('band1','3')])
def test_values_are_strict_and_not_clamped(control,value):
    with pytest.raises(ValueError):GEQEdit(323,control,value)


@pytest.mark.parametrize('preset',[True,-1,1024,323.,'323'])
def test_bad_target(preset):
    with pytest.raises(ValueError):GEQEdit(preset,'band1',3)


@pytest.mark.parametrize('chassis',['mk1','turbo','unknown'])
def test_unqualified_chassis_refuses_before_open(monkeypatch,chassis):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    with pytest.raises(ReadOnly):GEQWriter(chassis=chassis)


def test_foreign_expired_review_and_explicit_mute(device,monkeypatch):
    dev,ports=device;review=dev.review_geq(GEQEdit(323,'band1',-3))
    with pytest.raises(ReadOnly):dev.apply_geq(replace(review),external_audio_muted=True)
    for mute in (False,1,None):
        with pytest.raises(ReadOnly):dev.apply_geq(review,external_audio_muted=mute)
    monkeypatch.setattr('devices.axefx3.geq_writer.time.monotonic',lambda:review.expires+1)
    with pytest.raises(ReadOnly):dev.apply_geq(review,external_audio_muted=True)
    assert not ports.writes


def test_direct_cross_thread_and_replayed_output_is_refused(device):
    dev,ports=device;edit=GEQEdit(323,'band1',-3)
    with pytest.raises(ReadOnly):dev._send(edit.frame())
    denied=[]
    with dev.outp._once(edit):
        def cross():
            try:dev._send(edit.frame())
            except ReadOnly:denied.append(True)
        thread=threading.Thread(target=cross);thread.start();thread.join()
        assert denied==[True];dev._send(edit.frame())
        with pytest.raises(ReadOnly):dev._send(edit.frame())
    assert len(ports.writes)==1


def test_uncertainty_handler_is_explicitly_audited():
    root=Path(__file__).resolve().parents[1]
    source=(root/'devices/axefx3/geq_writer.py').read_text(encoding='utf-8')
    broad=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.ExceptHandler)
        and isinstance(n.type,ast.Name) and n.type.id=='Exception']
    records=json.loads((root/'tests/data/broad_except_audit.json').read_text(encoding='utf-8'))['component_blocks']
    own=[r for r in records if r['file']=='devices/axefx3/geq_writer.py']
    assert len(broad)==len(own)==1 and own[0]['function']=='GEQWriter.apply_geq'
