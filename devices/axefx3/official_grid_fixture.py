"""Measured official33.01 grid round trips, developer fixture only.

Not an AI action, graph executor, generic placement API or Store capability.
Only empty329, MK2 and named isolated Comp1/Drive1/shunt sequences are accepted.
The caller owns MIDI and arranges independent Axe-Edit comparisons separately.
"""
from copy import deepcopy
import time
import mido

from . import existing_state, firmware_identity, grid_probe, parallel_fixture, protocol, official33_build

# Final output boundary, not just validation of the caller's operation list.
# In particular, no Store, parameter, model, modifier or memory frame belongs.
_LITERALS=frozenset(tuple(frame) for frame in (
    *grid_probe.captured_frames(),*parallel_fixture.frames(),*parallel_fixture.removal_frames()))


def sequence(name):
    """Immutable captured operations, not caller-supplied bytes or coordinates."""
    if name == 'parallel':
        result=[]
        for frame,before,after in parallel_fixture.steps():
            added=after.keys()-before.keys();removed=before.keys()-after.keys()
            if added:
                row,col=next(iter(added));eid,shunt,_=after[row,col]
                action=('shunt_insert',row,col) if shunt else ('insert',eid,row,col)
            elif removed:
                row,col=next(iter(removed));eid,shunt,_=before[row,col]
                action=('shunt_delete',row,col) if shunt else ('delete',eid)
            elif before!=after:
                row,col=next(key for key in before if before[key]!=after[key])
                action=('edge_cell',row,col,after[row,col][2])
            else:action=('select',)
            result.append((tuple(frame),action))
        return tuple(result)
    if name == 'moves':
        actions=(('select',),('insert',46,5,1),('select',),('move',46,5,2),
            ('select',),('move',46,6,2),('select',),('move',46,5,2),
            ('select',),('move',46,5,1),('select',),('delete',46))
        frames=grid_probe.movement_frames()
    elif name in ('horizontal','diagonal'):
        row=5 if name=='horizontal' else 6
        actions=(('select',),('insert',46,5,1),('select',),('insert',118,row,2),
            ('edge',118,0,0,32),('edge',118,0,0,0),('select',),('delete',118),
            ('select',),('delete',46))
        frames=grid_probe.frames(row)
    else:
        raise ValueError('Only moves, horizontal, diagonal or parallel fixture sequences')
    return tuple((tuple(frame),action) for frame,action in zip(frames,actions,strict=True))


def verify(before,after,action):
    """Check the complete observed state, not just the edited grid cell."""
    kind,*args=action;wanted=deepcopy(before)
    if kind=='insert':
        eid,row,col=args
        if str(eid) in before['bulk']:raise ValueError('No existing block replacement')
        block=next(b for b in after['status'] if b['effect_id']==eid)
        if block['channel']!=0 or block['channels_supported']!=4:
            raise ValueError('Unexpected inserted block channel inventory')
        wanted['status']=sorted(wanted['status']+[block],key=lambda b:b['effect_id'])
        wanted['bulk'][str(eid)]=after['bulk'][str(eid)]
        wanted['grid'].append(dict(row=row-1,col=col-1,effect_id=eid,is_shunt=False,cable_in_mask=0))
    elif kind=='delete':
        eid,=args
        del wanted['bulk'][str(eid)]
        wanted['status']=[b for b in wanted['status'] if b['effect_id']!=eid]
        wanted['grid']=[c for c in wanted['grid'] if c['effect_id']!=eid]
    elif kind=='shunt_insert':
        row,col=args
        if any(c['row']==row-1 and c['col']==col-1 for c in before['grid']):
            raise ValueError('No occupied-cell replacement')
        wanted['grid'].append(dict(row=row-1,col=col-1,effect_id=None,is_shunt=True,cable_in_mask=0))
    elif kind=='shunt_delete':
        row,col=args
        cell=next(c for c in wanted['grid'] if c['row']==row-1 and c['col']==col-1)
        if not cell['is_shunt'] or cell['effect_id'] is not None or cell['cable_in_mask']:
            raise ValueError('Only the disconnected measured shunt may be removed')
        wanted['grid'].remove(cell)
    elif kind=='edge_cell':
        row,col,mask=args
        cell=next(c for c in wanted['grid'] if c['row']==row-1 and c['col']==col-1)
        cell['cable_in_mask']=mask
    elif kind in ('move','edge'):
        eid,row,col,*rest=args
        cell=next(c for c in wanted['grid'] if c['effect_id']==eid)
        if kind=='move':cell.update(row=row-1,col=col-1)
        else:cell['cable_in_mask']=rest[0]
    elif kind!='select':
        raise ValueError('Unknown fixture operation')
    wanted['grid']=sorted(wanted['grid'],key=lambda c:(c['row'],c['col']))
    if wanted!=after:raise ValueError('Unrequested state changed; no retry or automatic rollback')


class Fixture:
    """One ordered round trip with sticky uncertainty and settled reads only."""
    def __init__(self,dev,name,*,expected_preset,external_audio_muted,pause=time.sleep):
        if type(expected_preset) is not int or expected_preset!=329 or external_audio_muted is not True:
            raise ValueError('Explicit muted test329 required')
        if official33_build.uncertain(dev):raise ValueError('Reconnect and inspect after uncertain execution')
        self.operations=sequence(name)
        self.dev,self.pause,self.name=dev,pause,name
        self.index=0;self.uncertain=False;self.history=[]
        self.original=self._snapshot()
        if (self.original['grid'] or set(self.original['bulk'])!={'200','201'}
                or any(w[0]!=0 or w[8]!=0 for w in self.original['modifiers'])):
            raise ValueError('Empty fixture only, no existing blocks or assigned modifiers')
        if self._snapshot()!=self.original:raise ValueError('Initial full reads differ')
        self.current=deepcopy(self.original)
        self.maps=existing_state.survey(dev,329,external_audio_muted=True,target_confirmed=True)
        if self.maps['state']!=self.original:raise ValueError('Survey changed the original state')

    def _snapshot(self):
        now=existing_state.snapshot(self.dev)
        if (now['firmware']!=firmware_identity.RELEASE3301_KEY or now['variant']!='mk2'
                or now['preset'][0]!=329 or now['scene']!=1):
            raise ValueError('Exact official33.01 MK2 scene1/test329 required')
        return now

    @property
    def complete(self):return not self.uncertain and self.index==len(self.operations)

    def advance(self):
        """One named step; no raw frame, coordinate, model or value argument."""
        if self.uncertain or self.complete:raise ValueError('Fixture is stopped or complete')
        success=False
        try:
            if self._snapshot()!=self.current:raise ValueError('Concurrent fixture change')
            frame,action=self.operations[self.index]
            if frame not in _LITERALS or frame!=tuple(protocol.envelope(1,list(frame[6:-2]))):
                raise ValueError('Outside the exact measured grid literals')
            self.dev.guard.check(1)
            # Consume the step before physical output. An ambiguous send is
            # terminal, never an opportunity to replay the insertion/delete.
            self.index+=1
            self.dev.outp.send(mido.Message('sysex',data=frame[1:-1]))
            for _ in range(6):
                self.pause(.15);after=self._snapshot()
                try:verify(self.current,after,action)
                except (ValueError,KeyError,StopIteration):continue
                break
            else:raise ValueError('Grid operation did not independently settle')
            self.current=after
            self.history.append(dict(index=self.index,action=action))
            if self.complete:
                if self.current!=self.original:raise ValueError('Original full state not restored')
                final=existing_state.survey(self.dev,329,external_audio_muted=True,target_confirmed=True)
                if final!=self.maps:raise ValueError('Original eight maps not restored')
            result=deepcopy(self.current);success=True;return result
        finally:
            if not success:
                self.uncertain=True
                self.dev._official33_uncertain=True
