"""Complete opaque-preserving snapshots and explicit muted scene survey.

Reading additional blocks never grants them codecs, models or write rights.
Scene recalls are the already measured official operation; no preset reload.
"""
from dataclasses import asdict
import json
import time
import mido
from . import navigation,official33_build as build,official33_controls as controls
from . import firmware_identity,protocol,official33_scope
from .official33_ops import Operation


def snapshot(dev):
    if not build.supported(dev) or not official33_scope.existing_edits(dev):
        raise ValueError('Exact supported existing-edit profile and current compatibility consent required')
    with dev._lock:
        identity=dev._request(protocol.envelope(8,[]),lambda d:d if d[4]==8 else None)
        if firmware_identity.identify(identity)!=dev.reg.firmware:
            raise ValueError('Exact identity changed; no existing-preset edit')
        state=navigation.snapshot(dev)
        ids=[b.effect_id for b in state['blocks']]
        if len(ids)!=len(set(ids)) or not {200,201}<=set(ids) or not all(1<=e<=207 for e in ids):
            raise ValueError('Duplicate or unobserved block inventory')
        bulk={str(e):state['bulk'][e] if e in state['bulk'] else dev.bulk_read(e) for e in ids}
        for b in state['blocks']:
            words=bulk[str(b.effect_id)]
            expected={200:1525,201:350}.get(b.effect_id)
            if b.effect_id in controls.STRIDES:expected=4*controls.STRIDES[b.effect_id]
            if (type(words) is not list or not 0<len(words)<=32768
                    or expected is not None and len(words)!=expected
                    or any(type(w) is not int or not 0<=w<=65535 for w in words)
                    or b.channel not in range(4) or b.channels_supported not in (1,2,4)):
                raise ValueError('Incomplete block broadcast; preserve opaque state, do not guess')
        mods=[m['words'] for m in state['modifiers']]
        if len(mods)!=32 or any(len(w)!=25 for w in mods):raise ValueError('Complete modifier records required')
        if dev.current_preset()!=state['preset'] or dev.current_scene()!=state['scene']:
            raise ValueError('Target changed during existing-preset inspection')
        return json.loads(json.dumps(dict(identity=identity,preset=state['preset'],scene=state['scene'],
            firmware=dev.reg.firmware,variant=getattr(dev.reg,'hardware_variant',None),
            status=sorted((asdict(b) for b in state['blocks']),key=lambda b:b['effect_id']),
            grid=sorted((asdict(c) for c in state['grid']),key=lambda c:(c['row'],c['col'])),
            bulk=bulk,modifiers=mods,scenes=state['scene_names'])))


def transition(dev,op,current,*,pause=time.sleep):
    """One measured scene/channel operation; retry reads, never the write."""
    if op.kind not in ('scene','channel'):raise ValueError('Survey only recalls existing scenes/channels')
    if build.uncertain(dev):raise ValueError('Reconnect and inspect after uncertain execution')
    try:
        before=snapshot(dev)
        if not build.same(before,current):raise ValueError('Concurrent existing preset change; stop')
        if build.skip(before,op):return before
        frame=op.frame(before);dev.guard.check(frame[5])
        dev.outp.send(mido.Message('sysex',data=frame[1:-1]))
        for _ in range(5):
            pause(.15);after=snapshot(dev)
            try:build.expected(before,after,op)
            except ValueError:continue
            return after
        raise ValueError('Recall not independently preserved; no retry or rollback')
    except (ValueError,RuntimeError,OSError,KeyError,TypeError):
        dev._official33_uncertain=True
        raise


def survey(dev,expected_preset,*,external_audio_muted,target_confirmed,pause=time.sleep):
    if external_audio_muted is not True or target_confirmed is not True:
        raise ValueError('Scene survey requires target confirmation and external audio mute')
    if build.uncertain(dev):raise ValueError('Reconnect and inspect after uncertain execution')
    with dev._lock:
        success=False
        try:
            initial=snapshot(dev)
            if initial['preset'][0]!=expected_preset:raise ValueError('Selected preset differs from the requested target')
            if not build.same(initial,snapshot(dev)):raise ValueError('Existing state is not stable')
            current=initial;maps=[]
            for n in range(1,9):
                current=transition(dev,Operation('scene',value=n),current,pause=pause)
                maps.append(dict(scene=n,name=current['scenes'][n-1][1],status=current['status']))
            current=transition(dev,Operation('scene',value=initial['scene']),current,pause=pause)
            if not build.same(current,initial) or not build.same(snapshot(dev),initial):
                dev._official33_uncertain=True
                raise ValueError('Original scene did not return unchanged; keep audio muted')
            result=dict(state=initial,maps=maps,stamp=build.digest(initial),stored=False,
                scene_survey_verified=True,parameter_writes=0)
            success=True
            return result
        finally:
            if not success:dev._official33_uncertain=True
