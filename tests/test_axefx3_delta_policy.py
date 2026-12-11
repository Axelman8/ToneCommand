"""Parent scopes survive delta inheritance; synthetic data is not native proof."""
from copy import deepcopy
from unittest.mock import Mock
import pytest
from devices.axefx3 import firmware_policy as policy,firmware_identity as identity
from devices.axefx3 import existing_controls,amp_extended,official33_amp_details as details
from tests.test_axefx3_official33_amp_details import quiet,raw_detail
from tests.test_axefx3_official33_build import reg
from tests.test_axefx3_official33_api import workspace
from tests.test_axefx3_existing_state import rig


@pytest.fixture
def facts(monkeypatch):
    before=policy._approved_snapshot()
    assert before
    after=deepcopy(before);after['cache_sha256']=policy._EDGES[identity.RELEASE3302_KEY]['source_sha']
    after['metadata_version']=[33,2]
    monkeypatch.setattr(policy,'metadata_pair',lambda *a,**k:(deepcopy(before),deepcopy(after)))
    policy._cached_report.cache_clear()
    yield before,after
    policy._cached_report.cache_clear()


def test_current_exact_bridge_inherits28_parent_scopes_without_retesting_them(facts):
    result=policy.report(identity.RELEASE3302_KEY,'mk2')
    assert len([n for n in result['inherited'] if n.startswith('amp:')])==28 and not result['test_required']
    assert {'free_grid','nam_installation'}<=set(result['information_required'])
    assert {'controller_bindings','preset_store'}<=set(result['inherited'])
    assert not result['independently_retested_on_current']
    assert not result['permissions_changed'] and not result['hardware_written']


@pytest.mark.parametrize('fault',['metadata_version_mismatch','unknown_build'])
def test_untrusted_or_unknown_transition_never_inherits_writes(facts,monkeypatch,fault):
    before,after=facts;firmware=identity.RELEASE3302_KEY;chassis='mk2'
    if fault=='metadata_version_mismatch':after['metadata_version']=[97,0]
    if fault=='unknown_build':firmware='33.03'
    result=policy.report(firmware,chassis)
    assert not result['inherited'] and not result['boundary_receipt_available']
    assert policy.amp_parent(firmware,chassis,47) is None


def test_missing_editor_caches_do_not_erase_recorded_current_approvals(monkeypatch):
    monkeypatch.setattr(policy,'metadata_pair',lambda *a,**k:(None,None))
    monkeypatch.setattr(policy,'metadata_signature',lambda *a,**k:('all-cache-files-removed',))
    result=policy.report(identity.RELEASE3302_KEY,'mk2')
    assert len(result['inherited'])==102 and result['metadata_source']=='approved_scope_snapshot'
    assert result['delta_coverage']=='approved_scope_only'


def test_mk1_retains_its72_parent_scalars_but_not_mk2_amp_or_memory_scope(facts):
    result=policy.report(identity.RELEASE3302_KEY,'mk1')
    assert len(result['inherited'])==72 and all(n.startswith('numeric:') for n in result['inherited'])
    assert policy.amp_parent(identity.RELEASE3302_KEY,'mk1',47) is None
    assert {'nam_installation','preset_store'}<=set(result['information_required'])


def test_missing_old_cache_uses_the_bundled_approved_snapshot(monkeypatch):
    snapshot=policy._approved_snapshot()
    assert snapshot and snapshot['complete_source'] is False
    from fm9.firmware_comparison import metadata_pair
    before,current=metadata_pair('axefx3',identity.RELEASE3302_KEY,baseline=identity.RELEASE3301_KEY)
    if current is None:
        # A synthetic current cache with the exact approved signatures is
        # enough for this policy test; it is not native firmware evidence.
        current=deepcopy(snapshot);current['cache_sha256']=policy._EDGES[identity.RELEASE3302_KEY]['source_sha'];current['metadata_version']=[33,2]
    monkeypatch.setattr(policy,'metadata_pair',lambda *a,**k:(None,current))
    monkeypatch.setattr(policy,'metadata_signature',lambda *a,**k:('snapshot-fallback',))
    result=policy.report(identity.RELEASE3302_KEY,'mk2')
    assert len(result['inherited'])==102
    assert result['delta_coverage']=='approved_scope_only'
    assert not result['test_required'] and not result['new_options']


def test_unrelated_raw_cache_changes_do_not_revoke_unchanged_approvals(facts):
    before,after=facts;after['cache_sha256']='private-name-or-unrelated-content-changed'
    result=policy.report(identity.RELEASE3302_KEY,'mk2')
    assert len(result['inherited'])==102 and not result['test_required']


def test_changed_amp_parameter_only_queues_that_parameter(facts):
    before,after=facts
    row=next(r for s in after['sections'] if s['section']==10 for r in s['parameters'] if r['parameter_id']==47)
    row['signature']='0'*64
    result=policy.report(identity.RELEASE3302_KEY,'mk2')
    assert result['test_required']==['amp:47']
    assert len(result['inherited'])==101 and policy.amp_parent(identity.RELEASE3302_KEY,'mk2',47) is None
    assert policy.amp_parent(identity.RELEASE3302_KEY,'mk2',77)==identity.RELEASE3301_KEY


def test_changed_basic_parameter_cannot_be_sent_through_either_executor(facts):
    from devices.axefx3.official33_ops import Operation
    before,after=facts
    row=next(r for s in after['sections'] if s['section']==10 for r in s['parameters'] if r['parameter_id']==1)
    row['signature']='0'*64
    now=quiet();now['firmware']=identity.RELEASE3302_KEY
    assert not policy.numeric_allowed(now['firmware'],'mk2',58,1)
    assert policy.numeric_allowed(now['firmware'],'mk2',58,3)
    with pytest.raises(ValueError,match='delta qualification'):Operation('param',58,1,2.).frame(now)
    assert not existing_controls.model_supported(now,58,0,param_id=1)
    with pytest.raises(ValueError,match='before sending'):
        policy.check_numeric_plan(now,[Operation('param',42,12,-18.),Operation('param',58,1,2.)])


def test_inherited_existing_delta_keeps_all_eight_scene_maps(facts,rig):
    from devices.axefx3 import official33_scope,existing_review
    from tests.axefx3_3302_identity import RELEASE3302
    from tests.test_axefx3_existing_edit import design,wire
    dev,now,sent=rig;dev.reg.firmware=identity.RELEASE3302_KEY
    now['firmware']=dev.reg.firmware;now['identity']=list(RELEASE3302)
    dev._request=Mock(return_value=RELEASE3302)
    official33_scope.confirm(dev,dev.reg.firmware,'mk2',True)
    before=deepcopy(now);manager=existing_review.Reviews(clock=lambda:0,pause=lambda _:None)
    scan=manager.scan(dev,expected_preset=323,external_audio_muted=True,target_confirmed=True)
    proposal=manager.prepare(dev,scan['token'],design())
    steps=wire(dev,now,design())
    result=manager.send(dev,proposal['token'],True,True)
    assert result['ok'] and result['sent']==2 and result['scene_maps_verified']==8
    assert steps==[(58,0,1),(58,1,1)] and not result['stored']
    wanted=deepcopy(now)
    for channel in (0,1):wanted['bulk']['58'][channel*142+1]=before['bulk']['58'][channel*142+1]
    assert wanted==before


def test_existing_reverb2_approval_is_retained_without_releasing_other_instances(facts):
    now=quiet();now['firmware']=identity.RELEASE3302_KEY
    now['bulk']['67']=[10 if n%71==0 else 0 for n in range(284)]
    now['status'].append(dict(effect_id=67,channel=0,bypassed=False,channels_supported=4))
    assert existing_controls.model_supported(now,67,0,param_id=1)
    assert existing_controls.model_supported(now,67,0,param_id=14)
    now['bulk']['67'][0]=11
    assert not existing_controls.model_supported(now,67,0,param_id=1)
    assert not policy.numeric_allowed(now['firmware'],'mk2',68,1)


def test_parent_flags_and_pairs_are_preserved_not_cartesian_expanded(facts,monkeypatch):
    now=quiet();now['firmware']=identity.RELEASE3302_KEY
    assert amp_extended.qualified(now,0,param_id=47)
    now['bulk']['58'][0]=14
    assert not amp_extended.qualified(now,0,param_id=47)
    now['bulk']['58'][0]=0;now['variant']='mk1'
    assert not amp_extended.qualified(now,0,param_id=47)
    now['variant']='mk2';monkeypatch.setattr(amp_extended,'RELEASED',False)
    assert not amp_extended.qualified(now,0,param_id=47)


def test_new_builder_and_existing_reference_share_inherited_scope(facts):
    from devices.axefx3 import official33_plan
    registry=reg();registry.firmware=identity.RELEASE3302_KEY
    assert len(details.reference(registry))==28
    plan=official33_plan.compile_design(registry,raw_detail())
    assert plan['amp_details'][0]['param_id']==47
    now=quiet();now['firmware']=registry.firmware
    assert details.checked(now,47,1.1).pid==47
    now['modifiers'][0][8:10]=[58,47]
    with pytest.raises(ValueError):details.checked(now,47,1.1)


def test_registered_state_reports_policy_without_qualifying_controller_or_storage(workspace,facts):
    from devices.axefx3 import official33_scope
    from tests.axefx3_3302_identity import RELEASE3302
    client,dev,now,host,ai=workspace
    dev.reg.firmware=identity.RELEASE3302_KEY
    dev._request=Mock(return_value=RELEASE3302)
    official33_scope.confirm(dev,dev.reg.firmware,'mk2',True)
    result=client.get('/api/axefx3/state')
    assert result.status_code==200
    assert len([n for n in result.json()['firmware_inheritance']['inherited'] if n.startswith('amp:')])==28
    dev.outp.send.assert_not_called();ai.assert_not_called()
