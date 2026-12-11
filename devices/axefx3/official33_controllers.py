"""Reviewed existing-target External bindings, not full preset rewrites."""
import secrets
import time
import weakref
import mido

from fm9.safety import sysex_guard
from . import official33_build as build
from . import official33_scope,firmware_identity
from .official33_ops import Operation as Op,TARGETS,owner,curve

LABELS={94:'Wah 1 / Control',102:'Volume 1 / Volume',110:'Pitch 1 / Control'}


def supported(dev):
    return build.supported(dev) and official33_scope.controllers(dev.reg.firmware,getattr(dev.reg,'hardware_variant',None))


def verify_display(dev,op):
    """Keep the old profile unchanged; new qualification adds formatted readback."""
    if dev.reg.firmware!=firmware_identity.RELEASE3302_KEY:return
    now=build.snapshot(dev);index=owner(now,op.eid)
    if index is None or not curve(now['modifiers'][index],op.eid):
        raise ValueError('Modifier owner or complete curve changed before display verification')
    record=now['modifiers'][index]
    labels={0:{0:'NONE',12:'EXTERNAL 1',13:'EXTERNAL 2'},10:{0:'OFF',6:'FAST POS'},17:{0:'ALL',1:'CHAN A'}}
    fields=(0,10,17) if op.kind=='allocate' else ({'source':0,'auto':10,'scope':17}[op.kind],)
    for pid in fields:
        wanted=record[pid] if op.kind=='allocate' else op.value
        expected=labels[pid].get(wanted)
        actual=dev.read_display_text(index+3,pid)
        if expected is None or not isinstance(actual,str) or actual.strip().upper()!=expected:
            raise ValueError('Independent modifier display differs; do not retry the SET')


def assess(now,eid,source,auto):
    if type(eid) is not int or eid not in TARGETS or type(source) is not int or source not in (12,13):
        raise ValueError('Choose a measured first Wah, Volume or Pitch target and External1/2')
    if auto not in (None,'Off','Fast Pos') or (eid!=94 and auto not in (None,'Off')):
        raise ValueError('Only wah supports Fast Pos; Volume/Pitch Auto Engage stays Off')
    if str(eid) not in now['bulk']:raise ValueError('Target block is not present')
    index=owner(now,eid)
    if index is not None and not curve(now['modifiers'][index],eid):
        raise ValueError('Existing custom/unknown curve is preserved, not overwritten')
    if index is None and not any(w[0]==w[8]==0 for w in now['modifiers']):
        raise ValueError('No unassigned modifier slot')
    if eid==102 and any(now['bulk']['102'][ch*15+2]!=2 or now['bulk']['102'][ch*15+6]!=52427 for ch in range(4)):
        raise ValueError('Volume requires Type Volume and 0dB Level on all four channels')
    if eid==110 and any(now['bulk']['110'][ch*116]!=9 for ch in range(4)):
        raise ValueError('Configure Advanced Whammy on all four Pitch channels first')
    return index


def inspect(dev):
    now=build.snapshot(dev);targets=[]
    for eid,label in LABELS.items():
        if str(eid) not in now['bulk']:continue
        index=owner(now,eid);record=now['modifiers'][index] if index is not None else None
        try:assess(now,eid,12,None);reason=None
        except ValueError as exc:reason=str(exc)
        if build.uncertain(dev):reason='Reconnect and inspect after uncertain execution'
        if not supported(dev):reason='Controller writes need separate qualification on this firmware'
        source=record[0] if record else 0
        targets.append(dict(effect_id=eid,label=label,source=source,
            source_name={0:'NONE',12:'External 1',13:'External 2'}.get(source,'Unknown'),
            auto_engage='Fast Pos' if record and record[10]==6 else 'Off',
            writable=reason is None,reason=reason,modes=['Off','Fast Pos'] if eid==94 else ['Off'],
            notice='Changes only the selected existing controller source/Auto Engage. Curve, channel scope and global CC mapping are preserved.'))
    return dict(preset=now['preset'][0],preset_name=now['preset'][1],scene=now['scene'],
        firmware=now['firmware'],targets=targets,sources=[dict(value=12,label='External 1'),dict(value=13,label='External 2')])


class Reviews:
    def __init__(self,clock=time.monotonic,pause=time.sleep):
        self.clock,self.pause=clock,pause;self.pending=None;self.uncertain=weakref.WeakSet();self.guard=sysex_guard('Official33.01 controller binding',{1})
    def clear(self):self.pending=None
    def owns(self,token):return bool(self.pending and type(token) is str and token.isascii() and secrets.compare_digest(token,self.pending['token']))
    def prepare(self,dev,request):
        self.clear()
        if set(request)-{'effect_id','source','auto_engage'}:raise ValueError('Unknown controller request field')
        if not supported(dev) or dev in self.uncertain or build.uncertain(dev):raise ValueError('Reconnect and inspect after uncertain controller execution')
        now=build.snapshot(dev);eid,source,auto=request['effect_id'],request['source'],request.get('auto_engage')
        index=assess(now,eid,source,auto)
        if not build.same(build.snapshot(dev),now):raise ValueError('Controller state changed during review')
        mode=auto if auto is not None else 'Fast Pos' if index is not None and now['modifiers'][index][10]==6 else 'Off'
        ops=(Op('allocate',eid),Op('source',eid,value=source),Op('auto',eid,value=6 if mode=='Fast Pos' else 0))
        token=secrets.token_urlsafe(32);self.pending=dict(device=dev,token=token,stamp=build.digest(now),ops=ops,expires=self.clock()+120)
        return dict(token=token,preset=now['preset'][0],preset_name=now['preset'][1],scene=now['scene'],
            target=LABELS[eid],expires_in=120,before_source={0:'NONE',12:'External 1',13:'External 2'}.get(now['modifiers'][index][0] if index is not None else 0,'Unknown'),
            after_source='External '+str(source-11),before_auto='Fast Pos' if index is not None and now['modifiers'][index][10]==6 else 'Off',after_auto=mode,
            new_binding=index is None,stored=False)
    def send(self,dev,token,*,external_audio_muted,target_confirmed):
        ticket=self.pending;self.clear()
        if (not ticket or ticket['device'] is not dev or type(token) is not str or not token.isascii()
                or not secrets.compare_digest(token,ticket['token']) or external_audio_muted is not True
                or target_confirmed is not True or self.clock()>=ticket['expires']
                or not supported(dev) or dev in self.uncertain or build.uncertain(dev)):
            raise ValueError('Fresh matching controller review, target and external mute required')
        results=[]
        with dev._lock:
            current=build.snapshot(dev)
            if build.digest(current)!=ticket['stamp']:raise ValueError('Controller state changed; nothing sent')
            try:
                for op in ticket['ops']:
                    before=build.snapshot(dev)
                    if not build.same(before,current):raise ValueError('Concurrent state change')
                    if build.skip(before,op):
                        verify_display(dev,op)
                        results.append(dict(ok=True,detail='Already verified; no write'));continue
                    frame=op.frame(before);self.guard.check(frame[5]);dev.outp.send(mido.Message('sysex',data=frame[1:-1]))
                    for _ in range(5):
                        self.pause(.15);after=build.snapshot(dev)
                        try:build.expected(before,after,op)
                        except ValueError:continue
                        break
                    else:raise ValueError('Controller write not independently verified; no retry')
                    verify_display(dev,op)
                    current=after;results.append(dict(ok=True,detail=f'{op.kind} verified'))
                if not build.same(build.snapshot(dev),current):raise ValueError('Controller state did not settle')
                return dict(ok=True,stored=False,results=results,detail='Binding verified. Physical pedal direction and global CC mapping remain unverified.')
            except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:
                dev._official33_uncertain=True
                self.uncertain.add(dev)
                return dict(ok=False,stored=False,results=results,detail=str(exc)+'. Keep audio muted; reconnect and inspect. No retry or Undo.')
