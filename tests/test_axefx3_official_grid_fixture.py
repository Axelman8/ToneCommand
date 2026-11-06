"""Fixture contract, not simulated evidence of generic physical grid support."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from devices.axefx3 import official_grid_fixture as fixture, grid_probe, protocol

def state():
    return dict(firmware='33.01.20261031',variant='mk2',preset=[329,''],scene=1,
        grid=[],bulk={'200':[1],'201':[2]},status=[],
        modifiers=[[0]*25 for _ in range(32)],scenes=[[n,''] for n in range(1,9)])

@pytest.mark.parametrize('name,old',[('moves',grid_probe.movement_frames()),
    ('horizontal',grid_probe.frames(5)),('diagonal',grid_probe.frames(6))])
def test_exact_captured_sequences(name,old):
    assert tuple(frame for frame,_ in fixture.sequence(name))==tuple(map(tuple,old))
    assert fixture.sequence(name)[-1][1]==('delete',46)

@pytest.mark.parametrize('name',[None,[],True,'parallel','send','store'])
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
