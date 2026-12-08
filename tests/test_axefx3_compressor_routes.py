"""Registered shared stages with injected traffic; no provider or physical MIDI."""
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient

import server
from devices.axefx3 import edit_routes
from devices.axefx3.adapter import ReadOnlyRegistry
from devices.axefx3.edit_workflow import proposal
from devices.axefx3.compressor_writer import CompressorEdit, CompressorWriter
from fm9.device import ReadOnly
from tests.test_axefx3_compressor_writer import CompressorPorts

FLAG='TONECOMMAND_AXEFX3_REVIEWED_COMPRESSOR_3302'
OTHER_FLAGS=('AMP','AMP_BETA5','PHASER_3302','DRIVE_3302','CHORUS_3302','DELAY_3302','REVERB_3302')
ACTION=dict(kind='set_param',block='compressor',instance=1,param='COMP_MIX',value=75.)


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv(FLAG,'1')
    for flag in OTHER_FLAGS:monkeypatch.delenv('TONECOMMAND_AXEFX3_REVIEWED_'+flag,raising=False)
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('Physical MIDI'))
    monkeypatch.setattr('devices.axefx3.compressor_writer.time.sleep',lambda _:None)
    monkeypatch.setattr(server.planner,'plan',lambda *a,**k:pytest.fail('Provider called'))
    ports=CompressorPorts();dev=CompressorWriter((ports.inp,ports.outp))
    monkeypatch.setattr(server,'_context',server.DeviceContext('axefx3',ReadOnlyRegistry(),dev,'Fractal Axe-Fx III'))
    monkeypatch.setattr(server,'_selected_kind',{'kind':'axefx3'})
    monkeypatch.setattr(server,'_gig_mode',{'on':False})
    monkeypatch.setattr(server,'_plan_revisions',{})
    server._afx3_edit_workflow.discard();client=TestClient(server.app)
    yield client,dev,ports
    client.close();server._afx3_edit_workflow.discard();dev.close()


def payload(view,consent=False):
    result={k:deepcopy(view[k]) for k in ('token','actions','plan_digest','expected_preset','expected_scene')}
    if consent:result.update(target_confirmed=True,external_audio_muted=True)
    return result


def prepare(client,action=ACTION):
    result=client.post('/api/axefx3/edit/prepare',json=dict(actions=[action],expected_preset=323,expected_scene=1))
    assert result.status_code==200,result.text
    return result.json()


def test_typed_compressor_never_crosses_other_writer_contracts():
    normalized,edit=proposal([ACTION],323)
    assert type(edit) is CompressorEdit and normalized['param']=='COMP_MIX'
    for changes in (dict(param='DELAY_MIX'),dict(block='amp'),dict(instance=2),
        dict(param='COMP_LEVEL'),dict(value=-1),dict(pedal='external2')):
        with pytest.raises(ValueError):proposal([{**ACTION,**changes}],323)


def test_metadata_and_shared_review_confirm_send(api):
    client,dev,ports=api
    state=client.get('/api/axefx3/edit/state').json()
    assert state['available'] and state['block']=='compressor'
    assert state['values']=={'COMP_THRESH':-36.,'COMP_MIX':100.}
    assert state['controls'][0]==dict(param='COMP_THRESH',label='Threshold (dB)',minimum=-60.,maximum=0.,step=.1)
    view=prepare(client);assert 'Compressor' in view['summary'] and not ports.writes
    view=client.post('/api/axefx3/edit/review',json=payload(view)).json()
    armed=client.post('/api/axefx3/edit/confirm',json=payload(view,True));assert armed.status_code==200
    result=client.post('/api/axefx3/edit/send',json=payload(armed.json(),True))
    assert result.status_code==200 and result.json()['verified'] and not result.json()['stored']
    assert len(ports.writes)==1 and not dev.capabilities().verifies_writes
    assert client.post('/api/axefx3/edit/send',json=payload(armed.json(),True)).status_code==409


@pytest.mark.parametrize('fault',['model','channel','layout','wrong_units','active','undefined','auto_makeup','auto_timing'])
def test_unqualified_state_never_shows_available_or_writes(api,fault):
    client,dev,ports=api
    if fault=='model':ports.words[46][12]=1
    elif fault=='channel':ports.channel=1
    elif fault=='layout':ports.words[46].pop()
    elif fault=='active':ports.bypassed=False
    elif fault=='auto_makeup':ports.words[46][6]=1
    elif fault=='auto_timing':ports.words[46][16]=1
    elif fault=='undefined':ports.words[46][0]=65535
    else:ports.behavior=fault
    state=client.get('/api/axefx3/edit/state').json()
    assert state['configured'] and not state['available'] and not ports.writes
    assert state['block']=='compressor'


def test_cross_writer_and_whole_rig_are_refused(api):
    client,dev,ports=api
    for action in (dict(kind='set_param',block='delay',param='DELAY_MIX',value=20.),
        dict(kind='rename_preset',type_name='Wrong writer')):
        assert client.post('/api/axefx3/edit/prepare',json=dict(actions=[action],expected_preset=323,expected_scene=1)).status_code==409
    assert client.post('/api/axefx3/edit/prepare',json=dict(actions=[ACTION],expected_preset=323,expected_scene=1,whole_rig=True)).status_code==400
    assert not ports.writes


def test_uncertainty_is_reported_without_second_send(api):
    client,dev,ports=api;view=prepare(client)
    view=client.post('/api/axefx3/edit/review',json=payload(view)).json()
    view=client.post('/api/axefx3/edit/confirm',json=payload(view,True)).json()
    ports.behavior='ignore'
    result=client.post('/api/axefx3/edit/send',json=payload(view,True))
    assert result.status_code==409 and result.json()['uncertain'] and dev._uncertain
    assert len(ports.writes)==1
    assert client.post('/api/axefx3/edit/send',json=payload(view,True)).status_code==409
    assert len(ports.writes)==1


@pytest.mark.parametrize('old',OTHER_FLAGS)
def test_conflicting_opt_ins_never_open_midi(monkeypatch,old):
    monkeypatch.setenv(FLAG,'1');monkeypatch.setenv('TONECOMMAND_AXEFX3_REVIEWED_'+old,'1')
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No open'))
    assert edit_routes.configured_writer() is None
    with pytest.raises(ReadOnly):edit_routes.connect('mk2')
