"""Child Drive boundary, preserving the existing measured parent grammar."""
from copy import deepcopy
import json
import pytest
from devices.axefx3 import official33_drive as drive,official33_plan as plans,official33_build as build
from devices.axefx3 import firmware_identity as identity,effect_capabilities
from tests.test_axefx3_official33_drive import quiet
from tests.test_axefx3_official33_build import reg,design


@pytest.fixture
def child(monkeypatch):
    monkeypatch.setattr(drive,'RELEASED',True);monkeypatch.setattr(drive,'RELEASE3302',True)


def state(channel=0):
    value=quiet(channel=channel);value['firmware']=identity.RELEASE3302_KEY
    return value


@pytest.mark.parametrize('channel',range(4))
@pytest.mark.parametrize('ordinal',(0,1,6,8,15))
def test_parent_model_and_four_controls_keep_their_exact_channel_scope(child,channel,ordinal):
    before=state(channel);op=drive.Model(ordinal);after=deepcopy(before)
    after['bulk']['118'][channel*44]=ordinal
    assert op.frame(before)[6]==9
    drive.expected(before,after,op)
    for pid,value in ((1,2.3),(2,4.1),(4,67.),(3,1.1)):
        scalar=drive.Scalar(pid,value);ctrl=scalar.control(after)
        wanted=deepcopy(after);wanted['bulk']['118'][channel*44+pid]=ctrl.raw(value)
        drive.expected(after,wanted,scalar)
        wanted['bulk']['200'][0]+=1
        with pytest.raises(ValueError):drive.expected(after,wanted,scalar)


@pytest.mark.parametrize('fault',['held','integer_flag','parent_held','parent_integer','mk1','unknown_variant','short_version','unknown_firmware'])
def test_no_catalog_or_inheritance_shortcut_around_exact_qualification(child,monkeypatch,fault):
    value=state();registry=reg();registry.firmware=value['firmware']
    if fault=='held':monkeypatch.setattr(drive,'RELEASE3302',False)
    if fault=='integer_flag':monkeypatch.setattr(drive,'RELEASE3302',1)
    if fault=='parent_held':monkeypatch.setattr(drive,'RELEASED',False)
    if fault=='parent_integer':monkeypatch.setattr(drive,'RELEASED',1)
    if fault=='mk1':value['variant']='mk1';registry.hardware_variant='mk1'
    if fault=='unknown_variant':value['variant']=None;registry.hardware_variant=None
    if fault=='short_version':value['firmware']='33.02';registry.firmware='33.02'
    if fault=='unknown_firmware':value['firmware']='33.03.20261211';registry.firmware=value['firmware']
    assert drive.choices(registry)=={8:'T808 Mod'}
    with pytest.raises(ValueError):drive.Model(0).frame(value)
    with pytest.raises(ValueError):drive.Scalar(1,2.3).frame(value)


def test_parent_remains_qualified_when_child_flag_is_held(monkeypatch):
    monkeypatch.setattr(drive,'RELEASE3302',False)
    assert len(drive.choices(reg()))==5 and drive.Model(0).frame(quiet())


@pytest.mark.parametrize('ordinal',(0,1,6,15))
def test_normal_builder_and_ai_reference_receive_the_same_measured_choices(child,ordinal):
    registry=reg();registry.firmware=identity.RELEASE3302_KEY
    reference=json.loads(plans.reference(registry))
    assert set(reference['drive_model_choices'].values())==set(drive.catalog()[n] for n in drive.MODELS)
    raw=design(2);raw['voices'][0]['drive']['model']=drive.catalog()[ordinal]
    plan=plans.compile_design(registry,raw)
    assert plan['drive_ordinals']==[ordinal,8]
    assert any(op.kind=='drive_model' and op.value==ordinal for op in build.operations(plan,state()))
    assert 'Rat Distortion' in effect_capabilities._profiles(registry,'amp')['drive'][0]


@pytest.mark.parametrize('fault',['active','output','level','modifier','model'])
def test_child_retains_all_quiet_staging_and_ownership_boundaries(child,fault):
    value=state()
    if fault=='active':next(b for b in value['status'] if b['effect_id']==118)['bypassed']=False
    if fault=='output':value['bulk']['42'][12]=0
    if fault=='level':value['bulk']['118'][3]=123
    if fault=='modifier':value['modifiers'][0][8:10]=[118,1]
    if fault=='model':value['bulk']['118'][0]=86
    with pytest.raises(ValueError):drive.Scalar(1,2.3).frame(value)
