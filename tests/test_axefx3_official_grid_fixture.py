"""Fixture contract, not simulated evidence of generic physical grid support."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from devices.axefx3 import official_grid_fixture as fixture, grid_probe, parallel_fixture, protocol

def state():
    return dict(firmware='33.01.20261031',variant='mk2',preset=[329,''],scene=1,
        grid=[],bulk={'200':[1],'201':[2]},status=[],
        modifiers=[[0]*25 for _ in range(32)],scenes=[[n,''] for n in range(1,9)])

@pytest.mark.parametrize('name,old',[('moves',grid_probe.movement_frames()),
    ('horizontal',grid_probe.frames(5)),('diagonal',grid_probe.frames(6))])
def test_exact_captured_sequences(name,old):
    assert tuple(frame for frame,_ in fixture.sequence(name))==tuple(map(tuple,old))
    assert fixture.sequence(name)[-1][1]==('delete',46)

@pytest.mark.parametrize('name',[None,[],True,'arbitrary','send','store'])
def test_no_arbitrary_graph_or_memory_sequence(name):
    with pytest.raises(ValueError):fixture.sequence(name)

@pytest.mark.parametrize('changes',[{'variant':'mk1'},{'firmware':'33.00'},
    {'preset':[328,'']},{'scene':2}])
def test_wrong_identity_or_target_refuses_before_output(monkeypatch,changes):
    now=state();now.update(changes)
    monkeypatch.setattr(fixture.existing_state,'snapshot',lambda dev:deepcopy(now))
    with pytest.raises(ValueError):fixture.Fixture(None,'moves',expected_preset=329,external_audio_muted=True)

@pytest.mark.parametrize('preset,muted',[(True,True),(328,True),(329,False),(329,1)])
def test_explicit_target_and_external_mute(preset,muted):
    with pytest.raises(ValueError):fixture.Fixture(None,'moves',expected_preset=preset,external_audio_muted=muted)

def test_select_must_preserve_every_unrelated_word():
    before=state();after=deepcopy(before);after['bulk']['200'][0]=99
    with pytest.raises(ValueError):fixture.verify(before,after,('select',))

def test_failed_send_is_terminal_and_is_never_retried(monkeypatch):
    before=state();calls=[]
    monkeypatch.setattr(fixture.existing_state,'snapshot',lambda dev:deepcopy(before))
    monkeypatch.setattr(fixture.existing_state,'survey',lambda *a,**kw:dict(state=deepcopy(before),maps=[]))
    def send(message):calls.append(message);raise OSError('uncertain output')
    dev=SimpleNamespace(outp=SimpleNamespace(send=send),guard=SimpleNamespace(check=lambda fn:None))
    run=fixture.Fixture(dev,'moves',expected_preset=329,external_audio_muted=True)
    with pytest.raises(OSError):run.advance()
    assert run.uncertain and run.index==1 and len(calls)==1
    with pytest.raises(ValueError):run.advance()
    assert len(calls)==1
    with pytest.raises(ValueError):fixture.Fixture(dev,'moves',expected_preset=329,external_audio_muted=True)

def test_insert_and_delete_preserve_all_original_data():
    original=state();added=deepcopy(original)
    added['bulk']['46']=[7,8];added['status']=[dict(effect_id=46,channel=0,channels_supported=4)]
    added['grid']=[dict(row=4,col=0,effect_id=46,is_shunt=False,cable_in_mask=0)]
    fixture.verify(original,added,('insert',46,5,1))
    fixture.verify(added,original,('delete',46))

def test_frame_constructor_and_external_write_permissions_are_not_changed():
    # The older Beta fixture remains pinned to its original target/profile.
    dev=SimpleNamespace(reg=SimpleNamespace(firmware='33.01.20261031'),
        _edit_target=329,_grid_probe_permit=tuple(grid_probe.frames()[0]))
    assert not grid_probe.allowed(dev,grid_probe.frames()[0])


def test_parallel_sequence_reuses_only_the_ordered_captured_reference():
    seq=fixture.sequence('parallel')
    old=parallel_fixture.steps()
    assert len(seq)==24
    assert [frame for frame,_ in seq]==[tuple(frame) for frame,_,_ in old]
    assert sum(action[0]=='shunt_insert' for _,action in seq)==2
    assert sum(action[0]=='shunt_delete' for _,action in seq)==2
    assert sum(action[0]=='edge_cell' for _,action in seq)==8
    assert seq[-1][1]==('shunt_delete',6,2)


def test_parallel_operations_preserve_all_opaque_state():
    def observed(cells):
        result=state()
        for (row,col),(eid,shunt,mask) in sorted(cells.items()):
            result['grid'].append(dict(row=row-1,col=col-1,effect_id=eid,is_shunt=shunt,cable_in_mask=mask))
            if not shunt:
                result['bulk'][str(eid)]=[eid,3,4]
                result['status'].append(dict(effect_id=eid,channel=0,channels_supported=4))
        result['status'].sort(key=lambda b:b['effect_id'])
        return result
    for (_,action),(_,before,after) in zip(fixture.sequence('parallel'),parallel_fixture.steps(),strict=True):
        fixture.verify(observed(before),observed(after),action)
        corrupted=observed(after);corrupted['bulk']['200'][0]=88
        with pytest.raises(ValueError):fixture.verify(observed(before),corrupted,action)


def test_shunt_cannot_replace_an_existing_cell_or_delete_a_live_cable():
    before=state()
    before['grid']=[dict(row=5,col=0,effect_id=None,is_shunt=True,cable_in_mask=32)]
    with pytest.raises(ValueError):fixture.verify(before,before,('shunt_insert',6,1))
    with pytest.raises(ValueError):fixture.verify(before,state(),('shunt_delete',6,1))


def test_edge_edit_cannot_change_the_other_parallel_destination():
    before=state()
    before['grid']=[dict(row=4,col=1,effect_id=118,is_shunt=False,cable_in_mask=32),
        dict(row=5,col=1,effect_id=None,is_shunt=True,cable_in_mask=64)]
    after=deepcopy(before)
    after['grid'][0]['cable_in_mask']=96
    after['grid'][1]['cable_in_mask']=96
    with pytest.raises(ValueError):fixture.verify(before,after,('edge_cell',5,2,96))


@pytest.mark.parametrize('corrupt_index',[None,9,12,23])
def test_complete_parallel_fixture_and_terminal_preservation_failures(monkeypatch,corrupt_index):
    baseline=state();current=deepcopy(baseline);calls=[]
    old=parallel_fixture.steps()
    def send(message):
        index=len(calls);calls.append(message.bytes())
        current['grid']=[dict(row=r-1,col=c-1,effect_id=eid,is_shunt=shunt,cable_in_mask=mask)
            for (r,c),(eid,shunt,mask) in sorted(old[index][2].items())]
        ids=sorted(c['effect_id'] for c in current['grid'] if not c['is_shunt'])
        current['bulk']={'200':[1],'201':[2],**{str(eid):[eid] for eid in ids}}
        current['status']=[dict(effect_id=eid,channel=0,channels_supported=4) for eid in ids]
        if index==corrupt_index:current['bulk']['200'][0]=999
    monkeypatch.setattr(fixture.existing_state,'snapshot',lambda dev:deepcopy(current))
    monkeypatch.setattr(fixture.existing_state,'survey',lambda *a,**kw:dict(state=deepcopy(current),maps=[dict(scene=n) for n in range(1,9)]))
    dev=SimpleNamespace(outp=SimpleNamespace(send=send),guard=SimpleNamespace(check=lambda fn:None))
    run=fixture.Fixture(dev,'parallel',expected_preset=329,external_audio_muted=True,pause=lambda _:None)
    if corrupt_index is None:
        while not run.complete:run.advance()
        assert current==baseline and run.index==24
        assert calls==[frame for frame,_,_ in old]
    else:
        for _ in range(corrupt_index):run.advance()
        with pytest.raises(ValueError):run.advance()
        assert run.uncertain and dev._official33_uncertain
        with pytest.raises(ValueError):run.advance()
        assert len(calls)==corrupt_index+1


@pytest.mark.parametrize('subcommand',[9,0x26,0x28,0x3a,0x52])
def test_tampered_operation_list_cannot_send_non_grid_commands(monkeypatch,subcommand):
    before=state();calls=[]
    monkeypatch.setattr(fixture.existing_state,'snapshot',lambda dev:deepcopy(before))
    monkeypatch.setattr(fixture.existing_state,'survey',lambda *a,**kw:dict(state=deepcopy(before),maps=[]))
    dev=SimpleNamespace(outp=SimpleNamespace(send=calls.append),guard=SimpleNamespace(check=lambda fn:None))
    run=fixture.Fixture(dev,'moves',expected_preset=329,external_audio_muted=True)
    run.operations=((tuple(protocol.envelope(1,[subcommand,0]+[0]*13)),('select',)),)
    with pytest.raises(ValueError):run.advance()
    assert not calls and run.uncertain
