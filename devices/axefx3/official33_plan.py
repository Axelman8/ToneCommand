"""One shared MK1/MK2 design grammar for the official bounded guitar route.

No raw MIDI/action input, NAM install, globals, Store or acoustic claims.
Four actual channel voices can be reused in up to eight explicitly named scenes.
"""
import json
from . import rig_research
from typing import Annotated,Literal
from pydantic import BaseModel,ConfigDict,Field,StrictInt,model_validator

from . import amp_catalog,beta5_core_plan,official33_amp_details,official33_drive
from . import official33_scope,dynacab_build
from .official33_controls import NODES,LABELS,OUTPUT_STAGING_DB,OUTPUT_FINAL_DB

Text=Annotated[str,Field(min_length=1,max_length=31,pattern=r'^[ -~]+$')]
Knob=Annotated[float,Field(ge=0,le=10,allow_inf_nan=False,strict=True)]
Percent=Annotated[float,Field(ge=0,le=100,allow_inf_nan=False,strict=True)]
Mix=Annotated[float,Field(ge=0,le=50,allow_inf_nan=False,strict=True)]
Level=Annotated[float,Field(ge=-60,le=0,allow_inf_nan=False,strict=True)]
Target=Literal['wah','drive','compressor','chorus','delay','reverb','geq','peq','pitch','volume']
EFFECTS=dict(zip(('wah','drive','compressor','chorus','delay','reverb','geq','peq','pitch','volume'),
                (94,118,46,78,70,66,50,54,110,102)))


class Shape(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)


class Drive(Shape):
    model:Annotated[str,Field(min_length=1,max_length=64)]|None=None
    gain:Knob
    tone:Knob
    level:Annotated[float,Field(ge=0,le=2.5,allow_inf_nan=False,strict=True)]
    mix:Percent


class Compressor(Shape):
    threshold:Annotated[float,Field(ge=-60,le=0,allow_inf_nan=False,strict=True)]
    ratio:Annotated[float,Field(ge=1,le=10,allow_inf_nan=False,strict=True)]
    attack_ms:Annotated[float,Field(ge=.1,le=100,allow_inf_nan=False,strict=True)]
    release_ms:Annotated[float,Field(ge=2,le=2000,allow_inf_nan=False,strict=True)]
    mix:Percent
    level:Annotated[float,Field(ge=-20,le=0,allow_inf_nan=False,strict=True)]


class Wah(Shape):
    frequency_min:Annotated[float,Field(ge=100,le=1000,allow_inf_nan=False,strict=True)]
    frequency_max:Annotated[float,Field(ge=500,le=5000,allow_inf_nan=False,strict=True)]
    resonance:Knob
    q_tracking:Knob
    fat:Knob
    drive:Knob
    bias:Knob
    low_cut:Annotated[float,Field(ge=20,le=2000,allow_inf_nan=False,strict=True)]
    control:Knob
    level:Level


class Chorus(Shape):
    rate_hz:Annotated[float,Field(ge=.1,le=10,allow_inf_nan=False,strict=True)]
    depth:Percent
    mix:Mix
    level:Level


class Delay(Shape):
    time_ms:Annotated[float,Field(ge=1,le=2000,allow_inf_nan=False,strict=True)]
    feedback:Annotated[float,Field(ge=0,le=35,allow_inf_nan=False,strict=True)]
    mix:Mix
    level:Level


class Reverb(Shape):
    time_s:Annotated[float,Field(ge=.1,le=10,allow_inf_nan=False,strict=True)]
    mix:Mix
    level:Level


Gain=Annotated[float,Field(ge=-12,le=6,allow_inf_nan=False,strict=True)]
class GraphicEQ(Shape):
    gains:Annotated[list[Gain],Field(min_length=10,max_length=10)]
    q:Annotated[float,Field(ge=.1,le=10,allow_inf_nan=False,strict=True)]
    level:Level


class ParametricEQ(Shape):
    frequencies:Annotated[list[float],Field(min_length=5,max_length=5)]
    gains:Annotated[list[Gain],Field(min_length=5,max_length=5)]
    level:Level

    @model_validator(mode='after')
    def measured_bands(self):
        from .official33_controls import control
        for n,v in enumerate(self.frequencies):control(54,n).validate(v)
        return self


class Pitch(Shape):
    start:Annotated[StrictInt,Field(ge=0,le=12)]
    stop:Annotated[StrictInt,Field(ge=0,le=12)]
    control:Percent
    mix:Percent
    level:Level


class Volume(Shape):
    volume:Knob
    level:Level


class Voice(Shape):
    amp_model:Annotated[str,Field(min_length=1,max_length=120)]
    amp:beta5_core_plan.Voice
    amp_details:Annotated[list[official33_amp_details.Detail],Field(max_length=28)]=Field(default_factory=list)
    cab:beta5_core_plan.Cab|dynacab_build.DynaCab
    wah:Wah|None=None
    drive:Drive|None=None
    compressor:Compressor|None=None
    chorus:Chorus|None=None
    delay:Delay|None=None
    reverb:Reverb|None=None
    geq:GraphicEQ|None=None
    peq:ParametricEQ|None=None
    pitch:Pitch|None=None
    volume:Volume|None=None


class Scene(Shape):
    name:Text
    voice:Annotated[StrictInt,Field(ge=0,le=3)]
    effects:Annotated[list[Target],Field(max_length=10)]
    intent:Annotated[str,Field(min_length=1,max_length=600)]


class Controller(Shape):
    target:Literal['wah','volume','pitch']
    source:Literal['External 1','External 2']
    auto_engage:Literal['Off','Fast Pos']='Off'


class Design(Shape):
    name:Text
    summary:Annotated[str,Field(min_length=1,max_length=2000)]
    voices:Annotated[list[Voice],Field(min_length=1,max_length=4)]
    scenes:Annotated[list[Scene],Field(min_length=1,max_length=8)]
    controllers:Annotated[list[Controller],Field(max_length=3)]=Field(default_factory=list)
    research:rig_research.Use|None=None

    @model_validator(mode='after')
    def coherent(self):
        if any(s.voice>=len(self.voices) or len(set(s.effects))!=len(s.effects) for s in self.scenes):
            raise ValueError('Each scene needs one existing voice and unique effect states')
        if {s.voice for s in self.scenes}!=set(range(len(self.voices))):
            raise ValueError('Every voiced channel must be used by a scene')
        for s in self.scenes:
            if any(getattr(self.voices[s.voice],effect) is None for effect in s.effects):
                raise ValueError('An enabled effect needs an explicit model-specific voicing')
        if len({c.target for c in self.controllers})!=len(self.controllers):
            raise ValueError('One controller per target, no duplicate ownership')
        for c in self.controllers:
            if c.target!='wah' and c.auto_engage!='Off':raise ValueError('Only wah has Auto Engage')
            if not any(c.target in s.effects for s in self.scenes):raise ValueError('Controller target must be used')
        if any(c.target=='wah' and c.auto_engage=='Fast Pos' for c in self.controllers):
            wahs=[self.voices[s.voice].wah.model_dump() for s in self.scenes if 'wah' in s.effects]
            if any(v!=wahs[0] for v in wahs):
                raise ValueError('Auto Engage uses one shared wah voicing on A, with inactive scenes isolated on B')
        if self.name!=self.name.strip() or any(s.name!=s.name.strip() for s in self.scenes):
            raise ValueError('Names cannot contain outer spaces')
        return self


def values(voice):
    """Named design fields to measured parameter addresses, not arbitrary actions."""
    result={58:{pid:getattr(voice.amp,name) for name,pid in beta5_core_plan.AMP_PIDS.items()}}
    fields={
        'wah':((1,'frequency_min'),(2,'frequency_max'),(3,'resonance'),(4,'q_tracking'),(9,'fat'),(10,'drive'),(13,'bias'),(14,'low_cut'),(5,'control'),(6,'level')),
        'drive':((1,'gain'),(2,'tone'),(3,'level'),(4,'mix')),
        'compressor':((0,'threshold'),(1,'ratio'),(2,'attack_ms'),(3,'release_ms'),(11,'mix'),(4,'level')),
        'chorus':((2,'rate_hz'),(4,'depth'),(10,'mix'),(11,'level')),
        'delay':((2,'time_ms'),(4,'feedback'),(17,'mix'),(18,'level')),
        'reverb':((1,'time_s'),(13,'mix'),(14,'level')),
        'pitch':((15,'start'),(16,'stop'),(3,'control'),(38,'mix'),(39,'level')),
        'volume':((0,'volume'),(6,'level'))}
    for name,pairs in fields.items():
        effect=getattr(voice,name)
        if effect is not None:result[EFFECTS[name]]={pid:getattr(effect,field) for pid,field in pairs}
    if voice.geq:result[50]={**dict(enumerate(voice.geq.gains)),11:voice.geq.level,16:voice.geq.q}
    if voice.peq:result[54]={**dict(enumerate(voice.peq.frequencies)),**{n+10:v for n,v in enumerate(voice.peq.gains)},20:voice.peq.level}
    return result


def compile_design(reg,raw,contract=None):
    from .official33_controls import control
    from . import official33_quality,scene_contract
    d=Design.model_validate(raw);amps=amp_catalog.roster(amp_catalog.FIRMWARE)
    dyna=dynacab_build.shared(d.voices)
    if dyna is not None and not dynacab_build.supported(reg):
        raise ValueError('Dyna-Cab builds are qualified only on MK2 firmware33.02.20261113; no IR substitute')
    if d.controllers and not official33_scope.controllers(reg.firmware,getattr(reg,'hardware_variant',None)):
        raise ValueError('New controller bindings need separate qualification on this firmware')
    cabs=beta5_core_plan.cabinet_choices(reg);ordinals=[];choices=[];drive_ordinals=[]
    for index,voice in enumerate(d.voices):
        found=[int(i) for i,name in amps.items() if name==voice.amp_model]
        if len(found)!=1:raise ValueError('Select an exact amplifier from the supplied current catalog')
        ordinals.append(found[0])
        cab=None if dyna is not None else cabs.get((voice.cab.bank,voice.cab.slot-1))
        selected=voice.drive.model if voice.drive and voice.drive.model else 'T808 Mod'
        matches=[n for n,name in official33_drive.choices(reg).items() if name==selected]
        if len(matches)!=1:raise ValueError('Select an exact qualified Drive model from the supplied current choices')
        drive_ordinals.append(matches[0])
        if dyna is None:
            if cab is None:raise ValueError('Selected cabinet is unavailable, unnamed or reserved for NAM')
            choices.append(dict(channel='ABCD'[index],name=cab,bank=voice.cab.bank,slot=voice.cab.slot,position=f'bank {voice.cab.bank}, slot {voice.cab.slot}'))
        else:choices.append(dynacab_build.choice(dyna))
        for eid,params in values(voice).items():
            for pid,value in params.items():control(eid,pid).validate(value)
    details=official33_amp_details.rows(reg,d.voices,ordinals)
    design=d.model_dump(mode='json')
    if design['research'] is None:design.pop('research')
    # Preserve the old public grammar byte-for-byte when no details are used.
    for voice in design['voices']:
        if not voice['amp_details']:voice.pop('amp_details')
        if voice['drive'] is not None and voice['drive']['model'] is None:voice['drive'].pop('model')
    name=d.name if d.name.startswith('AI-') else 'AI-'+d.name
    if len(name)>31:raise ValueError('Name including AI-prefix exceeds31 characters')
    rule_facts,_=official33_quality.rules()
    result=dict(mode='official33',name=name,summary=d.summary,design=design,
        amp_ordinals=ordinals,cab_choices=choices,scenes=[s.name for s in d.scenes],
        output_level_db=OUTPUT_FINAL_DB,output_staging_level_db=OUTPUT_STAGING_DB,
        musical_rules=rule_facts,musical_contract=contract,
        channel_mapping=[dict(scene=n+1,
            wah=('A' if 'wah' in s.effects else 'B') if any(c.target=='wah' and c.auto_engage=='Fast Pos' for c in d.controllers) else 'ABCD'[s.voice],
            **{key:('A' if dyna is not None and key=='cab' else 'ABCD'[s.voice]) for key in ('amp','cab','drive','compressor','chorus','delay','reverb','geq','peq','pitch','volume')}) for n,s in enumerate(d.scenes)],
        scene_intent=dict(goals=[dict(scene=i+1,role=s.name,target=s.intent,
            realization='Channel '+ 'ABCD'[s.voice]+': '+d.voices[s.voice].amp_model+'; effects: '+(', '.join(s.effects) or 'none')) for i,s in enumerate(d.scenes)]),
        required_route=list(LABELS),warnings=[
            'Bounded serial guitar route, first instances only. Unused effects are bypassed.',
            'Up to four channel voices and eight scenes. Scenes using the same voice share its settings.',
            ('Dyna-Cab1/A/IR1 is shared by all scenes; IR2-4 are muted. No pack installation or other Dyna slots/channels.' if dyna is not None else 'IR1 only; IR2-4 are explicitly muted. No Dyna-Cab, FullRes or shared-memory installation.'),
            'Keep external audio muted during construction. Quiet staging and feedback limits are not a physical limiter.',
            f'Final Output 1 is {OUTPUT_FINAL_DB:g} dB, {OUTPUT_FINAL_DB-OUTPUT_STAGING_DB:g} dB above the previous {OUTPUT_STAGING_DB:g} dB default. Lower physical monitoring before auditioning.',
            'Controller sources do not configure global CC mapping or prove physical sweep. Auto wah uses a shared A voicing; inactive scenes use bypassed B.',
            'Edit buffer only. No Store, automatic Undo or proof of a matching sound.'])
    if dyna is not None:result['dynacab']=dynacab_build.choice(dyna)
    if d.research is not None:result['rig_evidence']=rig_research.report(d.research)
    if details:result['amp_details']=details
    if any(n!=8 for n in drive_ordinals):
        result['drive_ordinals']=drive_ordinals
        result['drive_models']=[dict(voice=ch,channel='ABCD'[ch],model=official33_drive.choices(reg)[n],
            gain_label=official33_drive.KNOBS[n][0],tone_label=official33_drive.KNOBS[n][1])
            for ch,n in enumerate(drive_ordinals) if d.voices[ch].drive is not None]
    result['scene_comparison']=scene_contract.assess(result,contract)
    result['musical_review']=official33_quality.review(result,contract)
    result['warnings'].extend(result['scene_comparison']['warnings'])
    result['warnings'].extend(f'FM9 musical check, scene {f["scene"]}, rule {f["rule"]}: {f["message"]}'
        for f in result['musical_review']['findings'])
    return result


def reference(reg):
    from . import effect_capabilities,official33_quality,firmware_policy
    rule_facts,_=official33_quality.rules()
    return json.dumps(dict(device='Axe-Fx III',firmware=reg.firmware,
        firmware_comparison=official33_scope.comparison(reg),
        firmware_inheritance=firmware_policy.report(reg.firmware,getattr(reg,'hardware_variant',None)),
        amp_models=amp_catalog.roster(amp_catalog.FIRMWARE),
        cabs=[dict(bank=b,slot=o+1,name=n) for (b,o),n in sorted(beta5_core_plan.cabinet_choices(reg).items())],
        dynacab=dynacab_build.reference(reg),
        route=list(LABELS),channels='A-D',scenes='1-8',scene_counts=list(range(1,9)),amp_channels=4,
        effect_catalog=effect_capabilities.reference(reg,'amp'),musical_rules=rule_facts,
        optional_amp_details=official33_amp_details.reference(reg),
        drive_model_choices=official33_drive.choices(reg),
        drive_model_controls=official33_drive.reference(reg),
        models=dict(wah='Cry Babe',drive='T808 Mod',compressor='Modern VCA Compressor',
                    chorus='Analog Stereo',delay='Digital Mono',reverb='Room: Small Room',
                    geq='10 Band Variable Q',pitch='Advanced Whammy',volume='Volume'),
        output_level_db=OUTPUT_FINAL_DB,output_staging_level_db=OUTPUT_STAGING_DB,
        amp_level_db_max=-12,delay_feedback_max_percent=35,
        existing_preset_workflow='Full reviewed rebuild of this exact route, not a targeted text patch preserving original settings',
        unsupported=['NAM','Store','arbitrary routing','global CC changes','unmeasured effects/models']
            + ([] if dynacab_build.supported(reg) else ['Dyna-Cabs'])
            + ([] if official33_scope.controllers(reg.firmware,getattr(reg,'hardware_variant',None)) else ['new controller bindings'])))


SYSTEM=rig_research.SYSTEM+'\n'+'''Design a playable Axe-Fx III AMP/CAB preset using the supplied exact catalog.
Cabinet sources are distinct. Legacy IRs use bank/slot. A qualified Dyna-Cab
uses source="dynacab", cabinet, microphone, position (0 Cap to10 Edge) and
distance_cm (0..24), no bank/slot or invented native numbers. Read dynacab.available.
This first Dyna-Cab build shares one identical Cab1/A/IR1 setup across ALL voices
and scenes; IR2-4 stay muted. For differing or mixed Legacy/Dyna setups, ask a
clarification rather than silently dropping the request. Never replace a Dyna-Cab
request with a similarly named static IR. Do not claim pack installation or an
exact historical microphone model from generic Dyna microphone names.
Read firmware_comparison as metadata evidence, never permission to use new
controls. Do not reject the whole request merely because firmware differs.
Use the available host controls. If a specifically requested new option is not
available, explain the limitation and ask about a supported alternative.
Develop genuinely different requested sounds, not only scene names. Give each
scene an intent and a technically coherent realization through channel voices,
gain/EQ/cab choices and only appropriate configured effects. Four channel voices
can serve up to eight scenes; scenes sharing a voice share ALL its settings.
Effects use the supplied exact model choices. Drive may choose a qualified
drive_model_choices entry; other effect models stay fixed. Do not invent models.
Drive gain/tone name the two primary knobs, not universal EQ: Rat Distortion
uses Distortion/Filter, and increasing its Filter darkens rather than brightens.
Use optional amp_details only when supplied in the host reference and useful
for the requested sound. Each parameter has its own exact model/channel scope,
units and bounds. Leave unnecessary optional details absent. If a requested
detail lacks measured scope, ask a clarification rather than silently dropping
it. Do not move a measured pair onto another channel or invent defaults.
Omitted details are not promised changes.
Use warm/full midrange where appropriate, enough gain for the request, restrained
low-end before high gain, useful delay/chorus/reverb mix and explicit levels.
Do not interpret a wah as a pitch shifter: ask whether the user wants a filter
wah or octave pedal if ambiguous. Advanced Whammy is a genuine pitch effect.
Only assign External 1/2 if the user explicitly chooses it or confirms your
clarification. Never guess global MIDI CC numbers. Volume has no Auto Engage.
With wah Fast Pos, use the same wah voicing in every scene that uses it. The
host isolates inactive wah scenes on B and restricts its modifier to A.
Ask a concise clarification when a required feature is unsupported, an essential
choice is ambiguous, or the request cannot fit this route. Never silently omit it.
Return the host design/clarification envelope, not actions or raw MIDI. No NAM,
Store, listening, physical loudness guarantee or exact recording-match claim.
'''
