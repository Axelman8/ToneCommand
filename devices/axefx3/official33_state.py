"""Complete read-only state for the bounded official33.01 route.

Reading a recognized layout is not permission to edit it. Unknown inventory,
identity, incomplete records or concurrent state changes fail explicitly.
"""
from dataclasses import asdict
import json

from . import firmware_identity,protocol,profile,official33_scope
from .official33_controls import NODES,STRIDES


def snapshot(dev):
    identity=dev._request(protocol.envelope(8,[]),lambda d:d if d[4]==8 else None)
    if (firmware_identity.identify(identity)!=dev.reg.firmware
            or not official33_scope.readable(dev.reg.firmware)):
        raise ValueError('Exact observed official firmware identity required; no compatibility guess')
    preset,scene=dev.current_preset(),dev.current_scene()
    if not preset or type(scene) is not int or scene not in range(1,9):
        raise ValueError('Current preset and scene unreadable')
    profile.validate_preset(dev.reg,preset[0])
    blocks,cells=dev.status_dump(),dev.read_grid()
    if blocks is None or cells is None:raise ValueError('Complete status and grid required')
    ids=[b.effect_id for b in blocks]
    if len(ids)!=len(set(ids)) or not {200,201}<=set(ids) or not set(ids)<=set(NODES)|{200,201}:
        raise ValueError('Existing block outside the bounded route; no clearing or replacement')
    bulk={str(eid):dev.bulk_read(eid) for eid in ids}
    sizes={**{str(e):4*s for e,s in STRIDES.items()},'200':1525,'201':350}
    if any(type(words) is not list or len(words)!=sizes[eid]
            or any(type(w) is not int or not 0<=w<=65535 for w in words)
            for eid,words in bulk.items()):
        raise ValueError('Complete measured channel layout required')
    if any(b.channel not in range(4) or b.channels_supported!=(1 if b.effect_id in (200,201) else 4) for b in blocks):
        raise ValueError('Unmeasured channel layout')
    mods=[dev.read_modifier(n) for n in range(1,33)]
    names=[dev.scene_name(n) for n in range(1,9)]
    if any(type(w) is not list or len(w)!=25 or any(type(v) is not int or not 0<=v<=65535 for v in w) for w in mods):
        raise ValueError('All32 complete modifier records required')
    if any(type(x) not in (tuple,list) or len(x)!=2 or x[0]!=n or type(x[1]) is not str for n,x in enumerate(names,1)):
        raise ValueError('All8 scene names required')
    if dev.current_preset()!=preset or dev.current_scene()!=scene:
        raise ValueError('Preset or scene changed during inspection')
    return json.loads(json.dumps(dict(identity=identity,preset=preset,scene=scene,
        firmware=dev.reg.firmware,variant=getattr(dev.reg,'hardware_variant',None),
        status=sorted((asdict(b) for b in blocks),key=lambda b:b['effect_id']),
        grid=sorted((asdict(c) for c in cells),key=lambda c:(c['row'],c['col'])),
        bulk=bulk,modifiers=mods,scenes=names)))
