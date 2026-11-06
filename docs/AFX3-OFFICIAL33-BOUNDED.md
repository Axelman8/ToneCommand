# Official FW33.01 guitar workspace

This unofficial workspace has its own exact release profile. It does not alias
official firmware to a beta or enable the generic FM9 executor. The current
qualified identity is `33.01.20261031`; another build remains read-only until
its own verification. Windows x64, Python 3.12 and the mido backend are required
for the native bounded writer. Select MK1 or MK2 explicitly.

## Request, review, confirm, send

Select an empty preset and scene 1, enter a text request, choose 1-8 scenes and
any desired External controller sources, then generate a proposal. The selected
AI can ask a clarification; answering it does not authorize transmission.
Review each voice, scene assignment, effect setting and cabinet before confirming
the destination and external audio mute. SEND changes the edit buffer only.
There is no automatic Store, Undo, failed-write retry or preset reload.
On the independently qualified MK2 profile, permanent saving is a separate
[same-slot Store workflow](AFX3-OFFICIAL-STORE.md). It does not send an unsent
proposal or grant the AI permission to save automatically.

The route is deliberately bounded, first instances only:

```text
Input > Wah > Drive > Compressor > Amp > Cab > Chorus > Delay > Reverb
      > Graphic EQ > Parametric EQ > Pitch > Volume/Pan > Output
```

Unused effects are present but bypassed. TC accepts an empty grid or this exact
connected route, not an arbitrary existing graph. Other presets stay visible
for read-only inspection and explicit navigation; TC never clears them to fit.
Free routing, additional instances, Send/Return and feedback loops are outside
this writer. This is not a claim that every Fractal effect or parameter is enabled.

## Voices and effects

- Up to four channel voices A-D, reused explicitly across up to eight scenes.
  Scenes sharing a voice share its settings. The review compares programmed
  differences; it does not claim audible contrast or an exact recording match.
- All 336 catalogued amplifier models; gain, bass, mid, treble, master, depth,
  presence and level. A metadata refresh reads the matching editor cache and
  never grants new write permissions.
- Legacy Cab IR1 selection from named Factory or imported User cab lists.
  IR2-4 are explicitly muted. Importing names does not upload IR audio.
- Fixed, measured effect models: Cry Babe, T808 Mod, Modern VCA Compressor,
  Analog Stereo Chorus, Digital Mono Delay, Small Room Reverb, 10 Band Variable
  Q GEQ, PEQ with measured band types, Advanced Whammy and Volume.
- The separately gated MK2 Drive extension prepares Rat Distortion,
  PI Fuzz, T808 OD and Blues OD with model-specific primary knob labels.
  It remains unavailable until the full-build acceptance is finished.
  Omitted `drive.model` retains the old T808 Mod path. See
  [the exact model/channel scope](AFX3-OFFICIAL-DRIVE-MODELS.md).
- Explicit drive, compressor, chorus, delay, reverb, EQ, pitch and volume
  settings. Delay and chorus Tempo NONE are verified before absolute timing.
  Compressor automatic makeup and timing modes are explicitly OFF.

Wah, Volume and Pitch can bind to an explicitly chosen External 1 or 2.
Open DESIGN OPTIONS in the request screen to choose each source separately;
Volume and Pitch have their own selectors alongside the Wah choice. The AI
must use those per-effect choices or ask a clarification. Choosing External 2
for Wah does not also authorize that source for Volume. Leaving a field
unchanged preserves an existing supported binding, or requires a user choice
before a new binding is created.
TC preserves the measured native curve and does not change global MIDI-CC
mapping. Volume and Pitch have Auto Engage OFF. Wah Fast Pos uses shared
channel A voicing, modifier scope A and bypassed B for scenes without wah.
An unknown/custom modifier curve blocks rebuilding rather than being erased.
The separate Controllers screen can review an existing supported target's
source/Auto Engage without rebuilding the preset.

PLAN and REVIEW also show an Expression Pedals section for every active Wah,
Volume or Pitch effect in the proposal. Without a supported existing binding,
choose External 1/2 or explicitly keep the current state with no new binding.
This is not a command to remove an existing modifier. Apply the choices with
UPDATE CONTROLLER CHOICES before confirming. TC recompiles the same musical
design without another AI call, keeps all voice parameters and scene effect
states, replaces the review token and clears both SEND acknowledgements.
Fast Pos still requires a shared wah voicing; choose Off for independently
voiced wah channels. Unsupported curves remain blocked. A proposal without
active pedal effects explains how to request one instead of assigning unused
reserve blocks. No hardware write takes place before normal SEND.

## Safety and verification

External muting is a user acknowledgement, not an automatic audio limiter.
Output is staged at -18 dB during construction. At the owner's request the
final Output 1/A level is -6 dB, applied only after all scene-map checks.
This is 12 dB above the previous final default; lower physical monitoring
before auditioning. Changing this post-chain level does not add distortion,
presence or effect depth, and does not automatically alter a loaded preset.
Amp levels remain no higher than -12 dB, delay feedback
at most 35 percent, and effects have conservative parameter bounds. TC stages
channels/models bypassed, compares complete observed state after each write,
checks device-formatted scalar displays where measured and verifies all scene
maps. Discrete flags, bank/slot indices and semitones require exact equality;
one-LSB rounding tolerance applies only to continuous normalized values.
Uncertain writes stop the build and consume its permission. Partial edits can
remain; keep audio muted, inspect and reconnect. Never automatically resend.

Readback does not prove safe physical loudness, physical pedal direction,
pitch tracking or musical similarity. Audition separately at low physical level.

## Shared musical planning

The official planner reads the same `config/tone_rules.md` used by the FM9,
not a copied private rulebook. Source and adaptation fingerprints accompany
the proposal, and changes to the shared text are picked up on the next build.
The shared pure `fm9.tone_review` checker also supplies musical advisories.
Device-specific overrides take precedence: no positive clean-amp level recipe,
scene output-trim writes, stereo-delay claim, unmeasured model, extra route,
automatic controller assignment, NAM installation or Store is inherited.
The numeric-floor experiment recorded in `config/tone_targets.json` remains
rejected; no minimum effect mix is invented as proof of a good sound.

For multi-scene GUI requests, TC first freezes musical roles, contrasts and
required features, then develops concrete settings. `scene_contract` checks
the compiled official scene representation against that earlier brief. Dry
mixes, flat EQ, renamed channels, post levels and controller-owned static
positions do not manufacture another tone. Only a literal user choice can
authorize exact reuse. The same brief survives controller changes and SEND
recompilation. An invalid design gets one bounded correction on the selected
backend, never a hardware retry or weakened requirement. Existing direct API
clients can retain `scene_contract=false`; they still receive shared rules,
role advisories and factual comparisons, not a frozen-brief certificate.

Fixed effect models, four voices and safe ranges do not require tiny mixes or
low Presence. All ten supported effect families can be configured within the
existing bounds. More output is not a correction for poor gain/EQ/IR choices.
These are structural/parameter checks, not an audible-quality guarantee.

## Requests to change an existing preset

Choose **Adjust the loaded preset (all 8 scenes)** in Workflow to edit the
currently loaded preset instead of building a new one. Confirm the target and
external audio muting, then click **Read all eight existing scenes**. TC recalls
the eight scenes, reads their original channel/bypass maps and returns to the
original scene. No parameter or storage change occurs during that survey.
Describe the desired change in text. The selected AI proposes qualified scalar
changes only; review old/new values and every affected shared scene, then use
the normal CONFIRM and SEND acknowledgements. AI questions remain supported.
An unanalysed audio URL is not a supported input for this edit mode yet.

The first version retains all original blocks, connections, models, cabinets,
scene names, channel assignments, bypass states, modifiers and unproposed
parameters. Input/Output and Amp Level stay unchanged; existing values outside
new-build limits are not normalized. Every scene must have an actual change
to an active qualified block, not a renamed scene or a bypassed setting.
The engine recalls existing scenes to reach their channels; it does not rewrite
scene channel/bypass assignments. Shared channels affect all listed scenes.
The original scene and all eight maps are verified after SEND. No Store,
automatic retry, rollback or preset reload is implied. Failed verification can
leave partial edits and requires inspection/reconnection, not automatic resend.

This workflow is not a promise to edit every Fractal parameter. All existing
blocks can be preserved as opaque broadcasts, but writable controls require
the exact measured model/layout. Available first-instance controls follow the
official profile. Existing Reverb 2/A Medium Plate (model10), Time and Level,
also passed separate native/display and fresh Axe-Edit changed/restored
checks on the owner's MK2. Other Reverb 2 models/parameters remain untouched.
Controller-owned values, expression positions, tempo-linked absolute timings
and 100 percent wet parallel mixes are not silently rewritten. Unsupported
requirements must result in a scope question, not an invented implementation.
New firmware and physical MK1 acceptance remain separate from this MK2 proof.

An unsupported existing chain can now be inspected as a read-only structural
reference: expand EXISTING CHAIN REFERENCE to see its blocks, channel/bypass
readings and split/merge connections. These readings describe the current
scene only, not all eight scene maps. No factory preset data is persisted or
used to train a model. Additional models/instances, custom modifiers and wet
parallel paths are not silently converted to the fixed serial template.
A 100 percent wet delay may be intentional on a parallel branch; preserve its
mixer balance instead of applying a serial mix ceiling. A missing Chorus block
requires placement/routing support, not just a MIX write. These observations
improve musical context but grant no native write permission.

The separate **Build a new preset** workflow still accepts an empty preset or
the exact fixed chain and performs a full reviewed rebuild. It must not be used
as a silent substitute for existing-preset editing. The older route's listening
history/refine-token workflow remains separate; this new workflow starts from
current device state, not a remembered previous AI design.

## Chassis and remaining boundaries

MK1 and MK2 share this control grammar, but physical MK1 acceptance remains an
external tester responsibility; the owner's native tests use MK2. MK1 has 512
presets, 128 NAM slots and loses User Cab 2 in NAM-era firmware. MK2 has 1024
presets, 256 dedicated NAM slots and retains both User cab banks. Custom
persistent FullRes storage is 0 on MK1 and 64 on MK2. These facts do not grant
memory-writing permissions.

NAM installation/selection, Dyna-Cabs, FullRes selection, arbitrary routing,
additional effect models and automatic listening refinement
are not enabled by this release profile. Permanent Store on qualified MK2
uses the separate, explicitly confirmed same-slot workflow linked above;
it is not an AI action or automatic part of SEND. Existing older-profile acceptance
records remain preserved; they are not proof of a new firmware operation.
Official33.00 identification is read-only, not a write alias for 33.01.
The new global Digital Output Level is not modified by TC.

The saved Codex CLI planner choice is currently unavailable pending a verified
tool-free transport. The request screen explains this before generation; it
does not silently choose another account or paid backend. Earlier selected-AI
acceptance below records its historical source, not qualification of a new
runner. Manual navigation, reads and separately confirmed Store remain usable.

## Functional acceptance on 31 October 2026

The owner's MK2 with official FW33.01 and Axe-Edit III 1.15.03 passed native
component tests, including all 336 amplifier ordinals, scalar controls,
cabinet banks and eight scene recalls. A separate actual selected-AI/browser
test built four amplifier voices and eight scenes through normal REVIEW,
CONFIRM and SEND: 481 edit-buffer writes, with all eight scene maps verified.
The Controllers GUI also passed source roundtrips for Wah, Volume and Pitch;
GUI scene selection passed independently.

Axe-Edit independently compared 276 numeric/control displays across 49 block
channels. Nine controller-owned controls were excluded from static-value
comparison; their three modifier source/scope/Auto Engage dialogs were checked
separately, along with all eight scene assignments. A complete native read
after closing the editor matched the state
before inspection. No Store, NAM/IR upload, global change or listening test
was part of this acceptance. Physical MK1 acceptance remains separate.
