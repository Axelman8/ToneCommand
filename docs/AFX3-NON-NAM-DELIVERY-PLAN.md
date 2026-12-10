# Axe-Fx III non-NAM delivery plan

## Current direction, 10 December 2026

This update supersedes the family-by-family-first order below, following
monzta1's feedback in issue2 comment7540126459. AI planning moves to the next
delivery step, not the end of the coverage programme.

1. Reviewed upstream foundations344-348: current-head CI is green. The owner
   connector could not mark344 ready; maintainer help is requested in issue2
   comment7576936855. NAM execution remains deferred regardless of contract merge.
2. One shared-key measured settings table: draft24, 26 controls, eight families.
   Firmware/model/channel/dependency and original bypass conditions are explicit.
3. One generic preserving scalar writer: draft25, consuming24. No copied family
   writers or separate manual screens are required for the new path.
4. Wire the table to planner limits, pre-Review validation and ordinary
   Review/Confirm/Send. The initial caller is one current-sound scalar proposal;
   it does not claim bypass/scene execution, multi-action builds or new presets.
5. Qualify the refactor and consuming caller on the MK2, independently compare
   changed/restored state in Axe-Edit and retain separate audible acceptance.
   Existing component proof does not automatically qualify a new adapter.
6. Integrate the measured bypass/scene operations and expand beyond the first
   scalar caller, then model choice. Continue small focused contributions.
   Preserve the old component evidence; mark replaced drafts with links rather
   than deleting history. NAM stays last.

Manual family UI drafts7/9/13/15/18/20/22 and status follow-ups16/23 are not
proposed as separate screens to land. Reuse relevant behavior in the shared
workflow. Do not merge the whole fork or claim all hardware functions are done.

Qualification currently requires muted external monitoring. That is a test
precaution, not a physical limiter. Player auditioning policy must distinguish
bounded scalar edits from model/scene/bypass transitions and modifier-owned
levels. Do not silently remove or perpetuate a guard without explaining its
risk and collecting suitable evidence.

## Historical starting plan

8 December 2026. Target: small independently reviewable contributions toward
complete Axe-Fx III support. NAM is the final workstream, not a prerequisite for
ordinary Amp/Cab/effect rigs. This document enables no device operation.

Baseline inspected: upstream `c031373`, version 1.6.9. The broader unofficial
integration fork is not identical to upstream main. A local implementation,
available metadata, an isolated measured writer, an AI/GUI feature and a merged
upstream feature are five different states. None implies the others.

## Initial delivery batch

Hardware acceptance uses a muted MK2 and test preset 329. Preserve reference
presets 326/328. No NAM, IR-memory, global settings or firmware operations.

1. Publish this source-backed work order and acceptance criteria.
2. Qualify one missing effect increment: existing Phaser 1/A Digital Mono,
   positive Depth and Mix controls, with whole observed-state preservation.
3. Connect the qualified increment to the existing reviewed-edit stages in a
   separate contribution. Verify failures and target changes before success.
4. Publish small draft PRs with exact heads and evidence, check remote CI, then
   restore the test preset and release MIDI. If a hardware prerequisite is not
   established, report it and keep working on independent offline items.

This is a starting batch, not a claim that every Fractal parameter has been
implemented and independently qualified.

The [dated delivery snapshot](AFX3-NON-NAM-PROGRESS-20261208.md) records the
subsequent focused effect, scene and manual-UI contributions. Component proof,
caller proof, default AI availability and upstream merge status stay separate.

## Current contribution boundaries

| Area | Inspected upstream or submitted state | Remaining delivery |
|---|---|---|
| Device discovery, identity, preset/scene names and block status | Basic III read-only support is in main | Regression on each declared chassis and observed identity |
| Complete grid/block/modifier observations | Shared opt-in observation components in main | Register only where the consuming workflow is independently tested |
| Existing Amp scalar editing | Bounded components in main; [PR 344](https://github.com/monzta1/ToneCommand/pull/344) connects exact 33.02 to the reviewed UI | More parameters, exact model/channel pairs and normal AI acceptance |
| Amp model choice | [Fork PR 3](https://github.com/Axelman8/ToneCommand/pull/3), explicitly scoped model-reset component | Complete model selection, shared-channel reset acknowledgement and voicing |
| Phaser scalar editing | [Fork PR 5](https://github.com/Axelman8/ToneCommand/pull/5) and [manual UI PR 7](https://github.com/Axelman8/ToneCommand/pull/7), measured 33.02 Digital Mono 1/A Depth and Mix | Normal AI acceptance, insertion/scene/channel/model/controller increments |
| Existing Drive, Chorus, Delay, Reverb, Compressor and GEQ scalars | Separate component and manual caller drafts in the [delivery snapshot](AFX3-NON-NAM-PROGRESS-20261208.md) | General AI integration, additional controls/models/channels/instances, current upstream acceptance |
| Current scene mapping and bypass | [Survey PR 10](https://github.com/Axelman8/ToneCommand/pull/10) and [bypass PR 11](https://github.com/Axelman8/ToneCommand/pull/11), bounded native components | Independently tested caller and general scene/channel construction |
| Drive/Compressor/GEQ model names | [PR 345](https://github.com/monzta1/ToneCommand/pull/345); current 33.02 metadata in [fork PR 4](https://github.com/Axelman8/ToneCommand/pull/4) | Qualified selection and parameter writes; a name catalog alone is not support |
| Controller choices | [PR 347](https://github.com/monzta1/ToneCommand/pull/347), pure preservation/choice contract | Caller, user-visible selection, native binding, readback and physical checks |
| Generic CLI model validation | [PR 346](https://github.com/monzta1/ToneCommand/pull/346), shared improvement | Maintainer review and integration, separate from DSP capabilities |
| Editor preset numbering | [Issue 349](https://github.com/monzta1/ToneCommand/issues/349) | Explicit numbering convention; distinguish label from wire address |
| Destination backup/restore | [Issue 350](https://github.com/monzta1/ToneCommand/issues/350) | Exact backup verification and independently qualified restore before Store integration |
| NAM inventory, installation and account workflows | Historical fork work and [PR 348](https://github.com/monzta1/ToneCommand/pull/348) retained | Deferred until non-NAM work is complete; no new NAM tests in this batch |

Open draft means submitted for discussion, not accepted or merged. Existing
pending contributions do not need to be recopied into every new PR.

## Ordered functional backlog

Each row is a workstream, not a single enormous PR. Split again by operation,
family, instance, model and channel when that keeps review and proof small.

| Order | Workstream | Required outcome |
|---:|---|---|
| 1 | Current model and scalar coverage | Explicit model lists, safe model-reset semantics, qualified numeric and switch controls |
| 2 | Additional ordinary effects | Phaser first; then Flanger, Tremolo, Rotary, Filter, Enhancer and other musical families, each with its own proof |
| 3 | Grid construction and additional instances | Insert/remove/move blocks and cables; series/parallel paths; preserve unrelated routing |
| 4 | Scenes and channels | Correct per-scene bypass/channel maps; shared-channel impact shown; eight scenes are not eight independent channels |
| 5 | Controllers | User chooses source and target; preserve existing modifiers/curves; separate global CC mapping from local binding |
| 6 | Cabinet workflows | Legacy IR selection/mixer, then separate DynaCab and FullRes semantics; do not infer IR loading from model selection |
| 7 | Existing-preset editing | Fresh full survey, qualified deltas and complete preservation rather than rebuilding unrelated state |
| 8 | Numbering, destination recovery and Store | Correct wire/label mapping; verified destination backup; explicit permanent-save consent and recoverability |
| 9 | AI and GUI acceptance for every increment | Real request, readable proposal, REVIEW/CONFIRM/SEND, independent verification and clear unresolved limits |
| 10 | NAM last | Revisit chassis-specific storage, inventory/selection, installation, accounts and complete acceptance only after the preceding non-NAM work |

Global I/O, MIDI mapping and firmware installation are not automatically enabled
by completing guitar-preset effect support. Treat them as separately authorized
operations with their own recovery requirements.

## Effect-family checklist

Track these individually; do not infer availability from an FM9 family ID or
the presence of a readable block on the grid:

- Amp, Cab, Drive, Compressor, Graphic EQ, Parametric EQ.
- Wah, Volume/Pan, Pitch, Chorus, Delay, Reverb.
- Phaser, Flanger, Rotary, Tremolo, Filter, Formant, Enhancer.
- Gate/Expander, Multiband Compressor, Crossover, Mixer, Multiplexer.
- Multi-Delay, Megatap, Plex Delay, Ten-Tap Delay, Resonator, Ring Modulator.
- Synth, Vocoder, Looper, Tone Match, RTA, IR Player, Dynamic Distortion.
- Input, Output, Scene MIDI, Send and Return, with operation-specific safety.

Send/Return are separate: require a verified directed route and feedback-loop
analysis before writes. Do not combine their qualification with a bulk effect
insertion run. Device instance counts must come from the III, not the four-ID
reservation spans in the shared FM9 registry.

## Acceptance required per increment

1. Pure schema/encoding/validation tests with real accounts and MIDI isolated.
2. Exact observed firmware/chassis/model/instance/channel and fresh target state.
3. Native writes with settled independent display and whole-block readback.
4. Exact preservation of all unrequested observed words, modifiers, grid/cables,
   scene names and state. Unknown fields stay opaque, not dropped.
5. Independent ordinary Axe-Edit comparison with TC's MIDI connection released.
6. Consuming AI/GUI workflow tested separately; generic capability flags stay
   closed until that workflow has evidence. Store/restore are separate tests.
7. Test preset restored, MIDI released, evidence recorded and remote CI checked.

MK1 and MK2 share control vocabulary, but an MK2 measurement is not a physical
MK1 test. Keep shared code together and record chassis-specific evidence rather
than duplicating the application or claiming unperformed tests. Memory capacities
and NAM/User Cab Bank 2 differ. New firmware recognition alone grants no new
writer permission; retain established functionality only under an explicit,
tested compatibility policy.

Readback proves settings, not physical loudness, equal scene volume or an exact
recorded-guitar match. A listening/pedal test remains distinct from functional
verification, even when it is not part of the current unattended work block.
