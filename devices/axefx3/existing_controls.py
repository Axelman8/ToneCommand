"""Model/channel-qualified scalar edit surface, never opaque block coercion."""
from dataclasses import replace
from fm9.protocol import normalized_to_display
from . import official33_controls as c,amp_catalog,amp_extended,amp_gain_color,amp_preamp,amp_power

AMP_EXTENSIONS=(amp_extended,amp_gain_color,amp_preamp,amp_power)


def amp_extension(eid,pid):
    if type(eid) is not int or eid!=58 or type(pid) is not int:return None
    matches=[extension for extension in AMP_EXTENSIONS if pid in extension.CANDIDATES]
    if len(matches)>1:raise ValueError('Ambiguous extended Amp address')
    return matches[0] if matches else None

# Released only after native preservation, display and independent editor checks.
# MK2/native full-state+display and fresh Axe-Edit changed/restored values,
# 2026-11-01. Only existing Medium Plate, Time and Level; no model/channel write.
REVERB2_MODEL10_RELEASED=True


def reverb_candidate(pid):
    if type(pid) is not int or pid not in (1,14):raise ValueError('Only candidate Reverb2 Time and Level')
    return replace(c.control(66,pid),eid=67,**(dict(safe_high=10.) if pid==1 else {}))


def control(eid,pid):
    extension=amp_extension(eid,pid)
    if extension is not None:
        if not extension.RELEASED:raise ValueError('Extended Amp controls are not qualified')
        return extension.CANDIDATES[pid]
    if eid==67:
        if not REVERB2_MODEL10_RELEASED:raise ValueError('Existing Reverb2 profile is not qualified')
        return reverb_candidate(pid)
    if eid in (37,42) or (eid,pid)==(58,21):raise ValueError('Existing Input/Output and Amp Level are preserved')
    if (eid,pid) in ((94,5),(110,3),(102,0)):
        raise ValueError('Existing expression positions and bindings are preserved')
    ctrl=c.control(eid,pid)
    bounds={'REVERB_TIME':(.1,10.),'DELAY_TIME':(1.,2000.),'CHORUS_RATE':(.1,10.),
        'FUZZ_LEVEL':(0.,2.5),'COMP_THRESH':(-60.,0.),'COMP_RATIO':(1.,10.),
        'COMP_ATTACK':(.1,100.),'COMP_RELEASE':(2.,2000.),'GEQ_Q':(.1,10.),
        'WAH_FREQMIN':(100.,1000.),'WAH_FREQMAX':(500.,5000.),'WAH_LOWCUT':(20.,2000.)}
    if ctrl.name in bounds:
        lo,hi=bounds[ctrl.name]
        ctrl=replace(ctrl,safe_low=max(lo,ctrl.safe_low if ctrl.safe_low is not None else ctrl.low),
            safe_high=min(hi,ctrl.safe_high if ctrl.safe_high is not None else ctrl.high))
    if eid==50 and pid in range(10) or eid==54 and pid in range(10,15):
        ctrl=replace(ctrl,safe_low=-12.,safe_high=6.)
    if eid==50 and pid==16:ctrl=replace(ctrl,safe_low=.1,safe_high=10.)
    return ctrl


def stride(eid):return 71 if eid==67 and REVERB2_MODEL10_RELEASED else c.STRIDES[eid]


def model_supported(now,eid,channel,*,param_id=None):
    extension=amp_extension(eid,param_id)
    if extension is not None and not extension.qualified(now,channel,param_id=param_id):
        return False
    if extension is None and param_id is not None:
        from . import firmware_policy,firmware_identity
        if (now.get('firmware')==firmware_identity.RELEASE3302_KEY
                and not firmware_policy.numeric_allowed(now['firmware'],now.get('variant'),eid,param_id)):
            return False
    words=now['bulk'].get(str(eid))
    if not words:return False
    block=next((b for b in now['status'] if b['effect_id']==eid),None)
    if block is None or block['channels_supported']!=4:return False
    if eid==67:return REVERB2_MODEL10_RELEASED and len(words)==284 and words[channel*71]==10
    if eid not in c.STRIDES or len(words)!=c.STRIDES[eid]*4:return False
    if eid==58:return words[channel*142] in range(len(amp_catalog.roster(amp_catalog.FIRMWARE)))
    if eid==54:return words[channel*33+15:channel*33+20]==[0]*5
    if eid not in c.MODELS:return False
    pid,model,_=c.MODELS[eid]
    return words[channel*c.STRIDES[eid]+pid]==model


def value(now,ctrl,channel):
    raw=now['bulk'][str(ctrl.eid)][channel*stride(ctrl.eid)+ctrl.pid]
    return int(raw) if ctrl.ordinal else normalized_to_display(raw/65534,ctrl.low,ctrl.high,ctrl.scale)


def available(now,maps):
    result=[]
    addresses=list(c.CONTROLS)+([(67,1),(67,14)] if REVERB2_MODEL10_RELEASED else [])
    for extension in AMP_EXTENSIONS:
        if extension.RELEASED:addresses.extend((58,pid) for pid in extension.CANDIDATES)
    for eid,pid in addresses:
        try:ctrl=control(eid,pid)
        except ValueError:continue
        for channel in range(4):
            affected=[m['scene'] for m in maps if any(b['effect_id']==eid and b['channel']==channel for b in m['status'])]
            audible=[m['scene'] for m in maps if any(b['effect_id']==eid and b['channel']==channel and not b['bypassed'] for b in m['status'])]
            if not affected or not model_supported(now,eid,channel,param_id=pid):continue
            # An allocated target stays owned even with Source1 NONE. Unknown
            # Source2/operation/curve semantics are not permission to overwrite it.
            if any(w[8:10]==[eid,pid] for w in now['modifiers']):continue
            if eid in (70,78) and pid==2 and now['bulk'][str(eid)][channel*stride(eid)+(9 if eid==70 else 3)]!=0:continue
            current=value(now,ctrl,channel)
            # Preserve a wet-only branch's dry/wet architecture; do not re-mix it.
            if ctrl.name in ('DELAY_MIX','REVERB_MIX') and current>=99.99:continue
            model=now['bulk'][str(eid)][channel*stride(eid)+(c.MODELS[eid][0] if eid in c.MODELS else 0)]
            model_name=amp_catalog.roster(amp_catalog.FIRMWARE).get(model,'Unknown') if eid==58 else 'Plate: Medium Plate' if eid==67 else c.MODELS.get(eid,(0,0,'Measured PEQ'))[2]
            extension=amp_extension(eid,pid)
            facts=extension.reference(pid) if extension is not None else {}
            result.append(dict(effect_id=eid,channel='ABCD'[channel],parameter=ctrl.name,param_id=pid,
                model=model_name,
                current=current,minimum=ctrl.safe_low if ctrl.safe_low is not None else ctrl.low,
                maximum=ctrl.safe_high if ctrl.safe_high is not None else ctrl.high,
                affected_scenes=affected,active_scenes=audible,**facts))
    return result
