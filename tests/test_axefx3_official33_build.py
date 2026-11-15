"""Offline official route contracts. These tests do not certify hardware."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
import threading

import pytest
from devices.axefx3 import official33_build as build,official33_controls as controls
from devices.axefx3 import official33_plan as plans,official33_ops as ops,firmware_identity,profile,cab_metadata
from devices.axefx3.registry import Registry,SUPPORTED_FIRMWARE
from devices.axefx3 import protocol as wire


def reg(variant='mk2'):
    value=Registry(firmware_identity.RELEASE3301_KEY);profile.apply(value,variant);return value


def design(count=8):
    voices=[]
    for n in range(min(count,4)):
        voices.append(dict(amp_model='Brit 800 2204 High',cab=dict(bank=1,slot=516),
            amp=dict(gain=4.+n,bass=4.,mid=6.,treble=5.,master=5.,depth=2.,presence=4.,level=-18.),
            **deepcopy(build.DEFAULTS)))
    return dict(name='Official Test',summary='A bounded interpretation, not an exact recording match.',
        voices=voices,scenes=[dict(name=f'Scene {n+1}',voice=n%len(voices),
            effects=['delay','chorus','reverb'] if n%2 else ['drive'],intent=f'Tone target {n+1}') for n in range(count)],controllers=[])


def state(empty=False):
    ids=[] if empty else list(controls.NODES)
    bulk={str(e):[0]*(4*controls.STRIDES[e]) for e in ids}
    if not empty:
        for eid,(pid,value,_) in controls.MODELS.items():
            for ch in range(4):bulk[str(eid)][ch*controls.STRIDES[eid]+pid]=value
        for ch in range(4):bulk['58'][ch*142]=14;bulk['58'][ch*142+21]=40631
        bulk['42'][12]=40631
    bulk.update({'200':[0]*1525,'201':[0]*350})
    return dict(identity=[],firmware=firmware_identity.RELEASE3301_KEY,variant='mk2',
        preset=[329,'<EMPTY>'],scene=1,scenes=[[n,''] for n in range(1,9)],
        grid=[] if empty else controls.grid(True),modifiers=[[0]*25 for _ in range(32)],bulk=bulk,
        status=[dict(effect_id=e,channel=0,bypassed=e in controls.BYPASS,channels_supported=4) for e in ids]
            +[dict(effect_id=e,channel=0,bypassed=False,channels_supported=1) for e in (200,201)])


def test_official_profile_does_not_alias_or_enable_legacy_adapter(monkeypatch):
    r=reg();assert r.firmware not in SUPPORTED_FIRMWARE and not r.params
    monkeypatch.setattr(controls,'RELEASED',False)
    assert not build.supported(SimpleNamespace(reg=r))
    assert plans.compile_design(r,design())['scenes']==[f'Scene {n}' for n in range(1,9)]
    monkeypatch.setattr(controls,'RELEASED',True)
    assert build.supported(SimpleNamespace(reg=r))
    other=Registry(firmware_identity.RELEASE3300_KEY);profile.apply(other,'mk2')
    assert not build.supported(SimpleNamespace(reg=other))


@pytest.mark.parametrize('count',range(1,9))
def test_all_scene_counts_have_one_shared_channel_grammar(count):
    first=plans.compile_design(reg(),design(count));second=plans.compile_design(reg('mk1'),design(count))
    assert first==second and len(first['scenes'])==count
    assert len(first['design']['voices'])==min(count,4)
    assert first['scene_intent']['goals'][0]['target']=='Tone target 1'
    sequence=build.operations(first,state(True))
    assert [op.eid for op in sequence if op.kind=='insert']==[42,*controls.NODES[:-1]]
    assert [op.eid for op in sequence if op.kind=='edge']==list(reversed(controls.NODES[1:]))
    assert [op.value for op in sequence if op.kind=='verify']==list(range(1,count+1))
    assert all(op.kind not in ('delete','store','nam','global') for op in sequence)


def test_staging_precedes_models_scenes_and_last_input_connection():
    seq=build.operations(plans.compile_design(reg(),design()),state(True))
    first_model=next(i for i,o in enumerate(seq) if o.kind=='model')
    assert sum(o.eid==58 and o.kind=='param' and o.pid==21 and o.value==-18 for o in seq[:first_model])>=4
    assert seq[:4]==(ops.Operation('select',42),ops.Operation('insert',42),ops.Operation('channel',42,value=0),ops.Operation('param',42,12,-18.))
    assert max(i for i,o in enumerate(seq[:-1]) if o.kind=='param')<next(i for i,o in enumerate(seq) if o.kind=='scene')
    assert seq[-1]==ops.Operation('param',42,12,-6.)
    assert max(i for i,o in enumerate(seq) if o.kind=='verify')<len(seq)-1
    assert [o for o in seq if o.kind=='edge'][-1].eid==94


def test_exact_unconnected_layout_requires_new_full_review_and_late_edges():
    partial = state()
    partial['grid'] = controls.grid(False)
    build.prepare_base(partial)
    sequence = build.operations(plans.compile_design(reg(), design()), partial)
    assert not any(op.kind in ('select', 'insert', 'delete', 'store') for op in sequence)
    edges = [i for i, op in enumerate(sequence) if op.kind == 'edge']
    assert [sequence[i].eid for i in edges] == list(reversed(controls.NODES[1:]))
    assert max(i for i, op in enumerate(sequence[:-1]) if op.kind == 'param') < min(edges)
    assert max(edges) < next(i for i, op in enumerate(sequence) if op.kind == 'verify')
    assert sequence[-1] == ops.Operation('param', 42, 12, -6.)


@pytest.mark.parametrize('change', ['cable', 'missing', 'wrong_column'])
def test_unconnected_layout_extension_does_not_admit_arbitrary_partial_routes(change):
    partial = state()
    partial['grid'] = controls.grid(False)
    if change == 'cable':
        partial['grid'][1]['cable_in_mask'] = 2
    elif change == 'missing':
        partial['grid'].pop()
    else:
        partial['grid'][1]['col'] = 7
    with pytest.raises(ValueError):
        build.prepare_base(partial)


@pytest.mark.parametrize('count',[1,4,8])
@pytest.mark.parametrize('auto_wah',[False,True])
def test_final_output_policy_is_post_verification_not_an_amp_or_mix_change(count,auto_wah):
    raw=design(count)
    if auto_wah:
        raw['controllers']=[dict(target='wah',source='External 2',auto_engage='Fast Pos')]
        raw['scenes'][0]['effects'].append('wah')
    plan=plans.compile_design(reg(),raw);seq=build.operations(plan,state())
    assert plan['output_level_db']==-6. and plan['output_staging_level_db']==-18.
    assert [op.value for op in seq if op.kind=='param' and op.eid==42]==[-18.,-6.]
    assert seq[-1]==ops.Operation('param',42,12,-6.)
    assert all(op.kind not in ('model','scene','verify','source','auto','scope') for op in seq[-1:])
    assert seq[-2].kind=='scene' and seq[-2].value==1
    assert plans.reference(reg()).find('"output_level_db": -6.0')>=0
    assert plan['design']==raw


def test_final_output_exact_wire_domain_readback_and_no_other_parameter_change():
    control=controls.control(42,12)
    assert control.frame(-6.)==wire.param_frame(42,12,-6.,opcode=9)
    assert control.raw(-6.)==48495
    before=state();after=deepcopy(before);after['bulk']['42'][12]=control.raw(-6.)
    op=ops.Operation('param',42,12,-6.)
    build.expected(before,after,op)
    assert not build.skip(before,op) and build.skip(after,op)
    after['bulk']['58'][1]+=1
    with pytest.raises(ValueError):build.expected(before,after,op)
    for value in (-5.9,0.,6.):
        with pytest.raises(ValueError):control.frame(value)
    build.verify_display(SimpleNamespace(read_display_text=lambda *a:'-6.0 dB'),op)
    with pytest.raises(ValueError):build.verify_display(SimpleNamespace(read_display_text=lambda *a:'-18.0 dB'),op)


def test_failed_scene_check_does_not_raise_final_output(monkeypatch):
    class Device:pass
    dev=Device();dev.reg=reg();dev.outp=Mock();dev._lock=threading.RLock();now=state()
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('verify',value=1),ops.Operation('param',42,12,-6.)))
    reviews=build.Reviews(clock=lambda:0,pause=lambda _:None)
    proposed=reviews.prepare(dev,plans.compile_design(dev.reg,design(1)),deepcopy(now))
    result=reviews.send(dev,proposed['token'],True,True)
    assert not result['ok'] and result['sent']==0 and result['skipped']==2
    dev.outp.send.assert_not_called()


@pytest.mark.parametrize('eid,pid,value',[(58,1,True),(58,21,-11),(42,12,0),(70,4,36),(70,17,51),(118,3,4),(46,6,1),(110,15,-1)])
def test_unsafe_or_wrong_scalar_is_rejected_before_transport(eid,pid,value):
    with pytest.raises(ValueError):controls.control(eid,pid).frame(value)


@pytest.mark.parametrize('op',[ops.Operation('store'),ops.Operation('insert',206),ops.Operation('delete',58),
    ops.Operation('edge',37),ops.Operation('channel',42,value=1),ops.Operation('model',58,value=336),
    ops.Operation('cab',62,0,6),ops.Operation('param',200,0,1),ops.Operation('source',94,value=7)])
def test_no_raw_graph_resource_or_global_escape(op):
    with pytest.raises(ValueError):op.frame(state())


@pytest.mark.parametrize('damage',['other_channel','other_block','modifier','name','grid'])
def test_parameter_readback_cannot_hide_another_changed_surface(damage):
    before=state();after=deepcopy(before);op=ops.Operation('param',58,1,5.)
    after['bulk']['58'][1]=32767;build.expected(before,after,op)
    if damage=='other_channel':after['bulk']['58'][143]=32767
    elif damage=='other_block':after['bulk']['70'][4]=12
    elif damage=='modifier':after['modifiers'][2][1]=4
    elif damage=='name':after['scenes'][7][1]='Changed'
    else:after['grid'][3]['cable_in_mask']=4
    with pytest.raises(ValueError):build.expected(before,after,op)


def test_model_resets_only_its_quiet_bypassed_current_channel():
    before=state();next(b for b in before['status'] if b['effect_id']==58)['channel']=2
    after=deepcopy(before);after['bulk']['58'][284]=0;after['bulk']['58'][285]=123
    build.expected(before,after,ops.Operation('model',58,value=0))
    after['bulk']['58'][21]=1
    with pytest.raises(ValueError):build.expected(before,after,ops.Operation('model',58,value=0))


def test_device_allocated_curve_is_compared_never_synthesized_for_transmission():
    before=state();after=deepcopy(before);after['modifiers'][0]=ops.default_modifier(94)
    build.expected(before,after,ops.Operation('allocate',94))
    after['modifiers'][0][21]=0
    with pytest.raises(ValueError):build.expected(before,after,ops.Operation('allocate',94))
    assert ops.Operation('allocate',94).frame(before)[6:-2]==[58,0,94,0,5,0]+[0]*9


@pytest.mark.parametrize('eid,pid,wanted,wrong',[(46,6,0.,1),(46,16,0.,1),(110,16,12,11)])
def test_discrete_raw_values_never_use_one_lsb_numeric_tolerance(eid,pid,wanted,wrong):
    before=state();before['bulk'][str(eid)][pid]=wrong;op=ops.Operation('param',eid,pid,wanted)
    assert not build.skip(before,op)
    with pytest.raises(ValueError):build.expected(before,deepcopy(before),op)


@pytest.mark.parametrize('pid,wanted,wrong',[(0,1,0),(4,515,516),(25,1,0)])
def test_cab_bank_slot_and_mute_ordinals_require_exact_equality(pid,wanted,wrong):
    before=state();before['bulk']['62'][pid]=wrong;op=ops.Operation('cab',62,pid,wanted)
    assert not build.skip(before,op)
    with pytest.raises(ValueError):build.expected(before,deepcopy(before),op)


def test_source_and_auto_preserve_all_other_curve_words_and_volume_has_no_auto():
    before=state();before['modifiers'][0]=ops.default_modifier(94)
    after=deepcopy(before);after['modifiers'][0][0]=13
    build.expected(before,after,ops.Operation('source',94,value=13))
    after['modifiers'][0][17]=1
    with pytest.raises(ValueError):build.expected(before,after,ops.Operation('source',94,value=13))
    before['modifiers'][1]=ops.default_modifier(102)
    with pytest.raises(ValueError):ops.Operation('auto',102,value=6).frame(before)


def test_review_is_single_use_and_ambiguous_send_latches_connection(monkeypatch):
    monkeypatch.setattr(controls,'RELEASED',True);now=state()
    dev=SimpleNamespace(reg=reg(),outp=Mock(),_lock=threading.RLock())
    # WeakSet requires a hashable real instance, not SimpleNamespace.
    class Device:pass
    device=Device();device.__dict__.update(dev.__dict__)
    monkeypatch.setattr(build,'snapshot',lambda _:deepcopy(now))
    monkeypatch.setattr(build,'operations',lambda *a:(ops.Operation('param',58,1,5.),))
    review=build.Reviews(clock=lambda:0,pause=lambda _:None)
    plan=plans.compile_design(device.reg,design(1));proposal=review.prepare(device,plan,deepcopy(now))
    device.outp.send.side_effect=OSError('Scripted uncertainty')
    result=review.send(device,proposal['token'],True,True)
    assert not result['ok'] and device in review.uncertain and review.pending is None
    assert device.outp.send.call_count==1
    with pytest.raises(ValueError):review.send(device,proposal['token'],True,True)
    assert device.outp.send.call_count==1


def test_current_memory_facts_and_name_caches_are_not_beta_aliases():
    first,second=reg('mk1'),reg('mk2')
    assert profile.memory_policy(first.firmware,'mk1')['nam_slots']==128
    assert profile.memory_policy(second.firmware,'mk2')['nam_slots']==256
    assert not profile.memory_policy(first.firmware,'mk1')['user2_cabs']
    old=Registry(firmware_identity.BETA5_KEY);profile.apply(old,'mk2')
    assert cab_metadata.path_for(second)!=cab_metadata.path_for(old)
    second.cab_catalog.names[3,0]='MK2 IR';raw=design(1);raw['voices'][0]['cab']=dict(bank=3,slot=1)
    assert plans.compile_design(second,raw)
    first.cab_catalog.names[3,0]='Stale MK2 IR'
    with pytest.raises(ValueError):plans.compile_design(first,raw)
