"""Observed existing-preset structure, never write permission or acoustic proof.

The existing navigation reader supplies complete block broadcasts and grid.
Opaque/unmeasured blocks remain opaque, not coerced into the fixed builder.
No preset data is persisted, uploaded or treated as a transferable recipe.
"""
from dataclasses import asdict


def describe(state,reg):
    cells=[asdict(c) for c in state['grid']]
    positions={(c['row'],c['col']):c for c in cells}
    if len(positions)!=len(cells) or any(c['row'] not in range(6) or c['col'] not in range(14)
                                      or type(c['cable_in_mask']) is not int
                                      or not 0<=c['cable_in_mask']<=126 or c['cable_in_mask']&1 for c in cells):
        raise ValueError('Existing reference has malformed grid coordinates')
    edges=[];unresolved=[]
    for cell in cells:
        for row in range(6):
            if not cell['cable_in_mask']&(1<<(row+1)):continue
            source=positions.get((row,cell['col']-1))
            if source is None:
                unresolved.append(dict(row=cell['row']+1,column=cell['col']+1,source_row=row+1))
            else:
                edges.append(dict(source=[row+1,cell['col']],target=[cell['row']+1,cell['col']+1]))
    blocks=[]
    for b in state['blocks']:
        if b.effect_id in (200,201):continue
        family=reg.family_of_effect_id(b.effect_id)
        blocks.append(dict(effect_id=b.effect_id,family=family[0] if family else 'UNKNOWN',
            instance=family[1] if family else None,channel='ABCD'[b.channel] if b.channel in range(4) else '?',
            bypassed_in_current_scene=b.bypassed,
            words_read=len(state['bulk'].get(b.effect_id,[]))))
    incoming={};outgoing={}
    for edge in edges:
        target=tuple(edge['target']);source=tuple(edge['source'])
        incoming[target]=incoming.get(target,0)+1;outgoing[source]=outgoing.get(source,0)+1
    families={b['family'] for b in blocks}
    return dict(preset=state['preset'][0],name=state['preset'][1],scene=state['scene'],
        blocks=blocks,cells=[dict(row=c['row']+1,column=c['col']+1,effect_id=c['effect_id'],
            shunt=c['is_shunt']) for c in cells],edges=edges,unresolved_edges=unresolved,
        split_points=[list(p) for p,n in outgoing.items() if n>1],
        merge_points=[list(p) for p,n in incoming.items() if n>1],
        custom_modifier_count=sum(bool(m['active']) for m in state['modifiers']),
        has_chorus='CHORUS' in families,reverb_instances=sum(b['family']=='REVERB' for b in blocks),
        delay_instances=sum(b['family']=='DELAY' for b in blocks),
        current_scene_only=True,read_only=True,hardware_permission=False,listening_verified=False,
        notice='Observed structure, not a listening test or permission to edit. Current bypass/channel readings do not prove other scenes. Preserve parallel wet paths, mixer levels, models and modifiers; never flatten this reference to fit a builder.')
