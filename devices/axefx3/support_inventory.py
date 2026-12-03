"""Evidence-separated support inventory. Never imports a device or opens MIDI."""
from collections import Counter
from types import SimpleNamespace

from . import official33_controls as controls, official33_drive, firmware_identity
from . import profile, amp_catalog, existing_controls as existing


# Product-comparison facts, official Blocks Guide November 2026, page3.
# Physical counts are NOT the four-ID reservation spans in the FM9 registry.
BLOCKS = (
 ('DISTORT','Amp',2),('CABINET','Cab',2),('CHORUS','Chorus',2),('COMP','Compressor',4),
 ('CROSSOVER','Crossover',2),('DELAY','Delay',4),('FUZZ','Drive',4),
 ('DYNAMIC_DISTORTION','Dynamic Distortion',2),('ENHANCER','Enhancer',2),
 ('FILTER','Filter',4),('FLANGER','Flanger',2),('FORMANT','Formant',2),
 ('GATE','Gate/Expander',4),('GEQ','Graphic EQ',4),('INPUT','Input',5),
 ('IRPLAYER','IR Player',2),('LOOPER','Looper',1),('MEGATAP','Megatap',2),
 ('MIXER','Mixer',4),('MULTITAP','Multi-Delay',2),('MULTICOMP','Multiband Compressor',2),
 ('MULTIPLEXER','Multiplexer',2),('NAM','NAM Player',2),('OUTPUT','Output',4),
 ('PEQ','Parametric EQ',4),('PHASER','Phaser',2),('PITCH','Pitch',2),('PLEX','Plex Delay',2),
 ('RESONATOR','Resonator',2),('FDBKRET','Return',2),('REVERB','Reverb',2),
 ('RINGMOD','Ring Modulator',1),('ROTARY','Rotary',2),('RTA','RTA',1),
 ('MIDIBLOCK','Scene MIDI',1),('FDBKSEND','Send',2),('SYNTH','Synth',2),
 ('TENTAP','Ten-Tap Delay',2),('TONEMATCH','Tone Match',1),('TREMOLO','Tremolo',2),
 ('VOCODER','Vocoder',1),('VOLUME','Volume/Pan',4),('WAH','Wah',2),
)
EIDS = {**controls.FAMILIES,'CABINET':62,'INPUT':37,'VOLUME':102}


def report(firmware, chassis, *, metadata=None, fm9_parameters=()):
    """Separate available metadata, bounded planning and native qualification.

    The caller supplies explicit context. This function grants no capability
    and has no connection or target from which to authorize a hardware action.
    """
    if type(firmware) is not str or chassis not in ('mk1','mk2'):
        raise ValueError('Explicit firmware string and MK1/MK2 required')
    official=(firmware==firmware_identity.RELEASE3301_KEY and controls.RELEASED)
    compatibility=(firmware==firmware_identity.RELEASE3302_KEY and controls.RELEASED)
    sections={s['family']:s for s in (metadata or {}).get('sections',[]) if s['family']}
    candidates=Counter(p['family'] for p in fm9_parameters)
    rows=[]
    for family,label,instances in BLOCKS:
        eid=EIDS.get(family);section=sections.get(family)
        numeric=[c.name for c in controls.CONTROLS.values() if c.eid==eid] if official else []
        models=section['public_models'] if section else None
        selected=({str(n):name for n,name in amp_catalog.roster(amp_catalog.FIRMWARE).items()}
                  if eid==58 else {str(controls.MODELS[eid][1]):controls.MODELS[eid][2]}
                  if eid in controls.MODELS else {}) if official else {}
        if official and eid==118:
            selected={str(n):name for n,name in official33_drive.choices(
                SimpleNamespace(firmware=firmware,hardware_variant=chassis)).items()}
        in_route=official and eid in controls.NODES
        conditional_route=compatibility and eid in controls.NODES
        conditional_numeric=sorted(c.name for c in controls.CONTROLS.values() if c.eid==eid) if conditional_route else []
        conditional_models=({str(n):name for n,name in amp_catalog.roster(amp_catalog.FIRMWARE).items()}
            if eid==58 else {str(controls.MODELS[eid][1]):controls.MODELS[eid][2]}
            if eid in controls.MODELS else {}) if conditional_route else {}
        row=dict(family=family,label=label,device_instances=instances,
            metadata_parameters=len(section['parameters']) if section else None,
            metadata_models=len(models) if models is not None else None,
            fm9_candidate_parameters=candidates.get(family,0),
            official_bounded_route=in_route,official_numeric_controls=sorted(numeric),
            official_model_choices=selected,official_instances=[1] if in_route else [],
            compatibility_bounded_route=conditional_route,
            compatibility_numeric_controls=conditional_numeric,
            compatibility_model_choices=conditional_models,
            compatibility_instances=[1] if conditional_route else [],
            channels='A-D, at most four shared voices' if in_route or conditional_route else None,
            physical_mk1_acceptance='not independently established',
            complete=False,hardware_write_authorized=False)
        row['existing_only_extended_controls']=(
            [dict(parameter=c.name,param_id=c.pid,scope='MK2 existing Amp1; listed model/channel pairs only',
                  minimum=c.safe_low if c.safe_low is not None else c.low,
                  maximum=c.safe_high if c.safe_high is not None else c.high,**extension.reference(c.pid))
             for extension in existing.AMP_EXTENSIONS if extension.RELEASED
             for c in extension.CANDIDATES.values()]
            if official and chassis=='mk2' and family=='DISTORT' else [])
        effective_models=conditional_models if compatibility else selected
        row['gaps']=(['model selection is restricted'] if models and len(effective_models)<len(models) else [])
        if models and any(models.get(key)!=name for key,name in effective_models.items()):
            row['gaps'].append('model ordinal/name differs between cache and loaded choices')
        if not in_route and not conditional_route:row['gaps'].append('no complete current official builder')
        elif instances>1:row['gaps'].append('additional physical instances not in this builder')
        if section and len(numeric)<len(section['parameters']):
            row['gaps'].append('metadata includes selectors/flags and further unqualified controls')
        if compatibility:
            row['gaps'].append('explicit current-connection compatibility confirmation required; not full firmware qualification')
        elif not official:row['gaps'].append('this inventory has no qualified writer for this firmware')
        rows.append(row)
    return dict(schema_version=1,firmware=firmware,chassis=chassis,
        hardware_written=False,permissions_changed=False,hardware_write_authorized=False,
        profile_mode='qualified_baseline' if official else 'explicit_compatibility_available' if compatibility else 'unrecognized_or_other_path',
        compatibility_confirmation_required=compatibility,
        summary=dict(device_block_families=len(rows),
            official_bounded_block_families=sum(r['official_bounded_route'] for r in rows),
            official_numeric_controls=sum(len(r['official_numeric_controls']) for r in rows),
            compatibility_bounded_block_families=sum(r['compatibility_bounded_route'] for r in rows),
            compatibility_numeric_controls=sum(len(r['compatibility_numeric_controls']) for r in rows),
            existing_only_extended_controls=sum(len(r['existing_only_extended_controls']) for r in rows),
            cache_parameter_records=(metadata or {}).get('parameter_records'),
            fm9_candidate_parameters=sum(candidates.values()),
            all_parameters_supported=False),blocks=rows,
        storage=profile.memory_policy(firmware,chassis),
        separate_operations=dict(cab='Legacy IR1 selection and fixed mixer policy are separate from numeric controls',
            controllers='User-selected External 1/2 for Wah/Volume/Pitch; not every target/source/curve',
            existing_presets='Read full existing state; only model/channel-qualified scalar edits',
            routing='Fixed fourteen-node official build, not unrestricted grid editing',
            nam='Historical earlier-profile implementation; current official installation is not qualified',
            store='Separate exact-profile destination consent; not inherited by this builder',
            globals='No AI global/FW/shared-memory writes are enabled by inventory'),
        scope_note='Counts have different denominators. FM9 candidates and cache rows are NOT verified Axe-Fx write parameters.',
        sources=['https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf',
                 'devices/axefx3/official33_controls.py','devices/axefx3/official33_plan.py'])
