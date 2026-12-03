"""Measured existing Amp gain/brightness controls with per-parameter scope.

Editor captures establish III addresses and SET units, not FM9 addresses.
Normal Gain targets only existing MK2 Amp1/model0/channelA. The other five
controls have explicit per-parameter qualification on four measured pairs.
"""
import re
from types import MappingProxyType
from .official33_controls import Control

# In-range editor literals, complete native preservation, independent displays
# and changed/restored editor comparison on exact official33.01 MK2, 2026-11-03.
RELEASED=True
CANDIDATES=MappingProxyType({
 74:Control(58,74,'DISTORT_DRIVE2',0.,10.,10.,safe_low=0.,safe_high=10.,tolerance=.011),
 10:Control(58,10,'DISTORT_BRIGHTCAP',10.,10000.,1000000.,scale='log10',safe_low=10.,safe_high=10000.,tolerance=1.1),
 40:Control(58,40,'DISTORT_BOOST',0.,1.,1.,opcode=0x52,ordinal=True),
 45:Control(58,45,'DISTORT_CUT',0.,1.,1.,opcode=0x52,ordinal=True),
 78:Control(58,78,'DISTORT_FAT',0.,1.,1.,opcode=0x52,ordinal=True),
 39:Control(58,39,'DISTORT_BRIGHT',0.,1.,1.,opcode=0x52,ordinal=True),
})
SWITCH_IDS=frozenset({39,40,45,78})
# No model/channel cross-product and no assumption that every amp has two inputs.
QUALIFIED_CONTEXTS=MappingProxyType({pid:frozenset({(0,0)}) if pid==74
    else frozenset({(0,0),(14,1),(121,2),(267,3)}) for pid in (10,39,40,45,74,78)})
FACTS=MappingProxyType({
 74:('Normal Gain','', 'Normal-input preamp gain on this dual-input model, not a second Amp block or Amp Level.'),
 10:('Bright Cap','pF','Brightness capacitance shaping; preserve the separate Bright switch unless explicitly proposed.'),
 40:('Boost','', 'Preamp input boost; this can increase saturation and loudness, not provide volume limiting.'),
 45:('Cut','', 'Preamp low-frequency cut shaping; not an Output Level change.'),
 78:('Fat','', 'Preamp fullness voicing; preserve other tone controls.'),
 39:('Bright','', 'Bright-circuit engagement; preserve the capacitance unless explicitly proposed.'),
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
                and 0<=raw<=(1 if pid in SWITCH_IDS else 65534))
    if param_id is None:return all(admitted(pid) for pid in CANDIDATES)
    return type(param_id) is int and param_id in CANDIDATES and admitted(param_id)


def reference(param_id):
    if type(param_id) is not int or param_id not in CANDIDATES:raise ValueError('Unknown gain/brightness parameter')
    label,unit,purpose=FACTS[param_id]
    result=dict(label=label,unit=unit,musical_purpose=purpose,
        qualified_contexts=[dict(model=m,channel='ABCD'[ch]) for m,ch in sorted(QUALIFIED_CONTEXTS.get(param_id,()))])
    if param_id in SWITCH_IDS:result.update(allowed_values=[0,1],value_labels={'0':'Off','1':'On'})
    else:result['display_decimals']=1 if param_id==10 else 2
    return result


def display_matches(param_id,text,value):
    if type(param_id) is not int or param_id not in CANDIDATES or type(text) is not str:return False
    ctrl=CANDIDATES[param_id]
    try:ctrl.validate(value)
    except ValueError:return False
    if param_id in SWITCH_IDS:return text.strip().upper()==('ON' if value==1 else 'OFF')
    pattern=r'(-?\d+(?:\.\d+)?)(?:\s+pF)?' if param_id==10 else r'(-?\d+(?:\.\d+)?)'
    match=re.fullmatch(pattern,text.strip())
    return bool(match and abs(float(match[1])-value)<=ctrl.tolerance)
