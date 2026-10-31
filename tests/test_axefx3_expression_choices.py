"""No ports/AI; controller choices cannot leak from one target to another."""
import pytest
from devices.axefx3 import expression_choices as choices,official33_ops as ops
from tests.test_axefx3_official33_build import state


@pytest.mark.parametrize('text,target,expected',[
    ('Wah on External 2, Volume on External 1.','wah',{'External 2'}),
    ('Wah on External 2, Volume on External 1.','volume',{'External 1'}),
    ('Advanced Whammy, full wet, on External 2.','pitch',{'External 2'}),
    ('Wah on External 2.','volume',set()),
    ('Volume and Wah on External 1.','volume',set()),
])
def test_explicit_text_is_scoped_to_its_target(text,target,expected):
    assert choices.text_sources(text,target)==expected


def test_suggestion_in_ai_question_is_not_a_user_choice():
    history=[dict(questions=[dict(id='source',text='Which Volume source: External 1 or External 2?')],answers=[])]
    assert choices.answered_sources(history,'volume')==set()
    history[0]['answers']=[dict(id='source',text='External 2')]
    assert choices.answered_sources(history,'volume')=={'External 2'}
    assert choices.answered_sources(history,'wah')==set()


def test_matching_existing_binding_can_be_preserved_without_new_source_guess():
    now=state();now['modifiers'][0]=ops.default_modifier(102);now['modifiers'][0][0]=12
    design=dict(controllers=[dict(target='volume',source='External 1',auto_engage='Off')])
    choices.validate(design,{},'Keep my existing volume pedal.',now)
    design['controllers'][0]['source']='External 2'
    with pytest.raises(ValueError,match='do not guess'):choices.validate(design,{},'Keep my existing volume pedal.',now)


def test_wah_auto_mode_cannot_be_changed_by_the_ai():
    design=dict(controllers=[dict(target='wah',source='External 2',auto_engage='Fast Pos')])
    with pytest.raises(ValueError,match='Auto Engage'):choices.validate(design,dict(wah='External 2'),'',state(),'Off')


def test_preserve_auto_mode_uses_existing_binding_not_the_ai_default():
    now=state();now['modifiers'][0]=ops.default_modifier(94);now['modifiers'][0][0]=13;now['modifiers'][0][10]=6
    design=dict(controllers=[dict(target='wah',source='External 1',auto_engage='Off')])
    with pytest.raises(ValueError,match='preserved'):choices.validate(design,dict(wah='External 1'),'',now,None)
    design['controllers'][0]['auto_engage']='Fast Pos';choices.validate(design,dict(wah='External 1'),'',now,None)
