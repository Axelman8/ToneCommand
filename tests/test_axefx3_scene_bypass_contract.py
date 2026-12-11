"""A per-scene bypass is not an active sound requirement or a removed block."""
from copy import deepcopy
from unittest.mock import Mock
import pytest
from devices.axefx3 import scene_contract as contract
from tests.test_axefx3_scene_contract import brief


@pytest.mark.parametrize('text',[
    'Scene 1 uses Wah. Scene 2 Wah must remain bypassed regardless of pedal movement.',
    'Scene 1 Wah on; Scene 2 Wah off.',
    'Sc\u00e8ne 1 heeft wah. Sc\u00e8ne 2: wah blijft uit.',
    'Szene 1 Wah an. Szene 2 Wah bleibt ausgeschaltet.',
    'Scene 1 on. Scene 2: bypass the Wah.',
    'Scene 1 on. Scene 2 uses the base of scene 1 but Wah stays bypassed.',
])
def test_clear_user_bypass_rejects_an_active_requirement_without_editing_it(text):
    raw=brief();raw['scenes'][1]['required_features']=['wah'];before=deepcopy(raw)
    assert contract.explicit_scene_bypasses(text)=={2:{'wah','wah_controller'}}
    with pytest.raises(ValueError,match='Scene 2 explicitly bypasses wah'):contract.validate(raw,4,text)
    assert raw==before
    raw['scenes'][1]['required_features']=[]
    assert contract.validate(raw,4,text)==raw


@pytest.mark.parametrize('text',[
    'Scene 2 Wah must not be bypassed.', 'Scene 2 do not bypass the Wah.',
    'Scene 2 Wah controller is off; keep its filter active.',
    'Scene 2 no new Wah controller binding.', 'Scene 2 no Wah model reset.',
    'Scene 2 turn off the Wah controller; keep its filter active.',
    'Scene 2 Wah on while delay is off.',
    'Wah off in the second part, without explicit numbered scene sections.',
    'Scene 1 and 2: Wah off.',
])
def test_no_guessed_wah_bypass_for_negation_controller_modes_or_unclear_scope(text):
    assert 'wah' not in contract.explicit_scene_bypasses(text).get(2,set())


@pytest.mark.parametrize(('effect','features'),[
    ('Volume',{'volume','volume_controller'}),('Pitch',{'pitch'}),
    ('Chorus',{'chorus'}),('Delay',{'delay'}),('Reverb',{'reverb'}),
    ('Compressor',{'compressor'}),('GEQ',{'graphic_eq'}),('PEQ',{'parametric_eq'}),
])
def test_other_explicit_effect_states_stay_scene_local(effect,features):
    assert contract.explicit_scene_bypasses(f'Scene 1 {effect} on. Scene 2 {effect} off.')=={2:features}


def test_controller_binding_does_not_make_wah_active_in_every_scene():
    raw=brief();raw['scenes'][0]['required_features']=['wah','wah_controller']
    text='Scene 1 has Wah and its controller. Scene 2 Wah must remain bypassed. The block and binding stay in the chain.'
    assert contract.validate(raw,4,text)==raw


@pytest.mark.parametrize('revision',[
    'Scene 2 Wah should be active.', 'Scene 2 enable the Wah.',
    'Scene 2 do not bypass the Wah.', 'Scene 2 Wah must not be bypassed.',
    'Sc\u00e8ne 2 wah moet aan.', 'Szene 2 Wah bleibt aktiv.',
])
def test_later_explicit_user_choice_can_revise_an_earlier_bypass(revision):
    text='Scene 1 Wah on. Scene 2 Wah off.\n'+revision
    assert contract.explicit_scene_bypasses(text)=={}
    raw=brief();raw['scenes'][1]['required_features']=['wah']
    assert contract.validate(raw,4,text)==raw


def test_bad_brief_is_corrected_before_design_not_silently_relaxed():
    bad=brief();bad['scenes'][1]['required_features']=['wah']
    good=brief();replies=iter([bad,good])
    ask=Mock(side_effect=lambda *a,**kw:kw['validate'](dict(proposal=next(replies),clarification=None)))
    result=contract.prepare(ask,'Scene 1 Wah on. Scene 2 Wah must remain bypassed.',
        '{}',4,dict(history=[]))
    assert result==dict(scene_contract=good) and ask.call_count==2
    assert 'explicitly bypasses' in ask.call_args.args[0]
    assert 'ACTIVE sound requirements' in ask.call_args.kwargs['system']
