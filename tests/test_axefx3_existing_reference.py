"""Synthetic existing structures only; no factory preset payload or live MIDI."""
from types import SimpleNamespace
import pytest
from devices.axefx3 import existing_reference,official33_quality
from tests.test_axefx3_official33_build import reg
from tests.test_axefx3_official33_api import workspace


def context():
    def cell(row,col,eid,mask):
        from fm9.protocol import GridCell
        return GridCell(row=row,col=col,effect_id=eid,is_shunt=False,cable_in_mask=mask)
    ids=(37,58,62,70,71,66,67,42)
    return dict(preset=[323,'Reference'],scene=1,
        blocks=[SimpleNamespace(effect_id=e,channel=0,bypassed=e in (70,66),channels_supported=4) for e in ids],
        bulk={e:[0]*8 for e in ids},modifiers=[dict(active=True)],
        grid=[cell(3,0,37,0),cell(3,1,58,16),cell(3,2,62,16),
            cell(2,3,70,16),cell(3,3,71,16),cell(3,4,66,24),cell(4,4,67,16),cell(3,5,42,48)])


def test_parallel_reference_has_real_edges_not_flattened_serial_assumptions():
    result=existing_reference.describe(context(),reg())
    assert [4,3] in result['split_points'] and [4,5] in result['merge_points']
    assert result['delay_instances']==result['reverb_instances']==2
    assert not result['has_chorus'] and result['custom_modifier_count']==1
    assert not result['unresolved_edges']
    assert result['read_only'] and result['current_scene_only']
    assert not result['hardware_permission'] and not result['listening_verified']


def test_unresolved_wire_is_reported_not_invented_or_repaired():
    state=context();state['grid']=state['grid'][1:]
    assert existing_reference.describe(state,reg())['unresolved_edges']


def test_duplicate_grid_positions_are_not_a_valid_reference():
    state=context();state['grid'].append(state['grid'][0])
    with pytest.raises(ValueError):existing_reference.describe(state,reg())


def test_official_readonly_fallback_describes_existing_chain_without_write(workspace,monkeypatch):
    client,dev,now,host,ai=workspace
    from devices.axefx3 import tone_ui
    monkeypatch.setattr(tone_ui.official33_build,'snapshot',lambda _:(_ for _ in ()).throw(ValueError('Existing chain outside builder')))
    monkeypatch.setattr(tone_ui.navigation,'snapshot',lambda _:dict(**context(),scene_names=[[i,'Scene'] for i in range(1,9)]))
    response=client.get('/api/axefx3/state')
    assert response.status_code==200,response.text
    result=response.json()
    assert result['connected'] and result['existing_reference']['read_only']
    assert result['route']==[] and result['route_problem']=='Existing chain outside builder'
    ai.assert_not_called();dev.outp.send.assert_not_called()


def test_shared_musical_context_does_not_confuse_parallel_wet_and_serial_mix():
    facts,text=official33_quality.rules()
    assert '100 percent mix on a parallel branch' in text
    assert 'not a scalar tweak' in text
    assert not facts['hardware_permission']
