"""Registered shared stages with injected traffic; no provider or physical MIDI."""
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient

import server
from devices.axefx3 import edit_routes
from devices.axefx3.adapter import ReadOnlyRegistry
from devices.axefx3.edit_workflow import proposal
from devices.axefx3.geq_writer import GEQEdit,GEQWriter
from fm9.device import ReadOnly
from tests.test_axefx3_geq_writer import GEQPorts

FLAG='TONECOMMAND_AXEFX3_REVIEWED_GEQ_3302'
OTHERS=('AMP','AMP_BETA5','PHASER_3302','DRIVE_3302','CHORUS_3302','DELAY_3302','REVERB_3302','COMPRESSOR_3302')
ACTION=dict(kind='set_param',block='geq',instance=1,param='GEQ_GAIN1',value=-3.)


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv(FLAG,'1')
    for flag in OTHERS:monkeypatch.delenv('TONECOMMAND_AXEFX3_REVIEWED_'+flag,raising=False)
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('Physical MIDI'))
    monkeypatch.setattr('devices.axefx3.geq_writer.time.sleep',lambda _:None)
    monkeypatch.setattr(server.planner,'plan',lambda *a,**k:pytest.fail('Provider called'))
    ports=GEQPorts();dev=GEQWriter((ports.inp,ports.outp))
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


@pytest.mark.parametrize('i',range(10))
def test_each_typed_band_and_shared_review_confirm_send(api,i):
    client,dev,ports=api;action={**ACTION,'param':f'GEQ_GAIN{i+1}'}
    normalized,edit=proposal([action],323)
    assert type(edit) is GEQEdit and edit.pid==i and normalized['param']==action['param']
    state=client.get('/api/axefx3/edit/state').json()
    assert state['available'] and state['block']=='geq' and state['leaves_bypassed']
    assert state['values']=={f'GEQ_GAIN{j+1}':0. for j in range(10)}
    assert len(state['controls'])==10
    assert all(c['minimum']==-12. and c['maximum']==12. and c['step']==.1 for c in state['controls'])
    view=prepare(client,action);assert 'Graphic EQ' in view['summary'] and not ports.writes
    view=client.post('/api/axefx3/edit/review',json=payload(view)).json()
    armed=client.post('/api/axefx3/edit/confirm',json=payload(view,True));assert armed.status_code==200
    result=client.post('/api/axefx3/edit/send',json=payload(armed.json(),True))
    assert result.status_code==200 and result.json()['verified'] and not result.json()['stored']
    assert len(ports.writes)==1 and not dev.capabilities().verifies_writes
    assert client.post('/api/axefx3/edit/send',json=payload(armed.json(),True)).status_code==409


@pytest.mark.parametrize('fault',['model','channel','layout','wrong_units','active','undefined'])
def test_unqualified_state_never_shows_available_or_writes(api,fault):
    client,dev,ports=api
    if fault=='model':ports.words[50][15]=3
    elif fault=='channel':ports.channel=1
    elif fault=='layout':ports.words[50].pop()
    elif fault=='active':ports.bypassed=False
    elif fault=='undefined':ports.words[50][0]=65535
    else:ports.behavior=fault
    state=client.get('/api/axefx3/edit/state').json()
    assert state['configured'] and not state['available'] and not ports.writes and state['block']=='geq'


def test_invalid_band_unrelated_fields_and_cross_writer_are_refused(api):
    client,dev,ports=api
    for changes in (dict(param='GEQ_GAIN11'),dict(param='GEQ_LEVEL'),dict(block='amp'),
        dict(instance=2),dict(pedal='external2'),dict(value=12.1)):
        with pytest.raises(ValueError):proposal([{**ACTION,**changes}],323)
    for action in (dict(kind='set_param',block='amp',param='DISTORT_DRIVE',value=3.),
        dict(kind='rename_preset',type_name='Wrong writer')):
        assert client.post('/api/axefx3/edit/prepare',json=dict(actions=[action],expected_preset=323,expected_scene=1)).status_code==409
    assert not ports.writes


def test_uncertainty_is_reported_without_second_send(api):
    client,dev,ports=api;view=prepare(client)
    view=client.post('/api/axefx3/edit/review',json=payload(view)).json()
    view=client.post('/api/axefx3/edit/confirm',json=payload(view,True)).json()
    ports.behavior='ignore'
    result=client.post('/api/axefx3/edit/send',json=payload(view,True))
    assert result.status_code==409 and result.json()['uncertain'] and dev._uncertain and len(ports.writes)==1
    assert client.post('/api/axefx3/edit/send',json=payload(view,True)).status_code==409
    assert len(ports.writes)==1


@pytest.mark.parametrize('old',OTHERS)
def test_conflicting_opt_ins_never_open_midi(monkeypatch,old):
    monkeypatch.setenv(FLAG,'1');monkeypatch.setenv('TONECOMMAND_AXEFX3_REVIEWED_'+old,'1')
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No open'))
    assert edit_routes.configured_writer() is None
    with pytest.raises(ReadOnly):edit_routes.connect('mk2')
