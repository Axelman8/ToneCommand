"""Delta-only qualification reuse is product-scoped and grants no raw I/O."""
from copy import deepcopy
import pytest
from fm9.firmware_policy import Feature,advance,carry_forward


def metadata():
    return dict(sections=[dict(section=10,public_models={'0':'Amp'},parameters=[
        dict(parameter_id=0,kind='enum',enum_count=1),
        dict(parameter_id=1,kind='numeric',metadata_minimum=0,metadata_maximum=10)])])


def feature(**extra):
    return Feature('amp',True,records=((10,1),),models=(10,),contracts=('wire',),**extra)


@pytest.mark.parametrize('device',['axefx3','fm9','fm3'])
def test_unchanged_approved_scope_reuses_tests_for_each_product(device):
    before=metadata();after=deepcopy(before)
    result=advance(device,'parent','next',before,after,[feature()],contracts={'wire':True})
    assert result['inherited']==['amp'] and not result['test_required']
    assert not result['information_required'] and not result['delta_test_targets']
    assert result['features'][0]['repeat_hardware_tests'] is False
    assert not result['hardware_written'] and not result['permissions_changed']
    result['features'][0]['unknown'].append('Caller mutation')
    assert before==after==metadata()


def test_changed_parameter_requires_only_its_dependents_and_not_other_effects():
    before=metadata();after=deepcopy(before)
    after['sections'][0]['parameters'][1]['metadata_maximum']=20
    features=[feature(),Feature('route',True,contracts=('grid',)),
        Feature('amp_scene',True,requires=('amp',))]
    result=advance('axefx3','old','new',before,after,features,contracts={'wire':True,'grid':True})
    assert result['inherited']==['route'] and result['test_required']==['amp','amp_scene']
    assert result['delta_test_targets']==[dict(section=10,parameter_id=1,change='changed')]


def test_new_option_is_queued_but_never_inherits_a_parent_approval():
    before=metadata();after=deepcopy(before)
    after['sections'][0]['parameters'].append(dict(parameter_id=2,kind='numeric'))
    new=Feature('new_fx',False,records=((10,2),))
    result=advance('axefx3','old','new',before,after,[feature(),new],contracts={'wire':True})
    assert result['inherited']==['amp'] and result['implementation_required']==['new_fx']
    assert result['new_options']==[dict(section=10,parameter_id=2,change='added')]


def test_appending_a_new_model_does_not_invalidate_existing_model_scopes():
    before=metadata();after=metadata();after['sections'][0]['public_models']['1']='Added model'
    parent=Feature('existing_model0',True,model_entries=((10,0),))
    added=Feature('new_model1',False,model_entries=((10,1),))
    result=advance('axefx3','old','new',before,after,[parent,added])
    assert result['inherited']==['existing_model0'] and not result['test_required']
    assert result['implementation_required']==['new_model1'] and result['changed_model_sections']==[10]
    after['sections'][0]['public_models']['0']='Renamed model'
    result=advance('axefx3','old','new',before,after,[parent])
    assert result['test_required']==['existing_model0']


@pytest.mark.parametrize('fault',['missing_old','missing_new','missing_contract','missing_models','no_dependencies'])
def test_unknown_is_not_unchanged_or_a_demand_to_repeat_all_tests(fault):
    before=metadata();after=metadata();contracts={'wire':True};f=feature()
    if fault=='missing_old':before=None
    if fault=='missing_new':after=None
    if fault=='missing_contract':contracts={}
    if fault=='missing_models':before['sections'][0]['public_models']=None
    if fault=='no_dependencies':f=Feature('amp',True)
    result=advance('axefx3','old','new',before,after,[f],contracts=contracts)
    assert result['information_required']==['amp'] and not result['test_required']
    assert not result['inherited']


@pytest.mark.parametrize('fault',['model_rename','model_removed','parameter_removed','wire_changed'])
def test_contract_or_model_changes_are_transitive_test_dependencies(fault):
    before=metadata();after=metadata();contracts={'wire':True}
    if fault=='model_rename':after['sections'][0]['public_models']['0']='New model'
    if fault=='model_removed':after['sections'][0]['public_models']={}
    if fault=='parameter_removed':after['sections'][0]['parameters'].pop()
    if fault=='wire_changed':contracts['wire']=False
    result=advance('axefx3','old','new',before,after,[feature()],contracts=contracts)
    assert result['test_required']==['amp'] and not result['inherited']


@pytest.mark.parametrize('features',[
    [feature(),feature()], [Feature('amp',True,requires=('absent',))],
    [Feature('a',True,requires=('b',)),Feature('b',True,requires=('a',))],
    [Feature('a',1)], [Feature('a',True,records=((10,True),))],
    [Feature('a',True,models=(True,))], [Feature('a',True,contracts=(1,))],
])
def test_ambiguous_malformed_or_cyclic_graph_is_rejected(features):
    with pytest.raises(ValueError):advance('axefx3','old','new',metadata(),metadata(),features)


def test_no_mutable_or_implicit_contract_approval():
    with pytest.raises(ValueError):advance('axefx3','old','new',metadata(),metadata(),[feature()],contracts={'wire':1})
    with pytest.raises(ValueError):advance('unknown','old','new',metadata(),metadata(),[feature()])
    before=metadata();before['sections'].append(deepcopy(before['sections'][0]))
    with pytest.raises(ValueError):advance('axefx3','old','new',before,metadata(),[feature()])


def test_next_version_starts_from_last_child_not_an_outdated_baseline():
    original=metadata();child=metadata();child['sections'][0]['parameters'][1]['metadata_maximum']=20
    features=[feature(),Feature('unaffected',True,contracts=('grid',))]
    first=advance('axefx3','v1','v2',original,child,features,contracts={'wire':True,'grid':True})
    assert first['test_required']==['amp'] and first['inherited']==['unaffected']
    unqualified=carry_forward(features,first)
    next_result=advance('axefx3','v2','v3',child,child,unqualified,contracts={'wire':True,'grid':True})
    assert next_result['implementation_required']==['amp'] and next_result['inherited']==['unaffected']
    qualified=carry_forward(features,first,qualified_changes=['amp'])
    final=advance('axefx3','v2','v3',child,child,qualified,contracts={'wire':True,'grid':True})
    assert final['inherited']==['amp','unaffected'] and not final['test_required']


def test_unknown_contract_cannot_be_promoted_by_a_qualification_name():
    features=[feature()];result=advance('axefx3','old','new',metadata(),metadata(),features)
    with pytest.raises(ValueError):carry_forward(features,result,qualified_changes=['amp'])
