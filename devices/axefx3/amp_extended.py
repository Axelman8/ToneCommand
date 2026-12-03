"""Measured editor candidates, not an automatic expansion of write rights.

Names reuse FM9 vocabulary, NOT its parameter IDs (53/83/103). The III
addresses47/77/97 and physical float setters were captured on official33.01.
Native complete-state, independent editor and normal SEND acceptance are
required before enabling them for an existing-preset proposal.
"""
from types import MappingProxyType
from .official33_controls import Control


# Official33.01 MK2: model0/A,14/B,121/C,267/D each have editor anchors,
# native complete-state/display checks and independent changed/restored
# comparison. Normal proposal/SEND acceptance is recorded separately.
RELEASED=True
CANDIDATES=MappingProxyType({
 47:Control(58,47,'DISTORT_TRIM',.1,10.,1.,scale='log10',safe_low=.5,safe_high=2.,tolerance=.0011),
 77:Control(58,77,'DISTORT_MVTRIM',.1,10.,1.,scale='log10',safe_low=.5,safe_high=1.5,tolerance=.0011),
 97:Control(58,97,'DISTORT_HITREBLE',-12.,12.,1.,safe_low=-3.,safe_high=3.,tolerance=.011),
})
# Explicit (model ordinal, channel index) pairs, independently per control.
# Do not turn two separately measured pairs into a Cartesian product.
QUALIFIED_CONTEXTS=MappingProxyType({
 pid:frozenset({(0,0),(14,1),(121,2),(267,3)}) for pid in CANDIDATES
})
FACTS=MappingProxyType({
 47:('Input Trim','', 'Preamp input-drive adjustment; it is not Output Level.'),
 77:('Master Vol Trim','', 'Power-amp drive scaling; preserve the separate Amp Level.'),
 97:('High Treble','dB','Upper-frequency voicing; preserve other EQ and output levels.'),
})


def qualified(state,channel,*,param_id=None):
    """Only explicitly measured control/model/channel pairs on exact MK2 FW."""
    from . import firmware_policy
    words=state['bulk'].get('58')
    if (not RELEASED
            or state.get('variant')!='mk2' or type(channel) is not int or channel not in range(4)
            or type(words) is not list or len(words)!=568):return False
    model=words[channel*142]
    if type(model) is not int:return False
    if param_id is None:
        return all((model,channel) in QUALIFIED_CONTEXTS.get(pid,())
            and firmware_policy.amp_parent(state.get('firmware'),state.get('variant'),pid)
            for pid in CANDIDATES)
    return (type(param_id) is int and param_id in CANDIDATES
            and (model,channel) in QUALIFIED_CONTEXTS.get(param_id,())
            and firmware_policy.amp_parent(state.get('firmware'),state.get('variant'),param_id) is not None)


def reference(param_id):
    """Sanitized scope facts for planning/review, never a device permission."""
    if type(param_id) is not int or param_id not in CANDIDATES:
        raise ValueError('Unknown extended Amp parameter')
    label,unit,purpose=FACTS[param_id]
    return dict(label=label,unit=unit,musical_purpose=purpose,
        qualified_contexts=[dict(model=model,channel='ABCD'[channel])
            for model,channel in sorted(QUALIFIED_CONTEXTS.get(param_id,()))])
