"""Shared musical planning and request-first FX3 quality, no native MIDI."""
from copy import deepcopy
import hashlib
import json
from unittest.mock import Mock

import pytest
from devices.axefx3 import (official33_quality as quality,official33_plan as plans,
    official33_controls as controls,official33_build as build,scene_contract,
    effect_capabilities,firmware_identity)
from tests.test_axefx3_official33_build import reg,design,state
from tests.test_axefx3_official33_api import workspace


def brief(count=4):
    return dict(scenes=[dict(scene=n,role=f'Role {n}',target='A purposeful guitar sound',
        reference_scene=None if n==1 else 1,difference='either' if n==1 else 'base_tone',
        reason='Distinct voiced attack, body and sustain',reuse_quote=None,
        required_features=[]) for n in range(1,count+1)])


BODY=dict(prompt='Create four scenes with distinct guitar sounds.',expected_preset=329,
    scenes=4,scene_contract=True)


def sequence(ai,*values):
    replies=iter(values)
    ai.side_effect=lambda *a,**kw:kw['validate'](deepcopy(next(replies)))


def test_rulebook_is_shared_read_fresh_and_never_device_authority(tmp_path,monkeypatch):
    facts,context=quality.rules()
    assert facts['source']=='config/tone_rules.md' and not facts['hardware_permission']
    assert '## 8. CLEAN' in context and '## 23.' in context
    assert context.rfind('FX3 EXECUTION ADAPTATION')>context.find('## 23.')
    assert 'NEVER copy a default Pedal 2' in context and 'Digital Mono delay is NOT' in context
    path=tmp_path/'tone_rules.md';path.write_text('# FM9 tone-building rules\nChanged shared instructions.',encoding='utf-8')
    monkeypatch.setattr(quality,'resource_path',lambda *a:path)
    changed,new_context=quality.rules()
    assert changed['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()!=facts['sha256']
    assert 'Changed shared instructions.' in new_context
    assert not reg().params and controls.OUTPUT_FINAL_DB==-6


def test_missing_rulebook_cannot_silently_fall_back_to_short_instructions(workspace,monkeypatch,tmp_path):
    client,dev,now,host,ai=workspace
    monkeypatch.setattr(quality,'resource_path',lambda *a:tmp_path/'missing.md')
    refused=client.post('/api/axefx3/plan',json=BODY)
    assert refused.status_code==409 and 'musical rules' in refused.text
    ai.assert_not_called();dev.outp.send.assert_not_called()


def test_fm9_role_checker_is_used_without_fake_loudness_or_effect_floors():
    raw=design(1);raw['scenes'][0].update(name='Lead',effects=[])
    p=plans.compile_design(reg(),raw)
    assert p['musical_review']['source']=='fm9/tone_review.py'
    assert any(f['rule']=='16' for f in p['musical_review']['findings'])
    assert not any(f['rule']=='4' for f in p['musical_review']['findings'])
    assert not p['musical_review']['audible_match_verified']


def test_official_capability_facts_do_not_release_other_firmware_or_models(monkeypatch):
    rows={r['key']:r for r in effect_capabilities.reference(reg())['effects']}
    assert all(rows[k]['executable'] for k in ('wah','delay','reverb','chorus','pitch','volume','parametric_eq'))
    assert not any(rows[k]['executable'] for k in ('gate','phaser','send_return','scene_midi','looper'))
    assert 'Digital Mono' in rows['delay']['scope']['models']
    assert not effect_capabilities.executable(reg(),'nam')
    assert not effect_capabilities.executable(reg(),'serial')
    older=reg();older.firmware=firmware_identity.RELEASE3300_KEY
    assert not effect_capabilities.executable(older,'amp')
    monkeypatch.setattr(controls,'RELEASED',False)
    assert not effect_capabilities.executable(reg(),'amp')


@pytest.mark.parametrize('fake',['level','zero_chorus','flat_geq','flat_peq','wet_level','volume','controlled_wah','controlled_pitch'])
def test_frozen_brief_rejects_changes_that_do_not_create_tonal_contrast(fake):
    raw=design(2);raw['voices'][1]=deepcopy(raw['voices'][0])
    raw['scenes'][0]['effects']=[];raw['scenes'][1]['effects']=[]
    a,b=raw['voices']
    if fake=='level':b['amp']['level']=-16.
    elif fake=='zero_chorus':raw['scenes'][1]['effects']=['chorus'];b['chorus']['mix']=0.
    elif fake=='flat_geq':raw['scenes'][1]['effects']=['geq']
    elif fake=='flat_peq':raw['scenes'][1]['effects']=['peq'];b['peq']['frequencies'][0]=100.
    elif fake=='wet_level':
        raw['scenes'][0]['effects']=raw['scenes'][1]['effects']=['delay'];b['delay']['level']=-6.
    elif fake=='volume':raw['scenes'][1]['effects']=['volume'];b['volume']['volume']=9.
    else:
        target='wah' if fake=='controlled_wah' else 'pitch'
        raw['scenes'][0]['effects']=raw['scenes'][1]['effects']=[target]
        b[target]['control']=0. if target=='wah' else 100.
        raw['controllers']=[dict(target=target,source='External 2',auto_engage='Off')]
    with pytest.raises(ValueError,match='identiek|klankkarakter|basisklank'):
        plans.compile_design(reg(),raw,brief(2))


def test_real_preamp_boost_is_a_base_tone_change_not_a_post_output_trim():
    raw=design(2);raw['voices'][1]=deepcopy(raw['voices'][0])
    for s in raw['scenes']:s['effects']=['drive']
    raw['voices'][1]['drive']['level']=2.
    p=plans.compile_design(reg(),raw,brief(2))
    assert p['scene_comparison']['rows'][1]['base_changed']
    assert not p['scene_comparison']['exact_duplicates']


def test_musical_contract_does_not_add_or_relax_native_operations():
    raw=design(4)
    original=plans.compile_design(reg(),raw)
    reviewed=plans.compile_design(reg(),raw,brief())
    assert build.operations(original,state())==build.operations(reviewed,state())
    assert controls.control(58,21).safe_high==-12.
    assert controls.control(42,12).safe_high==-6.
    assert controls.control(70,4).safe_high==35.
    assert reviewed['design']['controllers']==[]


def test_all_ten_supported_effects_can_be_voiced_without_tiny_mix_constraints():
    raw=design(1);voice=raw['voices'][0]
    raw['scenes'][0]['effects']=list(plans.EFFECTS)
    voice['chorus'].update(mix=30.,depth=45.);voice['delay'].update(mix=30.,feedback=30.)
    voice['reverb'].update(mix=25.,time_s=3.);voice['compressor']['level']=0.
    voice['drive'].update(gain=5.,level=2.5);voice['geq']['gains'][4]=3.
    p=plans.compile_design(reg(),raw)
    assert len(p['design']['scenes'][0]['effects'])==10
    seq=build.operations(p,state())
    assert all(o.kind not in ('store','global','nam') for o in seq)
    assert seq[-1].value==-6. and controls.control(70,4).safe_high==35.


def test_unavailable_required_effect_cannot_be_hidden_by_a_good_description():
    contract=brief(1);contract['scenes'][0]['required_features']=['phaser']
    with pytest.raises(ValueError,match='vereist phaser'):
        plans.compile_design(reg(),design(1),contract)


def test_official_gui_capability_and_frozen_brief_precede_concrete_settings(workspace):
    client,dev,now,host,ai=workspace
    assert client.get('/api/axefx3/state').json()['scene_contract_supported']
    sequence(ai,brief(),design(4))
    response=client.post('/api/axefx3/plan',json=BODY)
    assert response.status_code==200,response.text
    p=response.json();assert p['musical_contract']==brief() and p['scene_comparison']['contract']==brief()
    assert ai.call_count==2
    assert all('## 23.' in call.kwargs['system'] for call in ai.call_args_list)
    assert 'FROZEN REQUEST-FIRST MUSICAL BRIEF' in ai.call_args.args[0]
    assert 'amp_models' not in json.loads(ai.call_args_list[0].args[2])
    assert json.loads(ai.call_args.args[2])['scene_contract']==brief()
    dev.outp.send.assert_not_called()


def test_failed_contrast_repairs_once_under_the_same_frozen_intentions(workspace):
    client,dev,now,host,ai=workspace
    bad=design(4);bad['voices'][1]=deepcopy(bad['voices'][0]);bad['scenes'][1]['effects']=bad['scenes'][0]['effects']
    sequence(ai,brief(),bad,design(4))
    response=client.post('/api/axefx3/plan',json=BODY)
    assert response.status_code==200,response.text
    assert ai.call_count==3 and 'DESIGN SELF-CORRECTION' in ai.call_args.args[0]
    assert response.json()['musical_contract']==brief();dev.outp.send.assert_not_called()


def test_brief_question_and_transport_failure_never_create_a_send_ticket(workspace):
    client,dev,now,host,ai=workspace
    question=dict(message='Choose the musical direction.',questions=[dict(id='direction',text='Dry blues or spacious blues?',suggestions=[])])
    sequence(ai,dict(proposal=None,clarification=question))
    answer=client.post('/api/axefx3/plan',json=BODY).json()
    assert answer['needs_clarification'] and 'token' not in answer and ai.call_count==1
    ai.reset_mock();ai.side_effect=RuntimeError('Backend unavailable')
    refused=client.post('/api/axefx3/plan',json=BODY)
    assert refused.status_code==409 and ai.call_count==1;dev.outp.send.assert_not_called()


def test_controller_revision_keeps_the_same_frozen_musical_brief(workspace):
    client,dev,now,host,ai=workspace
    raw=design(4);raw['scenes'][0]['effects'].append('wah')
    sequence(ai,brief(),raw)
    old=client.post('/api/axefx3/plan',json=BODY).json()
    response=client.post('/api/axefx3/plan/controllers',json=dict(token=old['token'],
        choices=[dict(target='wah',source='External 2',auto_engage='Off')]))
    assert response.status_code==200,response.text
    revised=response.json();assert revised['musical_contract']==brief()
    assert revised['design']['voices']==old['design']['voices'] and revised['design']['scenes']==old['design']['scenes']
    assert ai.call_count==2;dev.outp.send.assert_not_called()


def test_changed_shared_rule_source_requires_a_new_review_before_any_send(workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    sequence(ai,design(4));old=client.post('/api/axefx3/plan',json={**BODY,'scene_contract':False}).json()
    facts,context=quality.rules();facts={**facts,'sha256':'0'*64}
    monkeypatch.setattr(quality,'rules',lambda:(facts,context))
    refused=client.post('/api/axefx3/send',json=dict(token=old['token'],external_audio_muted=True,target_confirmed=True))
    assert refused.status_code==409 and 'compiled design changed' in refused.text
    dev.outp.send.assert_not_called()


def test_changed_rulebook_cannot_be_silently_adopted_while_preparing_review(workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    plan=plans.compile_design(dev.reg,design(4),brief())
    facts,context=quality.rules();facts={**facts,'sha256':'0'*64}
    monkeypatch.setattr(quality,'rules',lambda:(facts,context))
    reviews=build.Reviews()
    with pytest.raises(ValueError,match='current catalog'):
        reviews.prepare(dev,plan,now)
    assert reviews.pending is None;dev.outp.send.assert_not_called()


def test_unsupported_targeted_refinement_is_not_silently_changed_to_full_rebuild(workspace):
    client,dev,now,host,ai=workspace
    refused=client.post('/api/axefx3/plan',json={**BODY,'refine_token':'old-refinement-token-123','adjust_scenes':[1]})
    assert refused.status_code==409 and 'refinement' in refused.text
    ai.assert_not_called();dev.outp.send.assert_not_called()
