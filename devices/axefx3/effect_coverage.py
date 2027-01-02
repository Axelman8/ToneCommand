"""Pure, evidence-separated III coverage; never device or write authority."""
from collections import Counter
from . import settings_map

SOURCE = 'https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf'
SOURCE_EDITION = 'November 2026, product comparison, page 3'
# Actual physical counts, not the FM9 registry's reserved ID spans.
BLOCKS = (
    ('DISTORT', 'Amp', 2), ('CABINET', 'Cab', 2), ('CHORUS', 'Chorus', 2),
    ('COMP', 'Compressor', 4), ('CROSSOVER', 'Crossover', 2), ('DELAY', 'Delay', 4),
    ('FUZZ', 'Drive', 4), ('DYNAMIC_DISTORTION', 'Dynamic Distortion', 2),
    ('ENHANCER', 'Enhancer', 2), ('FILTER', 'Filter', 4), ('FLANGER', 'Flanger', 2),
    ('FORMANT', 'Formant', 2), ('GATE', 'Gate/Expander', 4), ('GEQ', 'Graphic EQ', 4),
    ('INPUT', 'Input', 5), ('IRPLAYER', 'IR Player', 2), ('LOOPER', 'Looper', 1),
    ('MEGATAP', 'Megatap', 2), ('MIXER', 'Mixer', 4), ('MULTITAP', 'Multi-Delay', 2),
    ('MULTICOMP', 'Multiband Compressor', 2), ('MULTIPLEXER', 'Multiplexer', 2),
    ('NAM', 'NAM Player', 2), ('OUTPUT', 'Output', 4), ('PEQ', 'Parametric EQ', 4),
    ('PHASER', 'Phaser', 2), ('PITCH', 'Pitch', 2), ('PLEX', 'Plex Delay', 2),
    ('RESONATOR', 'Resonator', 2), ('FDBKRET', 'Return', 2), ('REVERB', 'Reverb', 2),
    ('RINGMOD', 'Ring Modulator', 1), ('ROTARY', 'Rotary', 2), ('RTA', 'RTA', 1),
    ('MIDIBLOCK', 'Scene MIDI', 1), ('FDBKSEND', 'Send', 2), ('SYNTH', 'Synth', 2),
    ('TENTAP', 'Ten-Tap Delay', 2), ('TONEMATCH', 'Tone Match', 1),
    ('TREMOLO', 'Tremolo', 2), ('VOCODER', 'Vocoder', 1), ('VOLUME', 'Volume/Pan', 4),
    ('WAH', 'Wah', 2),
)
SEPARATE_REVIEW = frozenset({'FDBKRET', 'FDBKSEND', 'MIDIBLOCK', 'NAM', 'TONEMATCH'})


def report(firmware, chassis, *, candidates=(), caller_targets=()):
    """Describe source scope, not availability on an unobserved current sound.

    Candidates are shared registry keys only, never native words or scales.
    Caller targets describe an explicit host scope, not enabled permissions.
    The private full-build compiler can have additional separately documented
    support. Its rows must not be silently mixed into this shared component.
    """
    if type(firmware) is not str or not firmware.strip() or chassis not in ('mk1', 'mk2'):
        raise ValueError('Explicit firmware and MK1/MK2 required')
    keys, targets = [], set()
    for collection, destination in ((candidates, keys), (caller_targets, targets)):
        for key in collection:
            if (type(key) not in (tuple, list) or len(key) != 2 or type(key[0]) is not str
                    or type(key[1]) is not int or not 0 <= key[1] < 65535):
                raise ValueError('Only explicit family/parameter keys, not raw write instructions')
            value = tuple(key)
            if destination is targets:
                if value not in settings_map.PARAMS:
                    raise ValueError('A caller target needs an existing measured table row')
                targets.add(value)
            else:
                keys.append(value)
    counts = Counter(family for family, _ in set(keys))
    blocks, qualified, declared, advertised = [], 0, 0, 0
    for family, label, instances in BLOCKS:
        fixture = settings_map.FIXTURES.get(family)
        exact = bool(fixture and fixture.firmware == firmware and fixture.chassis == chassis)
        rows = []
        for (row_family, pid), row in settings_map.PARAMS.items():
            if row_family != family:
                continue
            advertised_here = exact and (family, pid) in targets
            declared += 1
            qualified += int(exact)
            advertised += int(advertised_here)
            rows.append(dict(shared_parameter_id=pid, native_word=row.word, label=row.label,
                admitted_minimum=row.dmin, admitted_maximum=row.dmax, step=row.step,
                evidence=fixture.evidence, qualified_profile=exact,
                declared_by_selected_caller=advertised_here, current_context_verified=False))
        blocks.append(dict(family=family, label=label, device_instances=instances,
            component_parameters=rows, shared_registry_candidate_count=counts[family],
            native_parameter_total=None, full_builder_support='not assessed by this component ledger',
            models='fixture-qualified only' if fixture else 'not established here',
            required_context=(dict(firmware=fixture.firmware, chassis=fixture.chassis,
                instance=fixture.instance, channel=fixture.channel, model=fixture.model,
                word_count=fixture.words, required_words=[list(x) for x in fixture.required_words],
                bypassed=fixture.bypassed, protected_modifiers=list(fixture.protected_modifiers))
                if fixture else None),
            next_verification=('fresh model/channel/modifier observation and native caller acceptance'
                if rows else 'native IDs/scales, preservation, independent editor and planner integration'),
            separate_review=family in SEPARATE_REVIEW, deferred_until_last=family == 'NAM',
            complete=False, hardware_write_authorized=False))
    return dict(schema_version=1, firmware=firmware, chassis=chassis,
        source=SOURCE, source_edition=SOURCE_EDITION, blocks=blocks,
        summary=dict(device_families=len(blocks), component_table_rows=declared,
            profile_qualified_rows=qualified, selected_caller_rows=advertised,
            shared_registry_candidates=sum(counts[f] for f, _, _ in BLOCKS),
            native_parameter_total=None, all_effects_supported=False, all_parameters_supported=False),
        hardware_written=False, permissions_changed=False, hardware_write_authorized=False,
        limits=['Metadata and shared registry counts do not qualify native SETs.',
                'Shared component scope and full preset-builder scope are different.',
                'Profiles, models, physical instances, channels and controllers need distinct evidence.',
                'No Store, NAM/IR installation, external MIDI, feedback route or global permission.'])
