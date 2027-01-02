"""Eight measured families through one caller; fake MIDI/provider only."""
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
import server
from fm9.device import ReadOnly
from fm9.registry import Registry
from devices.axefx3 import edit_routes, settings_planning as planning
from devices.axefx3.batch_profiles import (
    MeasuredEffectsSettingsWriter, MEASURED_EFFECTS, SCOPES, scope_for)
from devices.axefx3.settings_map import PARAMS, FIXTURES
from tests.test_axefx3_settings_writer import SettingsPorts
from tests.test_axefx3_settings_planning import transition_body

FLAG = 'TONECOMMAND_AXEFX3_AI_MEASURED_EFFECTS_3302'
OTHERS = ('TONECOMMAND_AXEFX3_AI_3302','TONECOMMAND_AXEFX3_AI_TRANSITIONS_3302',
    'TONECOMMAND_AXEFX3_AI_MODELS_3302','TONECOMMAND_AXEFX3_AI_STAGED_MODELS_3302',
    'TONECOMMAND_AXEFX3_AI_BATCH_3302','TONECOMMAND_AXEFX3_AI_MULTIFAMILY_3302',
    'TONECOMMAND_AXEFX3_AI_GUITAR_BATCH_3302')
ACTIONS = [dict(kind='set_param',block='phaser',instance=1,param='PHASER_DEPTH',value=5.2),
    dict(kind='set_param',block='compressor',instance=1,param='COMP_MIX',value=80.),
    dict(kind='set_param',block='graphic eq',instance=1,param='GEQ_GAIN1',value=-1.)]


@pytest.fixture
def host(monkeypatch,axefx3_observation_clock):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.settings_writer.time.sleep',lambda _:None)
    for flag in (*OTHERS,*edit_routes.OTHER_WRITER_FLAGS):
        monkeypatch.delenv(flag,raising=False)
    monkeypatch.setenv(FLAG,'1')
    ports = SettingsPorts()
    defaults = {('FUZZ',1):5,('FUZZ',2):5,('FUZZ',4):50,('CHORUS',4):35,
        ('CHORUS',10):20,('PHASER',5):5,('PHASER',11):50,('DELAY',12):320,
        ('DELAY',14):0,('DELAY',0):15,('REVERB',11):1.8,('REVERB',0):15,
        ('COMP',0):-20,('COMP',11):75,**{('GEQ',p):0 for p in range(10)}}
    for key,value in defaults.items():
        row = PARAMS[key]
        ports.words[FIXTURES[key[0]].effect_id][row.word] = row.expected_word(value)
    dev = MeasuredEffectsSettingsWriter((ports.inp,ports.outp))
    monkeypatch.setattr(server,'device_context',lambda:SimpleNamespace(kind='axefx3',adapter=dev))
    monkeypatch.setattr(server,'device_target',lambda:('axefx3',[]))
    monkeypatch.setattr(server,'_gig_mode',{'on':False})
    monkeypatch.setattr(server,'_profile',{'loaded':None})
    monkeypatch.setattr(server,'_plan_revisions',{})
    server._afx3_edit_workflow.discard()
    try:yield dev,ports
    finally:server._afx3_edit_workflow.discard();dev.close()


def fake_plan(monkeypatch,actions=None):
    def plan(prompt,state,reference,**kwargs):
        assert MEASURED_EFFECTS.description in kwargs['system']
        assert MEASURED_EFFECTS.instruction in reference
        assert 'No partial plan admission' in reference
        assert kwargs['schema']['properties']['actions']['maxItems'] == 3
        return dict(kwargs['validate'](dict(summary='A measured adjustment',clarification=None,
            actions=deepcopy(ACTIONS if actions is None else actions))),backend='isolated-fake',model='test',attempts=[])
    monkeypatch.setattr(server.planner,'plan',plan)


def ticket(client):
    result = client.post('/api/plan',json={'prompt':'More phase movement, compression mix and less lowest EQ band. Preserve all else. Do not save.'})
    assert result.status_code == 200,result.text
    plan = result.json()
    result = client.post('/api/axefx3/edit/review',json=transition_body(plan['afx3_ticket']))
    assert result.status_code == 200,result.text
    result = client.post('/api/axefx3/edit/confirm',json=transition_body(result.json(),True))
    assert result.status_code == 200,result.text
    return result.json()


def test_three_previously_unexposed_families_use_one_preserving_send(host,monkeypatch):
    dev,ports = host
    before = dev.capture().data()
    fake_plan(monkeypatch)
    with TestClient(server.app) as client:
        prepared = ticket(client)
        assert not ports.writes
        sent = client.post('/api/axefx3/edit/send',json=transition_body(prepared,True))
        assert sent.status_code == 200,sent.text
        assert sent.json()['verified'] and sent.json()['sent'] == sent.json()['checked'] == 3
        assert not sent.json()['stored'] and not sent.json()['undo_available']
        assert client.post('/api/axefx3/edit/send',json=transition_body(prepared,True)).status_code == 409
    after = dev.capture().data()
    for eid,word in ((90,5),(46,11),(50,0)):
        after['bulk'][str(eid)][word] = before['bulk'][str(eid)][word]
    assert after == before and len(ports.writes) == 3 and not dev._uncertain


@pytest.mark.parametrize('key',list(PARAMS))
def test_all_existing_measured_rows_can_be_considered_but_only_when_available(host,key):
    dev,ports = host
    context = planning.inspect(dev)
    assert len(context.entries) == 26 and context.batch_scope == 'measured-effects'
    assert {family for family,*_ in context.entries} == set(FIXTURES)
    row = PARAMS[key]
    action = dict(kind='set_param',block=key[0],instance=1,
        param=Registry().spec(*key,1).name,value=5.2 if key[0]=='DISTORT' else row.dmin)
    admitted = planning.validate(dict(summary='One row',clarification=None,actions=[action]),context)
    assert len(admitted['actions']) == 1 and not ports.writes


def test_old_callers_and_direct_component_bound_are_unchanged_or_stricter(host):
    dev,ports = host
    context = planning.inspect(dev)
    for old in ('reverb','amp-delay-reverb','guitar-settings'):
        assert ('PHASER',5) not in SCOPES[old].targets
        with pytest.raises(ValueError):
            planning.validate(dict(summary='Not this caller',clarification=None,actions=ACTIONS),replace(context,batch_scope=old))
    assert scope_for(dev) is MEASURED_EFFECTS and MEASURED_EFFECTS.targets == frozenset(PARAMS)
    from devices.axefx3.settings_writer import SettingEdit
    edits = tuple(SettingEdit(323,'GEQ',i,-1) for i in range(4))
    with pytest.raises(ValueError):dev.review_settings(edits)
    assert not ports.writes


@pytest.mark.parametrize('actions',[
    [*ACTIONS,dict(ACTIONS[2],param='GEQ_GAIN2')], [ACTIONS[0],ACTIONS[0]],
    [dict(ACTIONS[0],value=True)], [dict(ACTIONS[0],value=20)],
    [dict(ACTIONS[0],instance=2)], [dict(ACTIONS[0],param='PHASER_LEVEL')],
    [dict(kind='set_scene',instance=1,value=2)], [dict(kind='store',instance=1,value=329)],
    [dict(kind='set_bypass',block='phaser',instance=1,bypassed=False)],
    [dict(kind='set_type',block='phaser',instance=1,type_name='Digital Mono')]])
def test_invalid_last_or_unmeasured_action_rejects_all_before_review(host,actions):
    dev,ports = host
    with pytest.raises((ReadOnly,ValueError,TypeError)):
        planning.validate(dict(summary='Refuse',clarification=None,actions=actions),planning.inspect(dev))
    assert not ports.writes


@pytest.mark.parametrize('fault',['model','channel','modifier','automatic'])
def test_current_context_gaps_stay_excluded(host,fault):
    dev,ports = host
    if fault == 'model':ports.words[90][0] = 1
    if fault == 'channel':ports.status[90][0] = 1
    if fault == 'modifier':ports.words[3][8:10] = [90,5]
    if fault == 'automatic':ports.words[46][6] = 1
    context = planning.inspect(dev)
    action = ACTIONS[1] if fault=='automatic' else ACTIONS[0]
    with pytest.raises(ValueError):
        planning.validate(dict(summary='Unavailable',clarification=None,actions=[action]),context)
    assert not ports.writes


@pytest.mark.parametrize('flag',(*OTHERS,*edit_routes.OTHER_WRITER_FLAGS))
def test_new_opt_in_is_exclusive_with_every_old_writer(host,monkeypatch,flag):
    monkeypatch.setenv(flag,'1')
    assert edit_routes.configured_writer() is None
    with pytest.raises(ReadOnly):edit_routes.connect('mk2')


def test_default_mk1_metadata_and_arbitrary_subclasses_do_not_gain_authority(host,monkeypatch):
    assert edit_routes.configured_writer() is MeasuredEffectsSettingsWriter
    with pytest.raises(ReadOnly):edit_routes.connect('mk1')
    class Other(MeasuredEffectsSettingsWriter):pass
    with pytest.raises(ReadOnly):scope_for(object.__new__(Other))
    with TestClient(server.app) as client:
        info = client.get('/api/axefx3/edit/state').json()
        assert info['configured'] and info['batch_scope'] == 'measured-effects' and info['batch_limit'] == 3
    monkeypatch.delenv(FLAG)
    assert edit_routes.configured_writer() is None


@pytest.mark.parametrize('failure_at',[1,2])
def test_partial_batch_latches_and_never_retries_or_restores(host,monkeypatch,failure_at):
    dev,ports = host
    fake_plan(monkeypatch)
    with TestClient(server.app) as client:
        prepared = ticket(client)
        raw = dev.outp._port.send
        def partial(message):
            if len(ports.writes)==failure_at:ports.behavior='raise'
            return raw(message)
        monkeypatch.setattr(dev.outp._port,'send',partial)
        result = client.post('/api/axefx3/edit/send',json=transition_body(prepared,True))
        assert result.status_code == 409 and result.json()['uncertain'] and not result.json()['retry_allowed']
        assert dev._uncertain and len(ports.writes) == failure_at+1
        assert client.post('/api/axefx3/edit/send',json=transition_body(prepared,True)).status_code == 409
