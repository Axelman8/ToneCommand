"""Measured editor candidates, not an automatic expansion of write rights.

Names reuse FM9 vocabulary, NOT its parameter IDs (53/83/103). The III
addresses47/77/97 and physical float setters were captured on official33.01.
Native complete-state, independent editor and normal SEND acceptance are
required before enabling them for an existing-preset proposal.
"""
from .official33_controls import Control


# Official33.01 MK2 model0/A: captured fifteen editor writes; native nine
# anchors, independent changed/restored editor comparison. The normal
# proposal/GUI/SEND acceptance is recorded separately before publication.
RELEASED=True
CANDIDATES={
 47:Control(58,47,'DISTORT_TRIM',.1,10.,1.,scale='log10',safe_low=.5,safe_high=2.,tolerance=.0011),
 77:Control(58,77,'DISTORT_MVTRIM',.1,10.,1.,scale='log10',safe_low=.5,safe_high=1.5,tolerance=.0011),
 97:Control(58,97,'DISTORT_HITREBLE',-12.,12.,1.,safe_low=-3.,safe_high=3.,tolerance=.011),
}


def qualified(state,channel):
    """Initial candidate scope is existing Amp1/A, model0, MK2 only."""
    from .firmware_identity import RELEASE3301_KEY
    words=state['bulk'].get('58')
    return (RELEASED and state.get('firmware')==RELEASE3301_KEY
        and state.get('variant')=='mk2' and type(channel) is int and channel==0
        and type(words) is list and len(words)==568 and words[0]==0)
