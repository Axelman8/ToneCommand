"""Typed candidates for the official33.01 bounded guitar route.

Pure codecs, not transport permissions. A release needs current native,
independent editor and normal review/SEND acceptance. Never alias a firmware.
"""
from dataclasses import dataclass
import math
import struct

from fm9 import protocol as shared
from . import protocol, fw33_profile
from .evidence import AXE_FX_III_PARAM_DEFINITIONS

# MK2 native component, independent editor and actual AI/GUI/SEND acceptance.
# Chassis memory operations and other firmware identities remain separate.
RELEASED = True
# Owner-selected final preset level, separate from quiet construction staging.
OUTPUT_STAGING_DB = -18.
OUTPUT_FINAL_DB = -6.
NODES = (37,94,118,46,58,62,78,70,66,50,54,110,102,42)
LABELS = ('Input 1','Wah 1','Drive 1','Compressor 1','Amp 1','Cab 1',
          'Chorus 1','Delay 1','Reverb 1','Graphic EQ 1','Parametric EQ 1',
          'Pitch 1','Volume/Pan 1','Output 1')
STRIDES = {37:10,94:25,118:44,46:37,58:142,62:106,78:32,70:89,
           66:71,50:20,54:33,110:116,102:15,42:26}
BYPASS = {94:12,118:7,46:9,58:28,62:32,78:15,70:22,66:22,
          50:18,54:24,110:44,102:3}
FAMILIES = {'DISTORT':58,'WAH':94,'FUZZ':118,'COMP':46,'CHORUS':78,
            'DELAY':70,'REVERB':66,'GEQ':50,'PEQ':54,'PITCH':110,'OUTPUT':42}
MODELS = {94:(0,2,'Cry Babe'),118:(0,8,'T808 Mod'),46:(12,0,'Modern VCA Compressor'),
          62:(31,0,'Legacy'),78:(0,3,'Analog Stereo'),70:(0,0,'Digital Mono'),
          66:(0,0,'Room: Small Room'),50:(15,4,'10 Band Variable Q'),
          110:(0,9,'Advanced Whammy'),102:(2,2,'Volume')}


@dataclass(frozen=True)
class Control:
    eid:int
    pid:int
    name:str
    low:float
    high:float
    divisor:float
    opcode:int=9
    scale:str='linear'
    safe_low:float|None=None
    safe_high:float|None=None
    tolerance:float=.051
    ordinal:bool=False

    @property
    def raw_tolerance(self):return 0 if self.ordinal else 1

    def validate(self,value):
        if (type(value) not in (int,float) or not math.isfinite(value)
                or not self.low<=value<=self.high
                or (self.safe_low is not None and value<self.safe_low)
                or (self.safe_high is not None and value>self.safe_high)):
            raise ValueError('Value outside the bounded official control: '+self.name)
        if self.name in ('COMP_AUTO_MAKEUP','COMP_AUTO_ATT_REL') and value!=0:
            raise ValueError('Only manual compressor modes are admitted')
        if self.ordinal and value!=int(value):raise ValueError('Discrete control requires an integer value')
        return value

    def frame(self,value):
        value=self.validate(value)
        if self.eid==58 and self.pid!=21:
            value=struct.unpack('<f',struct.pack('<f',value))[0]
        return protocol.param_frame(self.eid,self.pid,value/self.divisor,opcode=self.opcode)

    def raw(self,value):
        self.validate(value)
        if self.name in ('COMP_AUTO_MAKEUP','COMP_AUTO_ATT_REL'):
            return 0
        if self.ordinal:return int(value)
        return round(shared.display_to_normalized(value,self.low,self.high,self.scale)*65534)


def _controls():
    result={}
    definitions=fw33_profile.definitions(AXE_FX_III_PARAM_DEFINITIONS)
    for family,eid in FAMILIES.items():
        for name in fw33_profile.NAMES[family]:
            d=definitions[family][name]
            lo,hi=None,None
            if name.endswith('_LEVEL'):
                lo,hi=(-60.,-12.) if eid==58 else (-20.,0.) if eid==46 else (-60.,0.)
            if eid==118 and name=='FUZZ_LEVEL':lo,hi=0.,3.
            if name=='DELAY_FEED':lo,hi=0.,35.
            if name in ('DELAY_MIX','CHORUS_MIX','REVERB_MIX'):lo,hi=0.,50.
            if eid==42:lo,hi=-60.,OUTPUT_FINAL_DB
            result[eid,d['pid']]=Control(eid,d['pid'],name,d['min'],d['max'],
                d.get('set_divisor') or 1.,int(d['set_opcode'],16),
                d.get('scale','linear'),lo,hi,d.get('display_tolerance') or .051,
                ordinal=d.get('kind')=='enum')
    result[102,0]=Control(102,0,'VOLUME',0.,10.,10.)
    result[102,6]=Control(102,6,'VOLUME_LEVEL',-80.,20.,1.,safe_low=-60.,safe_high=0.)
    result[110,3]=Control(110,3,'PITCH_CONTROL',0.,100.,100.)
    result[110,15]=Control(110,15,'PITCH_START',-24.,24.,1.,safe_low=0.,safe_high=12.,ordinal=True)
    result[110,16]=Control(110,16,'PITCH_STOP',-24.,24.,1.,safe_low=0.,safe_high=12.,ordinal=True)
    result[110,38]=Control(110,38,'PITCH_MIX',0.,100.,100.)
    return result


CONTROLS = _controls()


def control(eid,pid):
    if type(eid) is not int or type(pid) is not int or (eid,pid) not in CONTROLS:
        raise ValueError('Unmeasured official control address')
    return CONTROLS[eid,pid]


def model_frame(eid,value):
    if type(eid) is not int or type(value) is not int:
        raise ValueError('Typed model address required')
    if eid==58:
        if value not in range(336):raise ValueError('Unknown amplifier ordinal')
        pid=0
    elif eid in MODELS and value==MODELS[eid][1]:pid=MODELS[eid][0]
    else:raise ValueError('Unmeasured effect model')
    return protocol.param_frame(eid,pid,value,opcode=9)


def bypass_frame(eid,value):
    if type(eid) is not int or eid not in BYPASS or type(value) is not bool:
        raise ValueError('Typed measured bypass required')
    return protocol.param_frame(eid,BYPASS[eid],int(value),opcode=9)


def channel_frame(eid,value):
    if type(eid) is not int or eid not in NODES or type(value) is not int or value not in range(4):
        raise ValueError('Measured first block and channel A-D required')
    return protocol.envelope(1,[22,0,eid,0,0,0,value,0,0,0,0,0,0,0,0])


def scene_frame(number):
    if type(number) is not int or number not in range(1,9):
        raise ValueError('Scene1-8 required')
    return protocol.envelope(1,[36,0,0,0,1,0,number-1,0,0,0,0,0,0,0,0])


def tempo_frame(eid):
    if type(eid) is not int or eid not in (70,78):
        raise ValueError('Only measured Delay/Chorus Tempo NONE')
    return protocol.param_frame(eid,9 if eid==70 else 3,0,opcode=9)


def cab_frame(pid,value):
    if type(pid) is not int or type(value) not in (int,float) or not math.isfinite(value):
        raise ValueError('Typed cabinet address required')
    if pid==0 and type(value) is int and value in range(4):wire=value
    elif pid==4 and type(value) is int and value in range(1024):wire=value
    elif pid in range(8,12) and -40<=value<=0:wire=value
    elif pid in range(12,16) and -100<=value<=100:wire=value/100
    elif pid in range(24,28) and type(value) is int and value in (0,1):wire=value
    elif pid==28 and -60<=value<=0:wire=value
    else:raise ValueError('Unmeasured cabinet operation')
    return protocol.param_frame(62,pid,wire,opcode=9)


def cab_raw(pid,value):
    cab_frame(pid,value)
    if pid in (0,4) or pid in range(24,28):return int(value)
    lo,hi=(-40,0) if pid in range(8,12) else (-100,100) if pid in range(12,16) else (-80,20)
    return round(shared.display_to_normalized(value,lo,hi)*65534)


def cab_tolerance(pid):return 0 if pid in (0,4) or pid in range(24,28) else 1


def grid(connected=False):
    return [dict(row=0,col=i,effect_id=e,is_shunt=False,cable_in_mask=2 if i and connected else 0)
            for i,e in enumerate(NODES)]
