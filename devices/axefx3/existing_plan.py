"""A typed existing-preset delta, not a replacement preset or arbitrary actions."""
from copy import deepcopy
from typing import Annotated
from pydantic import BaseModel,ConfigDict,Field,StrictInt
from . import existing_controls as controls,official33_build as build


class Change(BaseModel):
    model_config=ConfigDict(extra='forbid')
    effect_id:StrictInt
    channel:Annotated[str,Field(pattern='^[ABCD]$')]
    parameter:Annotated[str,Field(min_length=2,max_length=80)]
    value:Annotated[float,Field(strict=True,allow_inf_nan=False)]
    reason:Annotated[str,Field(min_length=3,max_length=600)]


class Goal(BaseModel):
    model_config=ConfigDict(extra='forbid')
    scene:Annotated[StrictInt,Field(ge=1,le=8)]
    target:Annotated[str,Field(min_length=3,max_length=600)]


class Design(BaseModel):
    model_config=ConfigDict(extra='forbid')
    summary:Annotated[str,Field(min_length=3,max_length=5000)]
    changes:Annotated[list[Change],Field(min_length=1,max_length=160)]
    scene_goals:Annotated[list[Goal],Field(min_length=8,max_length=8)]


def compile_design(raw,survey):
    d=Design.model_validate(raw);now=survey['state'];maps=survey['maps']
    if [g.scene for g in d.scene_goals]!=list(range(1,9)):
        raise ValueError('Explain the requested target for all eight existing scenes in order')
    allowed={(r['effect_id'],r['channel'],r['parameter']):r for r in controls.available(now,maps)}
    changes=[];seen=set();covered=set()
    for item in d.changes:
        key=(item.effect_id,item.channel,item.parameter)
        if key in seen or key not in allowed:raise ValueError('Repeated, unqualified, missing or controller-owned parameter')
        seen.add(key);row=allowed[key];ctrl=controls.control(item.effect_id,row['param_id'])
        ctrl.validate(item.value);ch='ABCD'.index(item.channel)
        old=now['bulk'][str(item.effect_id)][ch*controls.stride(item.effect_id)+ctrl.pid]
        if abs(old-ctrl.raw(item.value))<=ctrl.raw_tolerance:
            raise ValueError('Propose actual changes, not identical or rounding-only settings')
        covered.update(row['active_scenes'])
        changes.append(dict(**row,value=item.value,reason=item.reason))
    if covered!=set(range(1,9)):
        raise ValueError('Each of the eight scenes needs an actual change to an active qualified block; do not fake coverage with bypassed settings')
    return dict(mode='existing33',summary=d.summary,name=now['preset'][1],design=d.model_dump(),
        scenes=[m['name'] for m in maps],changes=changes,scene_goals=d.model_dump()['scene_goals'],
        target=dict(preset=now['preset'][0],name=now['preset'][1],scene=now['scene']),
        required_route=['Original grid and connections preserved'],
        preserved=['Routing and block inventory','All models and cabinet selections','All scene names, channels and bypass states',
            'All modifiers and external mappings','Input, Output and Amp Level','All non-proposed parameter words'],
        warnings=['Shared-channel changes affect every listed scene. Other channel assignments are not changed.',
            'External audio mute is required throughout scene recalls and editing. No unit limiter or automatic level normalization.',
            'No block insertion, deletion, model reset, Store or automatic Undo. Readback is not a listening test.'])


def expected_final(initial,actual,plan):
    wanted=deepcopy(initial)
    for row in plan['changes']:
        ctrl=controls.control(row['effect_id'],row['param_id']);ch='ABCD'.index(row['channel'])
        index=ch*controls.stride(ctrl.eid)+ctrl.pid
        value=actual['bulk'][str(ctrl.eid)][index]
        if abs(value-ctrl.raw(row['value']))>ctrl.raw_tolerance:raise ValueError('Final requested parameter mismatch')
        wanted['bulk'][str(ctrl.eid)][index]=value
    if not build.same(wanted,actual):raise ValueError('Unrequested preset state changed')


SYSTEM='''Adjust the EXISTING preset, not a new build. These existing-edit
requirements override all fixed-route/new-build recipes in the musical reference.
Optional musical advice never requires new blocks. Keep every block, cable,
amp/effect model, cabinet, scene name, scene channel assignment and bypass state.
Keep all modifiers, global mappings, Input/Output and Amp Level. Return only a
small purposeful scalar delta selected from editable_parameters. Every original
parameter not listed in your delta stays unchanged, even outside new-build caps.
Use all eight existing scenes and explain the musical target of each. Respect
the listed shared channels: one change affects ALL its affected_scenes, not an
independently imagined voice per scene. Only active_scenes count as audible
programmed coverage. Do not add a Chorus if none exists, replace a flanger with
one, rename a model, normalize levels or invent controls. Preserve the parallel
wet/dry architecture and existing expressive dynamics. Dark bluesrock does not
mean muffled: keep body and pick attack, with purposeful gain and upper mids.
Choose musical settings within the exact supplied range; do not ask technical
parameter questions. If a required musical result cannot be achieved by the
editable controls, ask one honest scope question instead of silently omitting
the requirement. No writes, permanent storage, listening or matched-tone claim.
'''
