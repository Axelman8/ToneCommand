"""Shared Cab1/A Dyna-Cab build vocabulary and closed typed-operation checks.

No transport, installation or raw client frames. Other Cab channels are not
qualified by this first build scope. All requested voices share this setup.
"""
from copy import deepcopy
import hashlib
import re
import time
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import dynacab_map as mapping


class DynaCab(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)
    source:Literal['dynacab']
    cabinet:Annotated[str,Field(min_length=1,max_length=120)]
    microphone:Literal['Condenser','Ribbon','Dynamic 1','Dynamic 2']
    position:Annotated[float,Field(ge=0,le=10,allow_inf_nan=False,strict=True)]
    distance_cm:Annotated[float,Field(ge=0,le=24,allow_inf_nan=False,strict=True)]

    @model_validator(mode='after')
    def captured_domain(self):
        mapping.cabinet_ordinal(self.cabinet)
        mapping.CONTROLS['position'].check(self.position)
        mapping.CONTROLS['distance'].check(self.distance_cm)
        return self


def supported(reg):
    return reg.firmware==mapping.FIRMWARE and getattr(reg,'hardware_variant',None)=='mk2'


def supported_state(state):
    identity=state.get('identity')
    return (state.get('firmware')==mapping.FIRMWARE and state.get('variant')=='mk2'
            and type(identity) in (tuple,list) and 8<=len(identity)<=256
            and all(type(b) is int and 0<=b<=127 for b in identity)
            and hashlib.sha256(bytes(identity)).hexdigest()==mapping.IDENTITY_SHA256)


def shared(voices):
    selected=[v.cab for v in voices if type(v.cab) is DynaCab]
    if not selected:return None
    if len(selected)!=len(voices) or any(c!=selected[0] for c in selected):
        raise ValueError('This Dyna-Cab build shares one Cab1/A setup across all scenes. Use the same Dyna-Cab and mic settings for every voice, or use Legacy IRs; mixed/different Dyna setups require a separate qualification.')
    return selected[0]


def choice(cab):
    ordinal=mapping.cabinet_ordinal(cab.cabinet)
    return dict(channel='A',side='IR1',source='dynacab',name=mapping.CABINETS[ordinal],
        microphone=cab.microphone,mic_position=cab.position,distance_cm=cab.distance_cm,
        position=f'{cab.microphone}, position {cab.position:g}/10, distance {cab.distance_cm:g} cm; shared Cab A')


def reference(reg):
    if not supported(reg):return dict(available=False)
    return dict(available=True,source='dynacab',cabinets=list(mapping.CABINETS),
        microphones=list(mapping.MICROPHONES),position=dict(minimum=0,maximum=10,step=.01,ends=['Cap','Edge']),
        distance_cm=dict(minimum=0,maximum=24,step=.01),
        scope='One shared Cab1/A/IR1 setup for all voices/scenes. All voice.cab objects must be identical Dyna-Cab objects. No mixed Legacy/Dyna voices, other slots or pack installation.')


def _row(pid):
    found=[(key,row) for key,row in mapping.CONTROLS.items() if type(pid) is int and row.word==pid]
    if len(found)!=1:raise ValueError('Only the five qualified Cab1/A/IR1 controls')
    return found[0]


def checked(state,pid,value):
    key,row=_row(pid)
    edit=mapping.DynaCabEdit(state['preset'][0],key,value)
    if not supported_state(state):raise ValueError('Dyna-Cab build requires exact measured MK2 firmware')
    blocks=[b for b in state['status'] if b['effect_id']==62]
    words=state['bulk'].get('62')
    if (len(blocks)!=1 or blocks[0]['channel']!=0 or blocks[0]['bypassed'] is not True
            or words is None or len(words)!=424 or words[31] not in (0,1)
            or (key!='mode' and words[31]!=1)):
        raise ValueError('Only bypassed Cab1/A and a known mode during construction')
    from . import official33_controls as controls
    output=[b for b in state['status'] if b['effect_id']==42]
    if (len(output)!=1 or output[0]['channel']!=0 or '42' not in state['bulk']
            or state['bulk']['42'][12]>controls.control(42,12).raw(controls.OUTPUT_STAGING_DB)+1):
        raise ValueError('Quiet Output A staging must precede Dyna-Cab transitions')
    if any(w[8]==62 and w[9] in (31,85,89,93,97) for w in state['modifiers']):
        raise ValueError('Dyna-Cab control or dependency is modifier-owned')
    return edit


def expected(before,after,pid,value):
    edit=checked(before,pid,value)
    actual=after['bulk']['62'][pid]
    if abs(actual-edit.row.expected_word(value))>(0 if edit.row.labels else 1):
        raise ValueError('Dyna-Cab addressed word did not verify')
    wanted=deepcopy(before);wanted['bulk']['62'][pid]=actual
    if after!=wanted:raise ValueError('Unrequested state changed during Dyna-Cab write')


def verify_display(dev,pid,value):
    key,row=_row(pid);row.check(value)
    for _ in range(3):
        text=dev.read_display_text(62,pid)
        if row.labels:
            valid=isinstance(text,str) and text.casefold()==row.labels[value].casefold()
        elif key=='position' and text in ('CAP','Cap','EDGE','Edge'):
            valid=value==(0 if text.casefold()=='cap' else 10)
        else:
            match=re.fullmatch(r'(\d{1,2}(?:\.\d{1,2})?)'+(' cm' if key=='distance' else ''),text or '')
            valid=bool(match) and abs(float(match[1])-value)<=.011
        if valid:return
        time.sleep(.15)
    raise ValueError('Dyna-Cab independent display did not verify; no write retry')
