"""Registered shared stages with injected traffic; no provider or physical MIDI."""
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient

import server
from devices.axefx3 import edit_routes
from devices.axefx3.adapter import ReadOnlyRegistry
from devices.axefx3.edit_workflow import proposal
from devices.axefx3.delay_writer import DelayEdit, DelayWriter
from fm9.device import ReadOnly
from tests.test_axefx3_delay_writer import DelayPorts


FLAG = 'TONECOMMAND_AXEFX3_REVIEWED_DELAY_3302'
ACTION = dict(kind='set_param', block='delay', instance=1, param='DELAY_MIX', value=35.)


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv(FLAG, '1')
    for flag in ('TONECOMMAND_AXEFX3_REVIEWED_AMP', 'TONECOMMAND_AXEFX3_REVIEWED_AMP_BETA5', 'TONECOMMAND_AXEFX3_REVIEWED_PHASER_3302','TONECOMMAND_AXEFX3_REVIEWED_DRIVE_3302','TONECOMMAND_AXEFX3_REVIEWED_CHORUS_3302'):
        monkeypatch.delenv(flag, raising=False)
    monkeypatch.setattr('fm9.midi_transport.open_ports', lambda *a, **k: pytest.fail('Physical MIDI'))
    monkeypatch.setattr('devices.axefx3.delay_writer.time.sleep', lambda _: None)
    monkeypatch.setattr(server.planner, 'plan', lambda *a, **k: pytest.fail('Provider called'))
    ports = DelayPorts()
    dev = DelayWriter((ports.inp, ports.outp))
    monkeypatch.setattr(server, '_context', server.DeviceContext('axefx3', ReadOnlyRegistry(), dev, 'Fractal Axe-Fx III'))
    monkeypatch.setattr(server, '_selected_kind', {'kind':'axefx3'})
    monkeypatch.setattr(server, '_gig_mode', {'on':False})
    monkeypatch.setattr(server, '_plan_revisions', {})
    server._afx3_edit_workflow.discard()
    client = TestClient(server.app)
    yield client, dev, ports
    client.close(); server._afx3_edit_workflow.discard(); dev.close()


def payload(view, consent=False):
    result = {k:deepcopy(view[k]) for k in ('token','actions','plan_digest','expected_preset','expected_scene')}
    if consent: result.update(target_confirmed=True, external_audio_muted=True)
    return result


def prepare(client, action=ACTION):
    result = client.post('/api/axefx3/edit/prepare', json=dict(actions=[action], expected_preset=323, expected_scene=1))
    assert result.status_code == 200, result.text
    return result.json()


def test_typed_delay_action_never_crosses_amp_or_name_contract():
    normalized, edit = proposal([ACTION], 323)
    assert type(edit) is DelayEdit and normalized['param'] == 'DELAY_MIX'
    for changes in (dict(param='DISTORT_DRIVE'), dict(block='amp'), dict(instance=2),
                    dict(param='DELAY_LEVEL'), dict(value=-1), dict(pedal='external2')):
        with pytest.raises(ValueError): proposal([{**ACTION, **changes}], 323)


def test_selected_writer_metadata_and_shared_review_confirm_send(api):
    client, dev, ports = api
    state = client.get('/api/axefx3/edit/state').json()
    assert state['available'] and state['block'] == 'delay'
    assert state['values'] == {'DELAY_TIME':320., 'DELAY_FEED':0., 'DELAY_MIX':15.}
    assert [c['param'] for c in state['controls']] == ['DELAY_TIME','DELAY_FEED','DELAY_MIX']
    view = prepare(client)
    assert 'Delay' in view['summary'] and not ports.writes
    view = client.post('/api/axefx3/edit/review', json=payload(view)).json()
    armed = client.post('/api/axefx3/edit/confirm', json=payload(view, True))
    assert armed.status_code == 200, armed.text
    result = client.post('/api/axefx3/edit/send', json=payload(armed.json(), True))
    assert result.status_code == 200, result.text
    assert result.json()['verified'] and not result.json()['stored']
    assert len(ports.writes) == 1 and not dev.capabilities().verifies_writes
    assert client.post('/api/axefx3/edit/send', json=payload(armed.json(), True)).status_code == 409


@pytest.mark.parametrize('fault', ['model', 'mode', 'tempo', 'channel', 'layout', 'wrong_units', 'active'])
def test_unqualified_state_never_shows_available_or_writes(api, fault):
    client, dev, ports = api
    if fault == 'model': ports.words[70][0] = 1
    elif fault == 'mode': ports.words[70][1] = 1
    elif fault == 'tempo': ports.words[70][9] = 1
    elif fault == 'channel': ports.channel = 1
    elif fault == 'layout': ports.words[70].pop()
    elif fault == 'active': ports.bypassed = False
    else: ports.behavior = fault
    state = client.get('/api/axefx3/edit/state').json()
    assert state['configured'] and not state['available'] and not ports.writes
    assert state['block'] == 'delay'
    assert [c['param'] for c in state['controls']] == ['DELAY_TIME', 'DELAY_FEED', 'DELAY_MIX']


def test_no_cross_writer_action_or_whole_rig(api):
    client, dev, ports = api
    for action in (dict(kind='set_param', block='amp', param='DISTORT_DRIVE', value=3.3),
                   dict(kind='rename_preset', type_name='Wrong writer')):
        result = client.post('/api/axefx3/edit/prepare', json=dict(actions=[action], expected_preset=323, expected_scene=1))
        assert result.status_code == 409
    assert not ports.writes


def test_uncertainty_is_reported_without_second_send(api):
    client, dev, ports = api
    view = prepare(client)
    view = client.post('/api/axefx3/edit/review', json=payload(view)).json()
    view = client.post('/api/axefx3/edit/confirm', json=payload(view, True)).json()
    ports.behavior = 'ignore'
    result = client.post('/api/axefx3/edit/send', json=payload(view, True))
    assert result.status_code == 409 and result.json()['uncertain']
    assert dev._uncertain and len(ports.writes) == 1
    assert client.post('/api/axefx3/edit/send', json=payload(view, True)).status_code == 409
    assert len(ports.writes) == 1


@pytest.mark.parametrize('old', ['TONECOMMAND_AXEFX3_REVIEWED_AMP','TONECOMMAND_AXEFX3_REVIEWED_AMP_BETA5','TONECOMMAND_AXEFX3_REVIEWED_PHASER_3302','TONECOMMAND_AXEFX3_REVIEWED_DRIVE_3302','TONECOMMAND_AXEFX3_REVIEWED_CHORUS_3302'])
def test_conflicting_opt_ins_never_open_midi(monkeypatch, old):
    monkeypatch.setenv(FLAG, '1'); monkeypatch.setenv(old, '1')
    monkeypatch.setattr('fm9.midi_transport.open_ports', lambda *a, **k: pytest.fail('No open'))
    assert edit_routes.configured_writer() is None
    with pytest.raises(ReadOnly): edit_routes.connect('mk2')
