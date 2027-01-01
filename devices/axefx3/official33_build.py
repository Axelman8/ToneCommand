"""Reviewed official33.01 serial guitar builds, with complete preservation checks.

No firmware alias, generic adapter override, arbitrary graph, raw client frame,
Store, memory upload, automatic retry/rollback or physical volume guarantee.
"""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import secrets
import time
import weakref
import re

import mido
from fm9.safety import sysex_guard
from . import firmware_identity
from . import official33_scope
from . import official33_controls as c,official33_plan as plans,official33_state,official33_amp_details,official33_drive,dynacab_build
from .official33_ops import Operation as Op,TARGETS,owner,curve,default_modifier


def supported(dev):
    if getattr(dev,'_injected_ports',True) is False:
        import sys,struct
        from fm9 import midi_transport
        if sys.platform!='win32' or sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8:
            return False
        try:
            if midi_transport.backend()!='mido':return False
        except midi_transport.TransportError:return False
    return c.RELEASED and official33_scope.supported(dev)


def snapshot(dev):return official33_state.snapshot(dev)


def uncertain(dev):return getattr(dev,'_official33_uncertain',False) is True


def digest(value):
    return hashlib.sha256(json.dumps(stable(value),sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def stable(value):
    """Only a known active wah auto gate has a transient bypass indicator."""
    result=deepcopy(value)
    if 'modifiers' not in result or 'status' not in result:return result
    index=owner(result,94)
    block=next((b for b in result['status'] if b['effect_id']==94),None)
    if index is not None and block is not None:
        words=result['modifiers'][index]
        if (curve(words,94) and words[0] in (12,13) and words[10]==6
                and words[17] in (0,block['channel']+1)):
            block['bypassed']=None
    return result


def same(first,second):return stable(first)==stable(second)


def prepare_base(now):
    if now['scene']!=1:raise ValueError('Select scene1 before preparing this build')
    if now['grid'] and now['grid'] not in (c.grid(True), c.grid(False)):
        raise ValueError('Use an empty grid, the exact14-block serial route or its entirely unconnected layout; no automatic clearing')
    expected=set(c.NODES) if now['grid'] else set()
    if {b['effect_id'] for b in now['status']}-{200,201}!=expected:
        raise ValueError('Grid and block inventory disagree')
    for words in now['modifiers']:
        if words[0]==words[8]==0:continue
        if words[8] not in TARGETS or not curve(words,words[8]):
            raise ValueError('Unassessed modifier/curve; it will not be cleared or overwritten')
    for eid in TARGETS:owner(now,eid)
    if now['grid']:
        for b in now['status']:
            if b['effect_id'] in (37,42) and b['bypassed']:
                raise ValueError('Input/Output must already be active')
        if any(now['bulk']['62'][ch*106+31]!=0 for ch in range(4)):
            if (not dynacab_build.supported_state(now) or now['bulk']['62'][31]!=1
                    or any(now['bulk']['62'][ch*106+31]!=0 for ch in (1,2,3))):
                raise ValueError('Only Legacy or the measured shared Dyna-Cab A layout is admitted; no other mode conversion')
        if any(now['bulk']['54'][ch*33+15:ch*33+20]!=[0]*5 for ch in range(4)):
            raise ValueError('Unmeasured PEQ filter types; no implicit filter-mode reset')


DEFAULTS=dict(
    wah=dict(frequency_min=350.,frequency_max=2200.,resonance=5.,q_tracking=5.,fat=2.,drive=1.,bias=0.,low_cut=80.,control=10.,level=0.),
    drive=dict(gain=0.,tone=5.,level=0.,mix=100.),
    compressor=dict(threshold=-36.,ratio=2.,attack_ms=10.,release_ms=150.,mix=100.,level=-12.),
    chorus=dict(rate_hz=.7,depth=25.,mix=10.,level=0.),
    delay=dict(time_ms=320.,feedback=0.,mix=15.,level=0.),
    reverb=dict(time_s=1.,mix=8.,level=0.),
    geq=dict(gains=[0.]*10,q=1.,level=0.),
    peq=dict(frequencies=[200.,400.,800.,1600.,3200.],gains=[0.]*5,level=0.),
    pitch=dict(start=0,stop=12,control=0.,mix=100.,level=0.),
    volume=dict(volume=10.,level=0.))
LEVEL_PIDS={94:6,118:3,46:4,58:21,78:11,70:18,66:14,50:11,54:20,110:39,102:6}


def operations(plan,initial):
    d=plans.Design.model_validate(plan['design']);empty=not initial['grid'];ops=[]
    dyna=dynacab_build.shared(d.voices)
    auto_wah=any(v.target=='wah' and v.auto_engage=='Fast Pos' for v in d.controllers)
    shared_wah=next((d.voices[s.voice].wah for s in d.scenes if 'wah' in s.effects),None) if auto_wah else None
    if empty:ops.extend((Op('select',42),Op('insert',42)))
    ops.extend((Op('channel',42,value=0),Op('param',42,12,c.OUTPUT_STAGING_DB)))
    if empty:
        for eid in c.NODES[:-1]:ops.extend((Op('select',eid),Op('insert',eid)))
    # Disable an already-known auto gate before voicing. No curve or CC edit.
    wi=owner(initial,94)
    if wi is not None and initial['modifiers'][wi][10]==6:
        if not any(v.target=='wah' for v in d.controllers):
            raise ValueError('Existing wah Auto Engage needs an explicit controller choice in this rebuild')
        ops.append(Op('auto',94,value=0))
    ops.extend(Op('bypass',eid,value=True) for eid in c.BYPASS)
    # All four Amp channels become quiet before any model/scene transition.
    for channel in range(4):ops.extend((Op('channel',58,value=channel),Op('param',58,21,-18.)))
    for channel in range(4):
        voice=d.voices[min(channel,len(d.voices)-1)]
        raw=voice.model_dump()
        if shared_wah is not None:raw['wah']=shared_wah.model_dump()
        for name,default in DEFAULTS.items():
            if raw[name] is None:raw[name]=deepcopy(default)
        full=plans.Voice.model_validate(raw)
        settings=plans.values(full)
        for eid in c.NODES[1:-1]:
            if eid==62 and dyna is not None and channel!=0:continue
            ops.extend((Op('channel',eid,value=channel),Op('bypass',eid,value=True)))
            if eid==62:
                if channel==0 and (dyna is not None or not empty and initial['bulk']['62'][31]==1):
                    ops.append(Op('dynacab',62,31,0))
                ops.append(Op('cab',62,28,-12.))
                if dyna is None:ops.extend((Op('cab',62,0,voice.cab.bank),Op('cab',62,4,voice.cab.slot-1)))
                ops.extend(Op('cab',62,pid,0.) for pid in range(8,16))
                ops.extend(Op('cab',62,pid,0 if pid==24 else 1) for pid in range(24,28))
                ops.append(Op('cab',62,28,0.))
                if dyna is not None:
                    ops.extend((Op('dynacab',62,31,1),
                        Op('dynacab',62,85,dynacab_build.mapping.cabinet_ordinal(dyna.cabinet)),
                        Op('dynacab',62,89,dynacab_build.mapping.MICROPHONES.index(dyna.microphone)),
                        Op('dynacab',62,93,dyna.position),Op('dynacab',62,97,dyna.distance_cm)))
                continue
            level=LEVEL_PIDS[eid];stage=0. if eid==118 else -18. if eid==58 else -12.
            ops.append(Op('param',eid,level,stage))
            if eid==118 and plan.get('drive_ordinals',[8]*4)[min(channel,len(d.voices)-1)]!=8:
                ordinal=plan['drive_ordinals'][min(channel,len(d.voices)-1)]
                ops.extend((Op('drive_model',118,value=ordinal),Op('drive_param',118,3,0.)))
                ops.extend(Op('drive_param',118,pid,settings[118][pid]) for pid in (1,2,4,3))
                continue
            if eid==58:ops.append(Op('model',58,value=plan['amp_ordinals'][min(channel,len(d.voices)-1)]))
            elif eid in c.MODELS:ops.append(Op('model',eid,value=c.MODELS[eid][1]))
            if eid==46:ops.extend((Op('param',46,6,0.),Op('param',46,16,0.)))
            if eid in (70,78):ops.append(Op('tempo',eid))
            details=[row for row in plan.get('amp_details',[]) if row['voice']==channel] if eid==58 else []
            if details:
                ops.extend(Op('param',eid,pid,value) for pid,value in settings[eid].items() if pid!=21)
                ops.extend(Op('amp_detail',58,row['param_id'],row['value']) for row in details)
                ops.append(Op('param',58,21,settings[58][21]))
            else:ops.extend(Op('param',eid,pid,value) for pid,value in settings[eid].items())
    ops.append(Op('name',text=plan['name']))
    for number,scene in enumerate(d.scenes,1):ops.append(Op('name',pid=number,text=scene.name))
    for controller in d.controllers:
        eid=plans.EFFECTS[controller.target]
        ops.extend((Op('allocate',eid),Op('source',eid,value=12 if controller.source=='External 1' else 13),Op('auto',eid,value=0)))
        if eid==94:ops.append(Op('scope',94,value=1 if auto_wah else 0))
    for number,scene in enumerate(d.scenes,1):
        ops.extend((Op('scene',value=number),Op('channel',37,value=0),Op('channel',42,value=0)))
        ops.extend(Op('channel',eid,value=0 if eid==62 and dyna is not None else (0 if 'wah' in scene.effects else 1) if eid==94 and auto_wah else scene.voice) for eid in c.NODES[1:-1])
        ops.extend((Op('bypass',58,value=False),Op('bypass',62,value=False)))
        ops.extend(Op('bypass',eid,value=name not in scene.effects) for name,eid in plans.EFFECTS.items())
    # A separately inspected unconnected layout can be rebuilt in a NEW review.
    # Never resume the consumed ticket or admit unknown/partially wired grids.
    if initial['grid']!=c.grid(True):
        ops.extend(Op('edge',eid) for eid in reversed(c.NODES[1:]))
    # Verify persisted scene maps before enabling pedal-controlled auto bypass.
    for number in range(1,len(d.scenes)+1):ops.extend((Op('scene',value=number),Op('verify',value=number)))
    ops.append(Op('scene',value=1))
    for controller in d.controllers:
        if controller.target=='wah' and controller.auto_engage=='Fast Pos':ops.append(Op('auto',94,value=6))
    if auto_wah:
        for number in range(1,len(d.scenes)+1):ops.extend((Op('scene',value=number),Op('verify',value=number)))
        ops.append(Op('scene',value=1))
    # Raise only the final post-chain output after all model/scene checks.
    # This is not a limiter or a change to amp gain/effect voicing.
    ops.append(Op('param',42,12,c.OUTPUT_FINAL_DB))
    from . import firmware_policy
    firmware_policy.check_numeric_plan(initial,ops)
    return tuple(ops)


def _status(state,eid):return next(b for b in state['status'] if b['effect_id']==eid)


def expected(before,after,op):
    wanted=deepcopy(before);eid,pid,value=op.eid,op.pid,op.value;kind=op.kind
    if kind=='dynacab':
        if eid!=62:raise ValueError('Only Cab1/A Dyna-Cab')
        dynacab_build.expected(before,after,pid,value);return
    if kind in ('drive_model','drive_param'):
        if eid!=118 or kind=='drive_model' and pid:raise ValueError('Only Drive1 model/voicing')
        typed=official33_drive.Model(value) if kind=='drive_model' else official33_drive.Scalar(pid,value)
        official33_drive.expected(before,after,typed);return
    if kind=='select':pass
    elif kind=='insert':
        if str(eid) in wanted['bulk']:raise ValueError('Existing block cannot be inserted')
        wanted['bulk'][str(eid)]=after['bulk'][str(eid)]
        wanted['status']=sorted(wanted['status']+[_status(after,eid)],key=lambda b:b['effect_id'])
        wanted['grid']=sorted(wanted['grid']+[c.grid(False)[c.NODES.index(eid)]],key=lambda x:x['col'])
    elif kind=='edge':
        target=next(x for x in wanted['grid'] if x['effect_id']==eid)
        if target['cable_in_mask']:raise ValueError('Existing cable will not be replaced')
        target['cable_in_mask']=2
    elif kind=='channel':_status(wanted,eid)['channel']=value
    elif kind=='bypass':_status(wanted,eid)['bypassed']=value
    elif kind=='scene':
        wanted['scene']=value
        # A scene recall legitimately selects all current block channels/states,
        # not any bulk parameter, curve, name, inventory or cable.
        for b in wanted['status']:
            other=_status(after,b['effect_id'])
            b['channel'],b['bypassed']=other['channel'],other['bypassed']
    elif kind=='name':
        if pid:wanted['scenes'][pid-1][1]=op.text
        else:wanted['preset'][1]=op.text
    elif kind in ('param','amp_detail','model','cab','tempo'):
        channel=_status(before,eid)['channel'];base=channel*c.STRIDES[eid]
        if kind=='model':
            mp=0 if eid==58 else c.MODELS[eid][0]
            if not _status(before,eid)['bypassed'] or after['bulk'][str(eid)][base+mp]!=value:
                raise ValueError('A model requires bypass and independent exact ordinal readback')
            if eid==58 and (before['bulk']['58'][base+21]>round(.68*65534)+1
                    or before['bulk']['58'][base+21]!=after['bulk']['58'][base+21]):
                raise ValueError('Amp model transition did not preserve quiet staging')
            wanted['bulk'][str(eid)][base:base+c.STRIDES[eid]]=after['bulk'][str(eid)][base:base+c.STRIDES[eid]]
        else:
            if kind=='tempo':pid=9 if eid==70 else 3;raw=0
            elif kind=='cab':raw=c.cab_raw(pid,value)
            elif kind=='amp_detail':raw=official33_amp_details.checked(before,pid,value).raw(value)
            else:raw=c.control(eid,pid).raw(value)
            actual=after['bulk'][str(eid)][base+pid]
            tolerance=(0 if kind=='tempo' else c.cab_tolerance(pid) if kind=='cab' else
                       official33_amp_details.checked(before,pid,value).raw_tolerance if kind=='amp_detail' else c.control(eid,pid).raw_tolerance)
            if abs(actual-raw)>tolerance:raise ValueError('Independent parameter readback differs')
            wanted['bulk'][str(eid)][base+pid]=actual
    elif kind=='allocate':
        changed=[i for i,w in enumerate(before['modifiers']) if w!=after['modifiers'][i]]
        if len(changed)!=1:raise ValueError('Allocation did not initialize exactly one slot')
        index=changed[0];old=before['modifiers'][index]
        if old[0]!=0 or old[8]!=0 or after['modifiers'][index]!=default_modifier(eid):
            raise ValueError('Device-created modifier defaults differ; no source write')
        wanted['modifiers'][index]=after['modifiers'][index]
    elif kind in ('source','auto','scope'):
        index=owner(before,eid)
        if index is None or not curve(before['modifiers'][index],eid):raise ValueError('Controller owner changed')
        wanted['modifiers'][index][0 if kind=='source' else 10 if kind=='auto' else 17]=value
        if eid==94 and wanted['modifiers'][index][10]==6:
            _status(wanted,94)['bypassed']=_status(after,94)['bypassed']
    else:raise ValueError('Unknown official operation')
    if not same(wanted,after):raise ValueError('Another observed parameter, channel, grid, controller or name changed')


def verify_scene(now,plan,number):
    design=plans.Design.model_validate(plan['design']);scene=design.scenes[number-1]
    auto_wah=any(v.target=='wah' and v.auto_engage=='Fast Pos' for v in design.controllers)
    if now['scene']!=number or now['scenes'][number-1][1]!=scene.name:
        raise ValueError('Persisted scene number/name differs')
    for eid in c.NODES:
        block=_status(now,eid)
        channel=0 if eid in (37,42) or eid==62 and dynacab_build.shared(design.voices) is not None else scene.voice
        if eid==94 and auto_wah:channel=0 if 'wah' in scene.effects else 1
        name=next((k for k,v in plans.EFFECTS.items() if v==eid),None)
        bypass=False if eid in (37,42,58,62) else name not in scene.effects
        dynamic=False
        if eid==94 and auto_wah and 'wah' in scene.effects:
            index=owner(now,94);dynamic=index is not None and now['modifiers'][index][10]==6 and now['modifiers'][index][17]==1
        if block['channel']!=channel or (not dynamic and block['bypassed']!=bypass):
            raise ValueError('Persisted scene effect/channel assignment differs')


def skip(now,op):
    if op.kind=='dynacab':
        if op.eid!=62:raise ValueError('Only Cab1/A Dyna-Cab')
        edit=dynacab_build.checked(now,op.pid,op.value)
        return abs(now['bulk']['62'][op.pid]-edit.row.expected_word(op.value))<=(0 if edit.row.labels else 1)
    if op.kind in ('drive_model','drive_param'):
        op.frame(now)
        base=_status(now,118)['channel']*44
        if op.kind=='drive_model':return now['bulk']['118'][base]==op.value
        ctrl=official33_drive.Scalar(op.pid,op.value).control(now)
        return abs(now['bulk']['118'][base+op.pid]-ctrl.raw(op.value))<=ctrl.raw_tolerance
    if op.kind=='amp_detail':
        ctrl=official33_amp_details.checked(now,op.pid,op.value)
        if op.eid!=58:raise ValueError('Only Amp1 details')
        return abs(now['bulk']['58'][_status(now,58)['channel']*142+op.pid]-ctrl.raw(op.value))<=ctrl.raw_tolerance
    if op.kind=='channel':return _status(now,op.eid)['channel']==op.value
    if op.kind=='bypass':return _status(now,op.eid)['bypassed']==op.value
    if op.kind=='scene':return now['scene']==op.value
    if op.kind=='name':return (now['scenes'][op.pid-1][1] if op.pid else now['preset'][1])==op.text
    if op.kind=='model':
        pid=0 if op.eid==58 else c.MODELS[op.eid][0]
        return now['bulk'][str(op.eid)][_status(now,op.eid)['channel']*c.STRIDES[op.eid]+pid]==op.value
    if op.kind=='allocate':
        index=owner(now,op.eid)
        if index is not None:
            if not curve(now['modifiers'][index],op.eid):raise ValueError('Existing controller curve differs')
            return True
    if op.kind in ('source','auto','scope'):
        index=owner(now,op.eid)
        return index is not None and now['modifiers'][index][0 if op.kind=='source' else 10 if op.kind=='auto' else 17]==op.value
    if op.kind in ('param','cab','tempo'):
        if op.kind=='param' and op.eid in TARGETS and op.pid==TARGETS[op.eid]:
            index=owner(now,op.eid)
            if index is not None:
                words=now['modifiers'][index]
                if words[0] in (12,13) and words[17] in (0,_status(now,op.eid)['channel']+1):return True
        base=_status(now,op.eid)['channel']*c.STRIDES[op.eid]
        pid=9 if op.kind=='tempo' and op.eid==70 else 3 if op.kind=='tempo' else op.pid
        value=0 if op.kind=='tempo' else c.cab_raw(pid,op.value) if op.kind=='cab' else c.control(op.eid,pid).raw(op.value)
        tolerance=0 if op.kind=='tempo' else c.cab_tolerance(pid) if op.kind=='cab' else c.control(op.eid,pid).raw_tolerance
        return abs(now['bulk'][str(op.eid)][base+pid]-value)<=tolerance
    return False


def verify_display(dev,op):
    if op.kind=='dynacab':
        if op.eid!=62:raise ValueError('Only Cab1/A Dyna-Cab')
        dynacab_build.verify_display(dev,op.pid,op.value);return
    if op.kind in ('allocate','source','auto','scope'):
        from . import official33_controllers
        official33_controllers.verify_display(dev,op);return
    if op.kind=='drive_param':
        official33_drive.display(dev,official33_drive.Scalar(op.pid,op.value));return
    if op.kind=='amp_detail':
        official33_amp_details.verify_display(dev,op.pid,op.value);return
    if op.kind!='param' or (op.eid,op.pid)==(102,0):return
    control=c.control(op.eid,op.pid);text=dev.read_display_text(op.eid,op.pid)
    if control.name in ('COMP_AUTO_MAKEUP','COMP_AUTO_ATT_REL'):
        if not isinstance(text,str) or text.strip().upper()!='OFF':
            raise ValueError('Compressor automatic mode is not independently OFF')
        return
    match=re.match(r'(-?\d+(?:\.\d+)?)',text or '')
    if not match or abs(float(match[1])-op.value)>max(control.tolerance,.011):
        raise ValueError('Independent device display differs: '+control.name)


class Reviews:
    def __init__(self,clock=time.monotonic,pause=time.sleep):
        self.clock,self.pause=clock,pause;self.pending=None;self.uncertain=weakref.WeakSet()
        self.guard=sysex_guard('Exact official33.01 bounded route',{1})

    def clear(self):self.pending=None

    def owns(self,token):return bool(self.pending and type(token) is str and token.isascii() and secrets.compare_digest(token,self.pending['token']))

    def choose_controllers(self,dev,token,choices):
        """Recompile only explicit pedal choices, never ask AI to revoice a tone."""
        ticket=self.pending
        if (not self.owns(token) or ticket['device'] is not dev
                or self.clock()>=ticket['expires'] or not supported(dev)
                or dev in self.uncertain or uncertain(dev)):
            raise ValueError('Generate a fresh proposal before choosing controllers')
        raw=json.loads(json.dumps(ticket['plan']['design']))
        active={target for target in ('wah','volume','pitch')
                if any(target in scene['effects'] for scene in raw['scenes'])}
        if len(choices)!=len(active) or {c['target'] for c in choices}!=active:
            raise ValueError('Choose a controller or keep the current binding for each proposed pedal effect')
        if any(c['target']!='wah' and c['auto_engage']!='Off' for c in choices):
            raise ValueError('Volume and Pitch Auto Engage must remain Off')
        raw['controllers']=[dict(target=c['target'],source=c['source'],auto_engage=c['auto_engage'])
                            for c in choices if c['source'] is not None]
        checked=plans.compile_design(dev.reg,raw,ticket['plan'].get('musical_contract'))
        now=snapshot(dev);prepare_base(now)
        if digest(now)!=ticket['stamp']:
            self.clear()
            raise ValueError('Preset changed since the proposal; generate it again')
        result=self.prepare(dev,checked,now)
        result['controller_decisions']={c['target']:c['source'] or 'keep' for c in choices}
        result['controllers_updated']=True
        return result

    def prepare(self,dev,plan,initial):
        self.clear()
        if not supported(dev) or dev in self.uncertain or uncertain(dev):raise ValueError('Reconnect after uncertain execution; no automatic retry')
        checked=plans.compile_design(dev.reg,plan['design'],plan.get('musical_contract'))
        if any(checked[k]!=plan[k] for k in ('name','amp_ordinals','cab_choices','required_route',
                                            'musical_rules','musical_contract')):
            raise ValueError('Design differs from the current catalog')
        if checked.get('rig_evidence')!=plan.get('rig_evidence'):
            raise ValueError('Rig evidence changed since planning; generate a fresh proposal')
        now=snapshot(dev);prepare_base(now)
        if not same(now,initial) or not same(snapshot(dev),now):raise ValueError('State changed during planning')
        ops=operations(checked,now);token=secrets.token_urlsafe(32)
        # Full eight-scene builds can exceed ten minutes with complete reads.
        # Keep one explicit bounded deadline, still checked before every SET.
        ttl=min(1800,max(600,len(ops)*2))
        self.pending=dict(device=dev,plan=checked,ops=ops,stamp=digest(now),token=token,expires=self.clock()+ttl)
        return dict(**checked,actions=[asdict(op) for op in ops],token=token,expires_in=ttl,
            stored=False,target=dict(preset=now['preset'][0],name=now['preset'][1],scene=1))

    def send(self,dev,token,external_audio_muted,target_confirmed):
        ticket=self.pending;self.clear()
        if (not ticket or ticket['device'] is not dev or type(token) is not str or not token.isascii()
                or not secrets.compare_digest(ticket['token'],token)
                or external_audio_muted is not True or target_confirmed is not True
                or self.clock()>=ticket['expires'] or dev in self.uncertain or uncertain(dev) or not supported(dev)):
            raise ValueError('Fresh review, target confirmation and external audio mute required')
        results=[];sent=0
        with dev._lock:
            current=snapshot(dev);prepare_base(current)
            if digest(current)!=ticket['stamp']:raise ValueError('Preset changed since review; nothing sent')
            if plans.compile_design(dev.reg,ticket['plan']['design'],ticket['plan'].get('musical_contract'))!=ticket['plan']:
                raise ValueError('Catalog or compiled design changed')
            from . import firmware_policy
            firmware_policy.check_numeric_plan(current,ticket['ops'])
            try:
                for op in ticket['ops']:
                    if self.clock()>=ticket['expires']:raise ValueError('Build review expired before next operation')
                    before=snapshot(dev)
                    if not same(before,current):raise ValueError('Concurrent device change; execution stopped')
                    if op.kind=='verify':
                        verify_scene(before,ticket['plan'],op.value);results.append(dict(ok=True,detail=f'Scene {op.value} persisted map verified',hardware_sent=False));continue
                    if skip(before,op):
                        if op.kind in ('dynacab','amp_detail','drive_param','allocate','source','auto','scope'):verify_display(dev,op)
                        results.append(dict(ok=True,detail=f'{op.kind}: {op.eid} already verified or controlled; no reset',hardware_sent=False));continue
                    frame=op.frame(before);self.guard.check(frame[5])
                    if self.clock()>=ticket['expires']:raise ValueError('Build review expired after preflights; no SET')
                    dev.outp.send(mido.Message('sysex',data=frame[1:-1]));sent+=1
                    error=None
                    for _ in range(5):
                        self.pause(.15);after=snapshot(dev)
                        try:
                            expected(before,after,op)
                            verify_display(dev,op)
                        except ValueError as exc:error=exc;continue
                        break
                    else:raise ValueError('Write readback failed; no write retry or rollback') from error
                    current=after;results.append(dict(ok=True,detail=f'{op.kind}: {op.eid}/{op.pid} verified',hardware_sent=True))
                if current['grid']!=c.grid(True) or current['scene']!=1:
                    raise ValueError('Final route or selected scene differs')
                if not same(snapshot(dev),current) or not same(snapshot(dev),current):raise ValueError('State changed after final verification')
                return dict(ok=True,stored=False,results=results,skipped=0,sent=sent,
                    detail=f'{sent} edit-buffer writes and all {len(ticket["plan"]["scenes"])} scene maps verified. Output 1 {c.OUTPUT_FINAL_DB:g} dB. No Store or listening test. Keep external audio muted until auditioning at low physical volume.')
            except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:
                dev._official33_uncertain=True
                self.uncertain.add(dev)
                return dict(ok=False,stored=False,results=results,sent=sent,skipped=len(ticket['ops'])-len(results),
                    detail=str(exc)+'. Keep audio muted. No retry, rollback or Store; reconnect and inspect first.')
