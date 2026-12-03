"""Measured existing preamp controls with explicit model/channel scope."""
import re
from types import MappingProxyType
from .official33_controls import Control

# Official33.01 MK2:39 literal native checks, exact original-state restore
# and independent editor comparison of all10 changed/restored controls.
# Further23 B/C/D control pairs:89 native checks,23 precise restores and
# ordinary independent comparison of all40 preamp fields in both states.
# Normal selected-AI/review/SEND acceptance is recorded separately.
RELEASED=True
CANDIDATES=MappingProxyType({
 122:Control(58,122,'DISTORT_BOOSTLVL',0.,24.,1.,safe_low=6.,safe_high=18.,tolerance=.011),
 105:Control(58,105,'DISTORT_SATDRIVE',1.,10.,1.,safe_low=2.,safe_high=6.,tolerance=.0011),
 6:Control(58,6,'DISTORT_HPFREQ',10.,1000.,1.,scale='log10',safe_low=10.,safe_high=200.,tolerance=.11),
 48:Control(58,48,'DISTORT_HARDNESS2',0.,10.,10.,safe_low=2.,safe_high=4.,tolerance=.011),
 67:Control(58,67,'DISTORT_FEEDFWDFREQ1',400.,40000.,1.,scale='log10',safe_low=10000.,safe_high=40000.,tolerance=1.1),
 66:Control(58,66,'DISTORT_FEEDFWDFREQ2',400.,40000.,1.,scale='log10',safe_low=10000.,safe_high=40000.,tolerance=1.1),
 42:Control(58,42,'DISTORT_OFFSET2',-1.,1.,1.,safe_low=.125,safe_high=.175,tolerance=.00051),
 106:Control(58,106,'DISTORT_TRIODE2RATIO',0.,200.,100.,safe_low=50.,safe_high=100.,tolerance=.11),
 8:Control(58,8,'DISTORT_TONEFREQ',200.,2000.,1.,scale='log10',safe_low=500.,safe_high=1000.,tolerance=.11),
 96:Control(58,96,'DISTORT_PRESAG',0.,1.,1.,opcode=0x52,ordinal=True),
})
FACTS=MappingProxyType({
 122:('Boost Level','dB',2,'Input boost level, not output attenuation. Preserve the separate Boost switch.'),
 105:('Saturation Drive','',3,'Saturation-circuit drive. Preserve the saturation mode; this is not the main Gain knob.'),
 6:('Low Cut Frequency','Hz',1,'Preamp low-frequency filtering for body and tightness, not post-cab EQ.'),
 48:('Tube Hardness','',2,'Preamp tube response shaping, not power-amp hardness or output level.'),
 67:('Triode 1 Plate Freq','Hz',1,'First preamp stage plate-frequency shaping; preserve the second stage.'),
 66:('Triode 2 Plate Freq','Hz',1,'Second preamp stage plate-frequency shaping; preserve the first stage.'),
 42:('Preamp Bias','',3,'Preamp-stage bias shaping, not power-amp tube bias.'),
 106:('Preamp Bias Excursion','%',1,'Preamp bias excursion depth; preserve its separate mode and timing.'),
 8:('Tonestack Freq','Hz',1,'Tonestack frequency scaling; preserve its type, location and EQ knobs.'),
 96:('Preamp Sag','',0,'Preamp sag engagement, distinct from power-supply sag and Amp bypass.'),
})
# Explicit per-control pairs. Channel/model lists must never form a cross-product.
# Additional B/C/D pairs require their own complete-state native and independent
# changed/restored checks; intentionally excluded defaults retain their state.
QUALIFIED_CONTEXTS=MappingProxyType({
 122:frozenset({(0,0),(14,1),(121,2),(267,3)}),
 105:frozenset({(0,0),(14,1),(121,2),(267,3)}),
 6:frozenset({(0,0),(14,1),(121,2),(267,3)}),
 48:frozenset({(0,0),(14,1),(121,2),(267,3)}),
 67:frozenset({(0,0),(14,1),(121,2)}),
 66:frozenset({(0,0),(14,1),(121,2),(267,3)}),
 42:frozenset({(0,0)}),
 106:frozenset({(0,0),(14,1),(267,3)}),
 8:frozenset({(0,0),(14,1)}),
 96:frozenset({(0,0),(14,1),(121,2),(267,3)}),
})


def qualified(state,channel,*,param_id=None):
    from . import firmware_policy
    words=state['bulk'].get('58')
    if (not RELEASED or state.get('variant')!='mk2'
            or type(channel) is not int or channel not in range(4)
            or type(words) is not list or len(words)!=568 or type(words[channel*142]) is not int):return False
    pair=(words[channel*142],channel)
    def admitted(pid):
        raw=words[channel*142+pid]
        return (pair in QUALIFIED_CONTEXTS.get(pid,()) and type(raw) is int
                and firmware_policy.amp_parent(state.get('firmware'),state.get('variant'),pid) is not None
                and 0<=raw<=(1 if CANDIDATES[pid].ordinal else 65534))
    if param_id is None:return all(admitted(pid) for pid in CANDIDATES)
    return type(param_id) is int and param_id in CANDIDATES and admitted(param_id)


def reference(param_id):
    if type(param_id) is not int or param_id not in CANDIDATES:raise ValueError('Unknown preamp parameter')
    label,unit,decimals,purpose=FACTS[param_id]
    result=dict(label=label,unit=unit,musical_purpose=purpose,
        qualified_contexts=[dict(model=m,channel='ABCD'[ch]) for m,ch in sorted(QUALIFIED_CONTEXTS.get(param_id,()))])
    if param_id==96:result.update(allowed_values=[0,1],value_labels={'0':'Off','1':'On'})
    else:result['display_decimals']=decimals
    return result


def display_matches(param_id,text,value):
    if type(param_id) is not int or param_id not in CANDIDATES or type(text) is not str:return False
    ctrl=CANDIDATES[param_id]
    try:ctrl.validate(value)
    except ValueError:return False
    if param_id==96:return text.strip().upper()==('ON' if value==1 else 'OFF')
    unit=FACTS[param_id][1]
    pattern=r'(-?\d+(?:\.\d+)?)(?:\s+'+re.escape(unit)+r')?' if unit else r'(-?\d+(?:\.\d+)?)'
    match=re.fullmatch(pattern,text.strip())
    return bool(match and abs(float(match[1])-value)<=ctrl.tolerance)
