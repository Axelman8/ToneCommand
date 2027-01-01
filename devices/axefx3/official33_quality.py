"""Shared FM9 musical rules, adapted to the measured FX3 surface, never SET rights."""
import hashlib
from fm9.paths import resource_path


ADAPTATION='''FX3 EXECUTION ADAPTATION. These constraints override device-specific
instructions and numerical recipes in the FM9 musical reference above.
Use its musical role, gain staging, body, presence, ambience, cab reasoning and
pre-ship checks. Do not turn a safety ceiling into a target for bland sounds.
Warm or dark does not mean muffled: retain pick attack and useful upper mids.
Punch comes from transient headroom, controlled bass and purposeful gain/EQ,
not merely raising Output. Lush/colourful asks for audible, configured effects;
do not limit yourself to reverb-only or reserve delay for solos. Conversely,
honor an explicitly dry, raw or effects-free request rather than stacking FX.

The current host profile and JSON schema are the ONLY executable parameter
and model reference. The FM9 document cannot authorize an extra block, model,
filter, global setting, controller, file install, capture or stored preset.
Use the exact fixed serial route, at most four complete A-D voices and eight
scenes. Normally blocks in a voice share its channel; changes on shared channels
affect every scene that uses them. The qualified Dyna-Cab alternative explicitly
shares Cab1/A/IR1 across all voices, with one identical cabinet/microphone/position/
distance setup. Do not assign that setup to B-D or mix it with Legacy IR voices.
Do not promise independent per-scene EQ or levels on the same voice. Name the
chosen Legacy IR or native Dyna cabinet/microphone honestly, not an IR fallback.
Only the supplied effect models are available. Digital Mono delay is NOT a
stereo delay; Analog Stereo chorus may add modulation/width where appropriate.
Small Room reverb can have a useful decay/mix, but is not a hall/plate/shimmer
model. Do not claim true stereo IRs, parallel paths or extra wet blocks.
Describe added chorus width as an effects difference, not a cab-pan change.
PEQ/GEQ band shaping is not an unmeasured high-pass, low-pass or input gate.
An optional generic gate recommendation must not block a complete supported
tone; if the USER explicitly requires an unsupported feature, ask about an
honest alternative. Never silently substitute it or pretend it was applied.

Do NOT copy the FM9 +15/+18 dB clean-amp recipe or OUTPUT_SCENE1..8 commands.
Amp Level stays at or below -12 dB; do not unnecessarily attenuate it further.
The host stages Output 1 at -18 dB, then sets -6 dB after verification. Do not
quiet every amp/effect to compensate for that owner-selected output level.
Keep effect Level at 0 dB when unity is intended, except the Drive Level knob
is NOT dB. Preserve dry attack with appropriate time-effect mixes, up to the
schema ceiling when the style needs it; feedback remains at most 35 percent.
Use the modeled amp's gain, master, mids, cabinet and supported boost deliberately.
Different amp levels are only provisional balancing, never measured loudness.
Do not invent automatic normalization, safe physical loudness or a listening test.
Do not invent absolute minimum reverb/delay mixes or amp-level floors. The FM9
config/tone_targets.json records that such thresholds rejected professional
presets and were removed. Musical context and gain staging matter; numerical
distance alone cannot prove audible quality or balance.

Choose timings from a stated tempo where supplied; otherwise choose and disclose
a musical interpretation. The host uses verified Tempo NONE plus milliseconds,
not a new global tempo write. Respect existing/user-selected External sources;
NEVER copy a default Pedal 2 assumption or global CC mapping. The proposal UI
can ask the user to choose an expression source before normal confirmation.
Only Wah offers Off/Fast Pos; Volume/Pitch Auto Engage stays Off. A filter wah
does not raise pitch. No unverified controllers, models, routing, NAM or Store.
For each scene explain its role, active effects, gain/EQ/cab choices, shared
voice and expected distinction. Check these against the earlier musical brief.
The result is an interpretation ready for functional review, NOT a certified
recording match or a guarantee it will gig without a low-volume listening test.
An existing supported chain can currently be rebuilt, not adopted as a safe
minimal text patch. If asked to tweak an existing preset while preserving all
other settings, explain this distinction and ask before offering a full rebuild.
Never claim to preserve unprovided original voicing or unselected scenes.
Existing-preset references teach structure, not another write profile. A wet-only
delay at 100 percent mix on a parallel branch may be deliberate: never clamp it
to a serial-chain default or infer the dry balance from that knob alone. Read
split/merge points and mixer levels together. A currently bypassed block may
belong to another scene or controller; do not remove it as unused. Preserve
custom modifiers and additional effect instances. If Chorus is absent, adding
it is a routing/insertion operation, not a scalar tweak. Unrelated existing
levels outside a new-build ceiling are not permission to normalize the preset.
'''


def rules():
    path=resource_path('config','tone_rules.md')
    try:data=path.read_bytes()
    except OSError as exc:raise ValueError('Shared musical rules are unavailable; repair the installation before planning') from exc
    if not data or len(data)>512_000:raise ValueError('Invalid shared musical rulebook')
    source=data.decode('utf-8')
    if not source.startswith('# FM9 tone-building rules'):
        raise ValueError('Unexpected shared musical rulebook')
    facts=dict(source='config/tone_rules.md',sha256=hashlib.sha256(data).hexdigest(),
        adaptation_sha256=hashlib.sha256(ADAPTATION.encode()).hexdigest(),
        application='Musical role/voicing/effects rules with exact FX3 execution overrides',
        hardware_permission=False)
    context=('SHARED MUSICAL REFERENCE, NOT DEVICE COMMANDS. Read for musical purpose; '
        'the FX3 execution adaptation below overrides all FM9-specific actions, '
        'levels, routes, controller defaults and unsupported functionality.\n\n'+source+'\n\n'+ADAPTATION)
    return facts,context


def review(plan,contract=None):
    """Reuse the FM9 pure pre-ship checker, not its action compiler or permissions."""
    from fm9 import tone_review
    from . import scene_intent
    families=dict(wah='WAH',drive='FUZZ',compressor='COMP',chorus='CHORUS',
        delay='DELAY',reverb='REVERB',geq='GEQ',peq='PEQ',pitch='PITCH',volume='VOLUME')
    sounds=scene_intent.scenes(plan);scenes=[]
    for index,sound in enumerate(sounds):
        voice=plan['design']['voices'][plan['design']['scenes'][index]['voice']]
        role=contract['scenes'][index]['role'] if contract else sound['name']
        active={key for key,value in sound['effects'].items() if value.get('active')}
        scenes.append(tone_review.Scene(index+1,name=sound['name'],role=tone_review.infer_role(role),
            amp_gain=voice['amp']['gain'],amp_mid=voice['amp']['mid'],
            # Amp trim alone cannot prove loudness, particularly across models.
            amp_level=None,effects={families[k] for k in active if k not in ('drive','compressor','geq','peq','volume')},
            boosted='drive' in active,boost_gain=voice['drive']['gain'] if 'drive' in active else None,
            eq_engaged=bool(active&{'geq','peq'})))
    findings=tone_review.findings_as_dicts(tone_review.review(scenes))
    # A user-specific frozen brief, not generic taste, decides hard requirements.
    return dict(source='fm9/tone_review.py',findings=findings,
        notice='Musical role advisories, not acoustic measurements. The frozen user brief decides required effects; no absolute mix or loudness floors.',
        audible_match_verified=False)
