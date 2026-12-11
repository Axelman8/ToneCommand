"""Current factual Drive roster and separately gated measured guitar models.

Catalog availability is not write approval. No raw model or parameter API.
"""
from copy import deepcopy
from dataclasses import dataclass
from importlib.resources import files
import hashlib,json

from . import firmware_identity,protocol,official33_controls as c

RELEASED=True
# Exact MK2 child: five models/A-D,80 independent editor values,11December2026.
# Normal application acceptance and final integration are separate checks.
RELEASE3302=True
MODELS=frozenset({0,1,6,8,15})
KNOBS={0:('Distortion','Filter'),1:('Sustain','Tone'),6:('Drive','Tone'),
       8:('Drive','Tone'),15:('Gain','Tone')}


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate current Drive catalog key')
        result[key]=value
    return result


def catalog():
    text=files('devices.axefx3').joinpath('data','official3301_drive_models.json').read_text(encoding='utf-8')
    if len(text)>16_384:raise ValueError('Oversize current Drive roster')
    data=json.loads(text,object_pairs_hook=_unique)
    if (type(data) is not dict or set(data)!=set(('firmware','model_byte','selector_pid','stride','cache_sha256','source','models'))
            or data['firmware']!=firmware_identity.RELEASE3301_KEY or data['model_byte']!=16
            or data['selector_pid']!=0 or data['stride']!=44
            or data['cache_sha256']!='f8c3ad6d08a265da95b6ef36f385c1330152dc7336fcddf94a75582d3d2a54ac'
            or type(data['models']) is not dict or set(data['models'])!={str(n) for n in range(87)}
            or any(type(name) is not str or not 1<=len(name)<=64 or not name.isascii()
                   or any(ord(ch)<32 for ch in name) for name in data['models'].values())
            or len(set(data['models'].values()))!=87
            or data['models']['0']!='Rat Distortion' or data['models']['8']!='T808 Mod'
            or data['models']['86']!='Swedish Metal'):
        raise ValueError('Current Drive catalog is incomplete or inconsistent')
    if hashlib.sha256(json.dumps(data['models'],sort_keys=True,separators=(',',':')).encode()).hexdigest()!='eb8bb24ecc05ac2868dcd308eac3d40a4e25dc3b276e7e0fec97a8b17693d2fc':
        raise ValueError('Current Drive ordinal/name mapping differs')
    return {int(n):name for n,name in data['models'].items()}


def qualified(firmware,variant):
    return (RELEASED is True and variant=='mk2' and
        (firmware==firmware_identity.RELEASE3301_KEY or
         RELEASE3302 is True and firmware==firmware_identity.RELEASE3302_KEY))


def choices(reg):
    if not qualified(reg.firmware,getattr(reg,'hardware_variant',None)):return {8:'T808 Mod'}
    return {n:name for n,name in catalog().items() if n in MODELS}


def reference(reg):
    """Model-specific knob names, not additional parameter/write permissions."""
    return [dict(model=name,gain_label=KNOBS[n][0],tone_label=KNOBS[n][1],
                 level_unit='knob 0-10',level_ceiling=2.5)
            for n,name in choices(reg).items()]


def _target(state):
    if not qualified(state.get('firmware'),state.get('variant')):
        raise ValueError('New Drive models are not qualified on this firmware/chassis')
    blocks=[b for b in state['status'] if b['effect_id']==118]
    out=[b for b in state['status'] if b['effect_id']==42]
    if (len(blocks)!=1 or blocks[0]['channels_supported']!=4 or not blocks[0]['bypassed']
            or type(blocks[0]['channel']) is not int or blocks[0]['channel'] not in range(4)
            or len(out)!=1 or out[0]['channel']!=0 or out[0]['bypassed']
            or len(state['bulk'].get('118',()))!=176
            or abs(state['bulk']['42'][12]-c.control(42,12).raw(-18.))>1):
        raise ValueError('Drive requires a complete bypassed channel and quiet Output A')
    return blocks[0]['channel']*44


@dataclass(frozen=True)
class Model:
    ordinal:int

    def frame(self,state):
        base=_target(state)
        if (type(self.ordinal) is not int or self.ordinal not in MODELS
                or state['bulk']['118'][base] not in catalog()
                or state['bulk']['118'][base+3]!=0
                or any(w[8:10]==[118,0] for w in state['modifiers'])):
            raise ValueError('Measured Drive ordinal, quiet Level and unowned selector required')
        return protocol.param_frame(118,0,self.ordinal,opcode=9)


@dataclass(frozen=True)
class Scalar:
    pid:int
    value:float

    def control(self,state):
        base=_target(state)
        if (type(self.pid) is not int or self.pid not in (1,2,3,4)
                or state['bulk']['118'][base] not in MODELS
                or any(w[8:10]==[118,self.pid] for w in state['modifiers'])):
            raise ValueError('Measured Drive control/model and no modifier ownership required')
        ctrl=c.control(118,self.pid);ctrl.validate(self.value)
        if self.pid==3 and self.value>2.5:raise ValueError('Drive Level knob exceeds the host build ceiling')
        if state['bulk']['118'][base+3]!=0 and not (self.pid==3 and self.value==0):
            raise ValueError('Drive must be quiet before voicing or final Level')
        return ctrl

    def frame(self,state):return self.control(state).frame(self.value)


def expected(before,after,operation):
    from . import official33_build as build
    base=_target(before);wanted=deepcopy(before)
    operation.frame(before)
    if isinstance(operation,Model):
        if after['bulk']['118'][base]!=operation.ordinal:raise ValueError('Drive model readback differs')
        wanted['bulk']['118'][base:base+44]=after['bulk']['118'][base:base+44]
    else:
        ctrl=operation.control(before);actual=after['bulk']['118'][base+ctrl.pid]
        if abs(actual-ctrl.raw(operation.value))>ctrl.raw_tolerance:raise ValueError('Drive scalar readback differs')
        wanted['bulk']['118'][base+ctrl.pid]=actual
    if not build.same(wanted,after):raise ValueError('Drive write changed an unrequested observed surface')
    if not next(b['bypassed'] for b in after['status'] if b['effect_id']==118):
        raise ValueError('Drive model or scalar changed bypass state')


def display(dev,scalar):
    from . import official33_build as build
    from .official33_ops import Operation
    build.verify_display(dev,Operation('param',118,scalar.pid,scalar.value))
