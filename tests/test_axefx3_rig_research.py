"""Reviewed evidence and normal request contracts, no provider/network/MIDI."""
from copy import deepcopy
import json

import pytest
from devices.axefx3 import rig_research as research,official33_plan as plans,official33_build as build
from tests.test_axefx3_official33_build import design,reg
from tests.test_axefx3_official33_api import workspace

KEY='metallica-master-of-puppets-1986'


def use():
    return dict(reference_id=KEY,source_ids=['mix-interview','musicradar-interview','dunlop-wah'],
        amp_basis='Use a supported Mark IIC+ model as an integrated live approximation.',
        cabinet_adaptation='Use the supplied Marshall-style cabinet; exact album speakers are uncertain.',
        microphone_adaptation='Generic Dynamic microphone is an adaptation, not proof of an original SM57.',
        effects_adaptation='The requested lead wah and delay are live adaptations, not copied album settings.',
        uncertainties=['Exact recorded clean, timing, mic positions and physical scene loudness are not established.'])


def raw():
    value=design(4);value['research']=use();return value


@pytest.mark.parametrize('prompt',['Metallica Master of Puppets, four scenes','METALLICA: MOP clean and lead',
    'Graag Metallica, Master-of-Puppets, Clean / Intro / Riffing / Lead'])
def test_identified_reference_is_reused_with_provenance_and_no_write_claim(prompt):
    result=research.match(prompt)
    assert result['reference_id']==KEY and len(result['sources'])==4 and len(result['claims'])==7
    assert not result['hardware_permission'] and not result['live_web_research'] and not result['audio_match_verified']
    assert all(c['source_ids'] for c in result['claims'])


@pytest.mark.parametrize('prompt',['Metallica Black Album','MOP for another artist','Original clean blues',
    'Metallically MOP','Metallica MOPish'])
def test_unmatched_requests_do_not_get_invented_artist_research(prompt):
    assert research.match(prompt) is None


def test_compiled_plan_freezes_evidence_but_legacy_design_remains_unchanged():
    old=design(4);plan=plans.compile_design(reg(),old)
    assert plan['design']==old and 'rig_evidence' not in plan
    result=plans.compile_design(reg(),raw())
    assert result['rig_evidence']['adaptation']['amp_basis']==use()['amp_basis']
    assert result['rig_evidence']['catalogue_sha256']==research.catalogue()[0]
    assert result['required_route']==plan['required_route'] and result['amp_ordinals']==plan['amp_ordinals']


@pytest.mark.parametrize('fault',['unknown_reference','unknown_source','duplicate_source','short_explanation','extra'])
def test_ai_cannot_manufacture_provenance(fault):
    value=raw()
    if fault=='unknown_reference':value['research']['reference_id']='invented-recording'
    if fault=='unknown_source':value['research']['source_ids']=['made-up-interview']
    if fault=='duplicate_source':value['research']['source_ids']=['mix-interview']*2
    if fault=='short_explanation':value['research']['amp_basis']='yes'
    if fault=='extra':value['research']['force_write']=True
    with pytest.raises(ValueError):plans.compile_design(reg(),value)


@pytest.mark.parametrize('fault',['url','claim_source','duplicate','envelope','oversize'])
def test_corrupt_source_library_fails_before_planning(monkeypatch,fault):
    value=json.loads(research._read())
    reference=value['references'][KEY]
    if fault=='url':reference['sources'][0]['url']='javascript:doSomething()'
    if fault=='claim_source':reference['claims'][0]['source_ids']=['unknown-interview']
    if fault=='duplicate':reference['sources'].append(reference['sources'][0])
    if fault=='envelope':value.pop('source')
    text=b'x'*100001 if fault=='oversize' else json.dumps(value).encode()
    monkeypatch.setattr(research,'_read',lambda:text)
    with pytest.raises(ValueError):research.catalogue()


def test_normal_typed_request_automatically_supplies_source_library_without_manual_prompt_stuffing(workspace):
    client,dev,now,host,ai=workspace
    def answer(prompt,state,reference,**kwargs):
        facts=json.loads(reference)
        assert facts['rig_reference']['reference_id']==KEY
        assert 'mixonline.com' not in prompt
        assert 'NOT live Internet' in kwargs['system']
        return kwargs['validate'](dict(proposal=raw(),clarification=None))
    ai.side_effect=answer
    reply=client.post('/api/axefx3/plan',json=dict(prompt='Metallica Master of Puppets in four scenes.',expected_preset=329,scenes=4))
    assert reply.status_code==200,reply.text
    assert reply.json()['rig_evidence']['reference_id']==KEY
    dev.outp.send.assert_not_called()


def test_required_reference_cannot_silently_disappear(workspace):
    client,dev,now,host,ai=workspace
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=design(4),clarification=None))
    reply=client.post('/api/axefx3/plan',json=dict(prompt='Metallica MOP in four scenes.',expected_preset=329,scenes=4))
    assert reply.status_code==409 and 'reviewed rig reference' in reply.text
    dev.outp.send.assert_not_called()


def test_unrelated_request_cannot_claim_this_research(workspace):
    client,dev,now,host,ai=workspace
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw(),clarification=None))
    reply=client.post('/api/axefx3/plan',json=dict(prompt='An original clean guitar sound.',expected_preset=329,scenes=4))
    assert reply.status_code==409 and 'do not invent research' in reply.text
    dev.outp.send.assert_not_called()


def test_changed_reference_invalidates_review_and_send_without_any_set(workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    ai.side_effect=lambda *a,**kw:kw['validate'](dict(proposal=raw(),clarification=None))
    original=client.post('/api/axefx3/plan',json=dict(prompt='Metallica MOP in four scenes.',expected_preset=329,scenes=4)).json()
    assert original['rig_evidence']['reference_id']==KEY
    changed=json.loads(research._read());changed['references'][KEY]['claims'][0]['text']+=' Revised source context.'
    with monkeypatch.context() as change:
        change.setattr(research,'_read',lambda:json.dumps(changed).encode())
        with pytest.raises(ValueError,match='Rig evidence changed'):
            host._afx3_official_reviews.prepare(dev,original,deepcopy(now))
    proposal=client.post('/api/axefx3/plan',json=dict(prompt='Metallica MOP in four scenes.',expected_preset=329,scenes=4)).json()
    with monkeypatch.context() as change:
        change.setattr(research,'_read',lambda:json.dumps(changed).encode())
        refused=client.post('/api/axefx3/send',json=dict(token=proposal['token'],external_audio_muted=True,target_confirmed=True))
        assert refused.status_code==409 and 'compiled design changed' in refused.text
    dev.outp.send.assert_not_called()
