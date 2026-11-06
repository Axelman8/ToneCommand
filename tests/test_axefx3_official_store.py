"""Same-slot permanent Store boundaries with fake ports, never a unit."""
from copy import deepcopy
from types import SimpleNamespace
import threading
from unittest.mock import Mock
import pytest
from fm9.protocol import SlotName
from devices.axefx3 import official_store as store,store_review,protocol
from devices.axefx3.registry import Registry

@pytest.fixture
def rig(monkeypatch):
    monkeypatch.setattr(store,'RELEASED',True)
    reg=Registry('33.01.20261031');reg.hardware_variant='mk2'
    now=dict(firmware=reg.firmware,variant='mk2',preset=[133,'Current edited tone'],scene=4,
        grid=[],bulk={'200':[1],'201':[2]},status=[],modifiers=[[0]*25 for _ in range(32)],
        scenes=[[n,'Scene '+str(n)] for n in range(1,9)])
    dev=SimpleNamespace(reg=reg,_lock=threading.RLock(),_edit_target=None,_injected_ports=True)
    stored=[SlotName(133,'Previous stored tone')];writes=[];clock=[0.]
    dev.slot_name=Mock(side_effect=lambda slot:stored[0])
    def send(message):writes.append(message.bytes());stored[0]=SlotName(133,now['preset'][1])
    dev.outp=SimpleNamespace(send=send)
    monkeypatch.setattr(store.existing_state,'snapshot',lambda _:deepcopy(now))
    surveys=[]
    def survey(*a,**kw):
        surveys.append(kw)
        return dict(state=deepcopy(now),maps=[dict(scene=n,name='S'+str(n)) for n in range(1,9)])
    monkeypatch.setattr(store.existing_state,'survey',survey)
    return SimpleNamespace(dev=dev,now=now,stored=stored,writes=writes,clock=clock,surveys=surveys,
        reviews=store.Reviews(clock=lambda:clock[0],pause=lambda _:None))

def test_exact_captured_frame_and_wrong_slot_types():
    assert store.frame(329)==[int(x,16) for x in 'f0 00 01 74 10 01 26 00 00 00 00 00 49 02 00 00 00 00 00 00 00 79 f7'.split()]
    for value in (True,False,-1,1024,329.,'329',None):
        with pytest.raises(ValueError):store.frame(value)

def test_prepare_only_reads_and_store_needs_both_strict_acknowledgments(rig):
    proposal=rig.reviews.prepare(rig.dev,133)
    assert proposal['readonly'] and proposal['permanent'] and proposal['replaces']=='Previous stored tone'
    assert not rig.writes and not rig.surveys
    for mute,flash in ((False,False),(True,False),(False,True),(1,True),(True,1)):
        with pytest.raises(PermissionError):rig.reviews.send(rig.dev,proposal['token'],mute,flash)
    result=rig.reviews.send(rig.dev,proposal['token'],True,True)
    assert result['stored'] and not result['reloaded'] and result['scene_maps_verified']==8
    assert rig.writes==[store.frame(133)] and len(rig.surveys)==2
    assert rig.now['scene']==4
    with pytest.raises(ValueError):rig.reviews.send(rig.dev,proposal['token'],True,True)
    assert len(rig.writes)==1

@pytest.mark.parametrize('change',['firmware','chassis','expired','state','destination','allowlist','active-edit','uncertain','connection','token'])
def test_stale_or_unsupported_review_never_stores(rig,monkeypatch,change):
    proposal=rig.reviews.prepare(rig.dev,133);dev=rig.dev;token=proposal['token']
    if change=='firmware':dev.reg.firmware='33.02'
    if change=='chassis':dev.reg.hardware_variant='mk1'
    if change=='expired':rig.clock[0]=600
    if change=='state':rig.now['bulk']['200'][0]=77
    if change=='destination':rig.stored[0]=SlotName(133,'Another stored name')
    if change=='allowlist':monkeypatch.setattr(store,'get_store_slots',lambda:set())
    if change=='active-edit':dev._edit_target=133
    if change=='uncertain':dev._official33_uncertain=True
    if change=='connection':dev=SimpleNamespace()
    if change=='token':token='other-token'
    with pytest.raises(ValueError):rig.reviews.send(dev,token,True,True)
    assert not rig.writes

def test_review_expires_during_destination_read_before_actual_output(rig):
    proposal=rig.reviews.prepare(rig.dev,133)
    calls=[0]
    def read(slot):
        calls[0]+=1
        if calls[0]==2:rig.clock[0]=601
        return rig.stored[0]
    rig.dev.slot_name.side_effect=read
    with pytest.raises(ValueError):rig.reviews.send(rig.dev,proposal['token'],True,True)
    assert not rig.writes and rig.dev._official33_uncertain

def test_survey_failure_is_terminal_even_before_store(rig,monkeypatch):
    proposal=rig.reviews.prepare(rig.dev,133)
    def fail(*a,**kw):raise OSError('read after first recall failed')
    monkeypatch.setattr(store.existing_state,'survey',fail)
    with pytest.raises(OSError):rig.reviews.send(rig.dev,proposal['token'],True,True)
    assert rig.dev._official33_uncertain and not rig.writes
    with pytest.raises(ValueError):rig.reviews.prepare(rig.dev,133)

@pytest.mark.parametrize('failure',['send','readback','post-survey'])
def test_uncertain_store_never_retries_or_automatically_restores(rig,monkeypatch,failure):
    proposal=rig.reviews.prepare(rig.dev,133)
    def send(message):
        rig.writes.append(message.bytes())
        if failure=='send':raise OSError('uncertain output')
        if failure!='readback':rig.stored[0]=SlotName(133,rig.now['preset'][1])
    rig.dev.outp.send=send
    if failure=='post-survey':
        def survey(*a,**kw):
            if rig.writes:raise ValueError('post Store map mismatch')
            return dict(state=deepcopy(rig.now),maps=[])
        monkeypatch.setattr(store.existing_state,'survey',survey)
    with pytest.raises((ValueError,OSError)):rig.reviews.send(rig.dev,proposal['token'],True,True)
    assert len(rig.writes)==1 and rig.dev._official33_uncertain
    with pytest.raises(ValueError):rig.reviews.send(rig.dev,proposal['token'],True,True)
    assert len(rig.writes)==1

def test_lost_support_wrong_current_slot_or_allowlist_rejects_prepare(rig,monkeypatch):
    for slot in (True,134,999,1024,-1):
        with pytest.raises(ValueError):rig.reviews.prepare(rig.dev,slot)
    monkeypatch.setattr(store,'RELEASED',False)
    with pytest.raises(ValueError):rig.reviews.prepare(rig.dev,133)
    assert not rig.writes

def test_existing_store_service_dispatches_official_without_legacy_permission(rig):
    service=store_review.Stores();service.official=rig.reviews
    preview=service.prepare(rig.dev,133)
    assert service.pending is None and service.official.pending
    result=service.send(rig.dev,preview['token'],True,True)
    assert result['stored'] and rig.writes==[store.frame(133)]

def test_transient_post_store_read_failure_retries_only_reads(rig,monkeypatch):
    proposal=rig.reviews.prepare(rig.dev,133);missed=[False]
    def read(dev):
        if rig.writes and not missed[0]:missed[0]=True;raise OSError('flash temporarily busy')
        return deepcopy(rig.now)
    monkeypatch.setattr(store.existing_state,'snapshot',read)
    result=rig.reviews.send(rig.dev,proposal['token'],True,True)
    assert result['stored'] and missed[0] and len(rig.writes)==1

def test_registered_store_api_requires_explicit_consent_and_no_other_review(rig,monkeypatch):
    import server
    from fastapi.testclient import TestClient
    monkeypatch.setattr(server,'device_context',lambda:SimpleNamespace(kind='axefx3',adapter=rig.dev))
    monkeypatch.setattr(server,'_plan_revisions',{})
    monkeypatch.setattr(server,'_audition',{'open':False})
    monkeypatch.setattr(server,'_gig_mode',{'on':False})
    for name in ('_afx3_tone_reviews','_controller_reviews','_afx3_existing_reviews','_afx3_official_reviews','_afx3_core_reviews'):
        monkeypatch.setattr(server,name,SimpleNamespace(pending=None),raising=False)
    with TestClient(server.app) as client:
        preview=client.post('/api/axefx3/store/prepare',json={'expected_preset':133})
        assert preview.status_code==200,preview.text
        token=preview.json()['token']
        missing=client.post('/api/axefx3/store',json={'token':token})
        assert missing.status_code==409 and not rig.writes
        body=dict(token=token,external_audio_muted=True,confirm_permanent_write=True)
        sent=client.post('/api/axefx3/store',json=body)
        assert sent.status_code==200 and sent.json()['stored'],sent.text
        assert len(rig.writes)==1
        assert client.post('/api/axefx3/store',json=body).status_code==409
        server._afx3_official_reviews.pending={'token':'unsent-build'}
        assert client.post('/api/axefx3/store/prepare',json={'expected_preset':133}).status_code==423
        assert len(rig.writes)==1
