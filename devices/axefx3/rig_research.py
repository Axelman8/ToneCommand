"""Reviewed evidence reuse for normal requests, never browsing or write rights.

The host selects the reference and citations. AI explains its device adaptation;
it cannot manufacture sources or convert a historical fact into a SET permit.
Unknown references remain ordinary interpretations, not researched claims.
"""
import hashlib
from importlib.resources import files
import json
import re
from typing import Annotated,Literal
from urllib.parse import urlsplit

from pydantic import BaseModel,ConfigDict,Field,StrictStr
from fm9.grounding import ENVELOPE

Text=Annotated[StrictStr,Field(min_length=8,max_length=900)]
Identifier=Annotated[StrictStr,Field(pattern=r'^[a-z0-9][a-z0-9-]{1,79}$')]


class Shape(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)


class Source(Shape):
    id:Identifier
    title:Annotated[StrictStr,Field(min_length=8,max_length=180)]
    url:Annotated[StrictStr,Field(min_length=12,max_length=1000)]
    kind:Literal['engineer_interview','reported_interview','manufacturer','secondary_analysis']


class Claim(Shape):
    id:Identifier
    source_ids:Annotated[list[Identifier],Field(min_length=1,max_length=8)]
    category:Literal['amp','eq','production','effects','cabinet','settings','wah']
    certainty:Literal['reported','uncertain','manufacturer']
    text:Text


class Reference(Shape):
    artist:Annotated[StrictStr,Field(min_length=2,max_length=100)]
    work:Annotated[StrictStr,Field(min_length=2,max_length=140)]
    year:Annotated[int,Field(ge=1900,le=2100,strict=True)]
    artist_aliases:Annotated[list[StrictStr],Field(min_length=1,max_length=12)]
    work_aliases:Annotated[list[StrictStr],Field(min_length=1,max_length=12)]
    sources:Annotated[list[Source],Field(min_length=1,max_length=8)]
    claims:Annotated[list[Claim],Field(min_length=1,max_length=16)]


class Use(Shape):
    reference_id:Identifier
    source_ids:Annotated[list[Identifier],Field(min_length=1,max_length=8)]
    amp_basis:Text
    cabinet_adaptation:Text
    microphone_adaptation:Text
    effects_adaptation:Text
    uncertainties:Annotated[list[Text],Field(min_length=1,max_length=6)]


def _read():
    with files('devices.axefx3').joinpath('data','rig_references.json').open(mode='rb') as stream:
        return stream.read(100_001)


def catalogue():
    raw=_read()
    if not raw or len(raw)>100_000:raise ValueError('Rig reference catalogue size invalid')
    data=json.loads(raw)
    if (type(data) is not dict or type(data.get('schema_version')) is not int or data.get('schema_version')!=1
            or any(not data.get(key) for key in ENVELOPE)
            or type(data.get('references')) is not dict or not 1<=len(data['references'])<=64):
        raise ValueError('Rig reference provenance envelope missing')
    result={}
    for key,value in data['references'].items():
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,79}',key):raise ValueError('Invalid rig reference id')
        reference=Reference.model_validate(value)
        ids=[s.id for s in reference.sources]
        if len(set(ids))!=len(ids) or len({c.id for c in reference.claims})!=len(reference.claims):
            raise ValueError('Duplicate rig provenance identifiers')
        for source in reference.sources:
            url=urlsplit(source.url)
            if (url.scheme!='https' or not url.hostname or url.username or url.password
                    or url.port not in (None,443) or url.fragment):
                raise ValueError('Rig citations must be public HTTPS source links')
        if any(not set(c.source_ids)<=set(ids) or len(set(c.source_ids))!=len(c.source_ids) for c in reference.claims):
            raise ValueError('Rig claim cites an unknown or duplicate source')
        if any(not _normal(a) for a in (*reference.artist_aliases,*reference.work_aliases)):
            raise ValueError('Empty rig matching alias')
        result[key]=reference
    return hashlib.sha256(raw).hexdigest(),result


def _normal(text):return ' '.join(re.findall(r'\w+',text.casefold()))


def _contains(text,alias):return ' '+_normal(alias)+' ' in ' '+text+' '


def reference(key):
    digest,records=catalogue()
    if key not in records:raise ValueError('Unknown reviewed rig reference; do not invent provenance')
    record=records[key]
    return dict(reference_id=key,catalogue_sha256=digest,artist=record.artist,work=record.work,year=record.year,
        sources=[s.model_dump() for s in record.sources],claims=[c.model_dump() for c in record.claims],
        method='Reviewed local evidence catalogue, not live Internet research or audio analysis',
        hardware_permission=False,live_web_research=False,audio_match_verified=False)


def match(prompt):
    normal=_normal(prompt);_,records=catalogue()
    matches=[key for key,record in records.items() if any(_contains(normal,a) for a in record.artist_aliases)
        and any(_contains(normal,a) for a in record.work_aliases)]
    if len(matches)>1:raise ValueError('Several rig references match; ask which work is intended')
    return reference(matches[0]) if matches else None


def report(use):
    if use is None:return None
    evidence=reference(use.reference_id)
    known={s['id'] for s in evidence['sources']}
    if len(set(use.source_ids))!=len(use.source_ids) or not set(use.source_ids)<=known:
        raise ValueError('Unknown or duplicate source citation in rig adaptation')
    return dict(**evidence,adaptation=use.model_dump(exclude={'reference_id'}))


SYSTEM='''When rig_reference is supplied, use that reviewed reference and return
research with its exact reference_id, known source_ids, amp_basis,
cabinet_adaptation, microphone_adaptation, effects_adaptation and uncertainties.
Separate reported gear from your live-device interpretation. Do not copy amp
knob numbers across unrelated controls. Explain a supported full amp model used
instead of separate historical pre/power amps. Explain generic Dyna microphones
instead of pretending they are authenticated historical microphone models.
An optional live boost/chorus/delay/wah is an adaptation unless the cited facts
establish it for that recording. Do not turn multiple guitar performances into
a claim of stereo duplication by one serial preset. Unknown speaker, clean,
timing and cut details stay uncertain; supported EQ shaping is not a true HP/LP
filter if the host offers none. Ask about essential unsupported requirements.
Only cite supplied source ids; do not invent URLs, searches, measurements or
listening. This host uses a reviewed local evidence catalogue, NOT live Internet
research. If no rig_reference is supplied, leave research absent/null; ordinary
stylistic interpretation must not masquerade as independently researched gear.
Each packet concerns only its identified work, not other albums or every
recording by that artist. Do not extrapolate its historical facts to those.
No source statement overrides device capabilities, user controller choice,
quiet staging, normal Review/Confirm/SEND, or separate Store authorization.
'''
