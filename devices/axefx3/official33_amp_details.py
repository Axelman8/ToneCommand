"""Closed, model/channel-qualified Amp details for new official builds.

Existing scalar qualification is reused, not broadened. Exact official33.01
MK2 native review/SEND and independent editor acceptance cover75 explicit
control/model/channel pairs. Real selected-provider acceptance is separate.
"""
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from . import existing_controls, firmware_identity, firmware_policy, official33_controls as c

# Two native builds,657 SETs total, all75 detail SETs and fresh independent
# editor comparison,6November2026. No MK1 or new model/channel cross-product.
RELEASED = True
CONTROLS = {ctrl.name: (extension, ctrl)
            for extension in existing_controls.AMP_EXTENSIONS
            for ctrl in extension.CANDIDATES.values()}
Parameter = Enum('Parameter', {name: name for name in CONTROLS}, type=str)


class Detail(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)
    parameter: Parameter
    value: Annotated[float, Field(strict=True, allow_inf_nan=False)]


def control(name):
    if isinstance(name, Parameter):name = name.value
    if type(name) is not str or name not in CONTROLS:
        raise ValueError('Unknown new-build Amp detail')
    extension, ctrl = CONTROLS[name]
    if not RELEASED or not extension.RELEASED:
        raise ValueError('New-build Amp details await independent qualification')
    return extension, ctrl


def rows(reg, voices, ordinals):
    result = []
    for channel, voice in enumerate(voices):
        seen = set()
        for item in voice.amp_details:
            extension, ctrl = control(item.parameter)
            if ctrl.pid in seen:raise ValueError('Duplicate new-build Amp detail')
            seen.add(ctrl.pid)
            ctrl.validate(item.value)
            if (firmware_policy.amp_parent(reg.firmware,getattr(reg,'hardware_variant',None),ctrl.pid) is None
                    or getattr(reg, 'hardware_variant', None) != 'mk2'
                    or (ordinals[channel], channel) not in extension.QUALIFIED_CONTEXTS[ctrl.pid]):
                raise ValueError('Amp detail is not qualified for this model/channel/chassis')
            result.append(dict(voice=channel, channel='ABCD'[channel],
                parameter=ctrl.name, param_id=ctrl.pid, value=item.value,
                **extension.reference(ctrl.pid)))
    return result


def checked(state, pid, value):
    if type(pid) is not int:raise ValueError('Typed Amp detail address required')
    matches = [name for name, (_, ctrl) in CONTROLS.items() if ctrl.pid == pid]
    if len(matches) != 1:raise ValueError('Unknown new-build Amp detail address')
    extension, ctrl = control(matches[0]);ctrl.validate(value)
    blocks = [b for b in state['status'] if b['effect_id'] == 58]
    if len(blocks) != 1:raise ValueError('Exactly one Amp1 observation required')
    block = blocks[0];channel = block['channel']
    if not extension.qualified(state, channel, param_id=pid):
        raise ValueError('Fresh Amp detail context is not qualified')
    if any(w[8:10] == [58, pid] for w in state['modifiers']):
        raise ValueError('An existing modifier owns this Amp detail')
    if (not block['bypassed']
            or abs(state['bulk']['58'][channel*142+21]-c.control(58,21).raw(-18.)) > 1
            or abs(state['bulk']['42'][12]-c.control(42,12).raw(c.OUTPUT_STAGING_DB)) > 1):
        raise ValueError('Amp details require bypass and quiet Amp/Output staging')
    return ctrl


def verify_display(dev, pid, value):
    # Same strict physical units and switch labels as existing scalar edits.
    from . import existing_review
    existing_review.verify_display(dev, dict(effect_id=58,param_id=pid,value=value))


def reference(reg):
    if not RELEASED or getattr(reg,'hardware_variant',None)!='mk2':return []
    return [dict(parameter=ctrl.name,
                 minimum=ctrl.safe_low if ctrl.safe_low is not None else ctrl.low,
                 maximum=ctrl.safe_high if ctrl.safe_high is not None else ctrl.high,
                 **extension.reference(ctrl.pid))
            for extension, ctrl in CONTROLS.values() if extension.RELEASED
            and firmware_policy.amp_parent(reg.firmware,reg.hardware_variant,ctrl.pid) is not None]
