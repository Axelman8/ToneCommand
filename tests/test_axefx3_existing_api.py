"""Normal API dispatch with fake AI, ports and scene maps only."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
import threading
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from devices.axefx3 import tone_ui,existing_review
from tests.test_axefx3_existing_edit import rig,design,wire


@pytest.fixture
def api(rig,monkeypatch):
    dev,now,sent=rig;monkeypatch.setattr(existing_review,'RELEASED',True)
    host=SimpleNamespace(_lock=threading.RLock(),_settings_lock=threading.Lock(),_gig_mode={'on':False},
        _plan_revisions={},_audition={'open':False},device_context=lambda:SimpleNamespace(kind='axefx3',adapter=dev))
    monkeypatch.setattr(tone_ui.ai_settings,'apply_to_env',lambda:None)
    monkeypatch.setenv('PLANNER_BACKEND','cli');monkeypatch.setattr(tone_ui.planner,'candidates',lambda:['cli'])
    ai=Mock(side_effect=lambda *a,**kw:kw['validate'](dict(proposal=design(),clarification=None)))
    monkeypatch.setattr(tone_ui.planner,'plan',ai)
    app=FastAPI();tone_ui.register(app,host)
    with TestClient(app) as client:yield client,dev,now,sent,host,ai


def scan(client):
    response=client.post('/api/axefx3/existing/scan',json=dict(expected_preset=323,external_audio_muted=True,target_confirmed=True))
    assert response.status_code==200,response.text
    return response.json()


def body(capture):return dict(expected_preset=323,scan_token=capture['token'],prompt='Make all eight existing scenes darker bluesrock, keeping the chain.')


def test_selected_ai_review_and_normal_send_apply_only_the_delta(api):
    client,dev,now,sent,host,ai=api;capture=scan(client);before=deepcopy(now);count=len(sent)
    response=client.post('/api/axefx3/existing/plan',json=body(capture))
    assert response.status_code==200,response.text
    proposal=response.json();assert proposal['mode']=='existing33' and now==before and len(sent)==count
    assert ai.call_count==1 and 'editable_parameters' in ai.call_args.args[2]
    wire(dev,now,design())
    result=client.post('/api/axefx3/send',json=dict(token=proposal['token'],external_audio_muted=True,target_confirmed=True))
    assert result.status_code==200 and result.json()['ok'] and result.json()['scene_maps_verified']==8
    assert not result.json()['stored']


def test_survey_requires_explicit_navigation_consents_and_discard_invalidates_it(api):
    client,dev,now,sent,host,ai=api
    assert client.post('/api/axefx3/existing/scan',json={'expected_preset':323}).status_code==409
    assert not sent
    capture=scan(client);client.post('/api/axefx3/discard',json={});before=len(sent)
    assert client.post('/api/axefx3/existing/plan',json=body(capture)).status_code==409
    assert len(sent)==before;ai.assert_not_called()


def test_invalid_design_gets_one_bounded_correction_not_an_extra_hardware_write(api):
    client,dev,now,sent,host,ai=api;capture=scan(client);before=deepcopy(now)
    bad=design();bad['changes'][0]['parameter']='UNSUPPORTED'
    outputs=iter([bad,design()]);ai.side_effect=lambda *a,**kw:kw['validate'](next(outputs))
    result=client.post('/api/axefx3/existing/plan',json=body(capture))
    assert result.status_code==200,result.text
    assert ai.call_count==2 and now==before and 'DESIGN SELF-CORRECTION' in ai.call_args.args[0]


def test_genuine_scope_question_can_be_answered_without_send_authority(api):
    client,dev,now,sent,host,ai=api;capture=scan(client);before=deepcopy(now)
    question=dict(message='Choose the musical scope.',questions=[dict(id='scope',text='Use only the existing effects?',suggestions=[])])
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=None,clarification=question))
    response=client.post('/api/axefx3/existing/plan',json=body(capture)).json()
    assert response['needs_clarification'] and not host._afx3_existing_reviews.pending
    ai.side_effect=lambda *a,**kw:kw['validate'](design())
    answer=client.post('/api/axefx3/existing/plan',json={**body(capture),'dialogue_token':response['dialogue_token'],'answers':[dict(id='scope',text='Yes, preserve the existing effects.')]})
    assert answer.status_code==200,answer.text
    assert 'preserve the existing effects' in ai.call_args.args[0] and now==before


def test_unanalysed_link_and_transport_failure_do_not_create_a_review(api):
    client,dev,now,sent,host,ai=api;capture=scan(client);before=deepcopy(now)
    response=client.post('/api/axefx3/existing/plan',json={**body(capture),'prompt':'Match https://youtu.be/example'})
    assert response.status_code==409;ai.assert_not_called()
    ai.side_effect=RuntimeError('Backend unavailable')
    assert client.post('/api/axefx3/existing/plan',json=body(capture)).status_code==409
    assert ai.call_count==1 and not host._afx3_existing_reviews.pending and now==before
