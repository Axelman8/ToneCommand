"""Measured power-amp candidates, gated separately from existing profiles."""
import re
from types import MappingProxyType
from .official33_controls import Control

# Exact official33.01 MK2:36 editor anchors,36 literal native probes,nine
# precise restores and independent changed/restored editor comparisons.
RELEASED=True
CANDIDATES=MappingProxyType({
 24:Control(58,24,'DISTORT_BETA',0.,10.,100.,safe_low=2.,safe_high=4.,tolerance=.011),
 25:Control(58,25,'DISTORT_PRESFREQ',.1,10.,1.,scale='log10',safe_low=.5,safe_high=2.,tolerance=.0011),
 29:Control(58,29,'DISTORT_DEPTHFREQ',50.,500.,1.,scale='log10',safe_low=150.,safe_high=350.,tolerance=.011),
 31:Control(58,31,'DISTORT_MVCAP',1.,1000.,1000000.,scale='log10',safe_low=1.,safe_high=100.,tolerance=.11),
 46:Control(58,46,'DISTORT_XDRIVE',.01,10.,1.,scale='log10',safe_low=1.,safe_high=4.,tolerance=.0011),
 51:Control(58,51,'DISTORT_XFMATCH',.5,2.,1.,scale='log10',safe_low=.5,safe_high=2.,tolerance=.0011),
 127:Control(58,127,'DISTORT_SPKRDCR',.5,2.,1.,scale='log10',safe_low=.5,safe_high=2.,tolerance=.0011),
 114:Control(58,114,'DISTORT_PIEXCURSION',0.,200.,100.,safe_low=50.,safe_high=150.,tolerance=.11),
 94:Control(58,94,'DISTORT_CBTIME',1.,100.,1000.,scale='log10',safe_low=2.,safe_high=10.,tolerance=.011),
})
FACTS=MappingProxyType({
 24:('Negative Feedback','',2,'Power-amp feedback response and damping; preserve separate NFB Compensation.'),
 25:('Presence Frequency','',3,'Dimensionless presence-frequency control, not a literal frequency in Hz.'),
 29:('Depth Frequency','Hz',2,'Power-amp depth frequency; preserve the separate Depth amount.'),
 31:('Master Vol Cap','pF',1,'Master-volume capacitor shaping, not the Master Volume knob or Output level.'),
 46:('XFormer Drive','',3,'Transformer-drive response; not Amp Level or a loudness limiter.'),
 51:('XFormer Matching','',3,'Transformer matching; preserve transformer drive and speaker impedance.'),
 127:('Speaker Impedance','',3,'Dimensionless speaker impedance control, not an ohm value or an IR selection.'),
 114:('PI Bias Excursion','%',1,'Phase-inverter bias excursion; preserve preamp and power-tube bias settings.'),
 94:('Cathode Time Const','ms',2,'Cathode response time in milliseconds; preserve separate cathode resistance.'),
})
QUALIFIED_CONTEXTS=MappingProxyType({pid:frozenset({(0,0)}) for pid in CANDIDATES})


def qualified(state,channel,*,param_id=None):
    from . import firmware_policy
    words=state['bulk'].get('58')
    if (not RELEASED or state.get('variant')!='mk2'
            or type(channel) is not int or channel not in range(4)
            or type(words) is not list or len(words)!=568 or type(words[channel*142]) is not int):return False
    pair=(words[channel*142],channel)
    def admitted(pid):
        raw=words[channel*142+pid]
        return (pair in QUALIFIED_CONTEXTS.get(pid,()) and type(raw) is int and 0<=raw<=65534
            and firmware_policy.amp_parent(state.get('firmware'),state.get('variant'),pid) is not None)
    if param_id is None:return all(admitted(pid) for pid in CANDIDATES)
    return type(param_id) is int and param_id in CANDIDATES and admitted(param_id)


def reference(param_id):
    if type(param_id) is not int or param_id not in CANDIDATES:raise ValueError('Unknown power-amp control')
    label,unit,decimals,purpose=FACTS[param_id]
    return dict(label=label,unit=unit,display_decimals=decimals,musical_purpose=purpose,
        qualified_contexts=[dict(model=m,channel='ABCD'[ch]) for m,ch in sorted(QUALIFIED_CONTEXTS.get(param_id,()))])


def display_matches(param_id,text,value):
    if type(param_id) is not int or param_id not in CANDIDATES or type(text) is not str:return False
    ctrl=CANDIDATES[param_id]
    try:ctrl.validate(value)
    except ValueError:return False
    unit=FACTS[param_id][1]
    match=re.fullmatch(r'(-?\d+(?:\.\d+)?)(?:\s+'+re.escape(unit)+r')?' if unit else r'(-?\d+(?:\.\d+)?)',text.strip())
    return bool(match and abs(float(match[1])-value)<=ctrl.tolerance)
