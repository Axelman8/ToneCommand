# Official33.01 Drive model qualification

Status: qualified for exact33.01.20261031 MK2 new builds. Component tests cover
all five models on A-D. Separate eight-scene native builds completed from an
existing route (167 SETs) and an empty preset (365 SETs); all eight scene maps,
final scene1 and Output-6 were verified. Each has an independent ordinary
Axe-Edit comparison of all sixteen requested Drive values and model names.
Test329 and all eight original maps were separately restored exactly, no Store.

The original ten-minute trial stopped after442 verified SETs and all eight
scene maps, before its last two actions. That failure report is retained, not
relabeled successful. A new review with the explicit bounded deadline passed;
no expired token was reused, extended in flight or automatically retried.
Existing T808 Mod functionality is unchanged. Qualification:6 November2026.

This is a bounded new-build extension, not approval for all Drive models or
all parameters. It uses the existing first-instance serial guitar route,
four channel voices and up to eight scenes. Another firmware or chassis does
not acquire write rights from the catalog. No global, NAM or IR data is written.

## Exact choices and primary controls

| Model | Ordinal | `gain` in a design | `tone` in a design |
|---|---:|---|---|
| Rat Distortion | 0 | Distortion | Filter |
| PI Fuzz | 1 | Sustain | Tone |
| T808 OD | 6 | Drive | Tone |
| T808 Mod | 8 | Drive | Tone |
| Blues OD | 15 | Gain | Tone |

These are model-specific names for the two measured primary controls, not
promises of universal gain/EQ behavior. Level is a 0-10 knob, not dB; the
host's existing new-build ceiling remains2.5. Mix is a percentage. Additional
knobs, switches and advanced parameters are not exposed by this extension.

An optional exact `drive.model` selects one of the qualified choices. Omission
retains T808 Mod and the existing operation path and design shape. An omitted
default and explicit T808 Mod are the same sound for scene comparison.
New choices are restricted to exact33.01.20261031 MK2 qualification; MK1 keeps
its earlier T808 Mod path until independent model qualification is available.
This is evidence separation, not a claim that the physical units sound different.

The factual current catalog contains87 public names. Its complete pinned
ordinal/name map is checked separately from the five-model write gate. It
corrects the old catalog's left/right labels for Suhr Riot entries31/37 without
rewriting historical beta evidence. Names alone never authorize a SET.

## Execution and review

Before any new Drive selector/voicing operation, Drive1 must be bypassed,
Output1 must be active on A at construction level-18 dB and the complete
channel/modifier state must be available. Level0 stages each selector. The
model reset may change only its current44-word channel; all other observed
blocks, channels, modifiers, grid, names and status must remain unchanged.
Level0 is explicitly re-established after a model reset. Gain, tone and mix
precede the final Level. Every numeric write has independent device-display
readback; even a skipped matching value is checked against that display.

The normal new-build review presents the chosen Drive and its actual primary
knob labels. Controller revisions recompile the same voicing without another
AI call. SEND still requires explicit target and external-mute confirmation,
single-use/unexpired review, full preservation and scene-map verification.
The explicit review deadline is ten minutes for small operation lists and
scales at two seconds per operation to at most thirty minutes for large builds.
It is declared when the review is created, not extended during SEND. The same
deadline is checked before every operation and again immediately before SET.
An uncertain write stops without SET retry, rollback, Store or automatic reload.
Quiet staging is not a physical limiter or proof of audible tone/loudness.

## Acceptance layers

Component tests cover all five selectors, channels A-D and the existing numeric
ranges, including0 and upper endpoints. Independent ordinary Axe-Edit reads
compare each model and all four requested values on every channel. The complete
four-model/eight-scene new-build tests separately exercise the typed review and
SEND executor. These are not selected-AI or native browser-SEND tests.

The empty-start comparison used semantic UI Automation against the verified
Axe-Edit process and exact device/preset/scene/model context. It read each
current control name/value and navigated only channel buttons, returning to A.
This worked while Windows's screensaver blocked foreground input/capture. No
security setting was changed, no login was bypassed and no screenshot is claimed
for that comparison. The existing-route comparison includes a screenshot.

Software fixtures use isolated fake AI/transports for HTTP consent, expiry,
uncertainty, controller recompilation and review rendering. A passing simulator
does not establish native support. Recorded local evidence is retained privately;
no account tokens, private slot names, capture weights or cache binary is shipped.

Existing-preset scalar editing of these additional models, all other87-model
choices, further Drive instances, advanced controls, arbitrary routing and
physical MK1 qualification remain separate work. Do not interpret this increment
as completion of the full Axe-Fx III support worklist.

## Musical reference, not protocol qualification

The manufacturer's [Blocks Guide, Drive section](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf)
explains that primary control names vary by modeled pedal. TC's exact labels
above were independently read from the current editor. The modeled Rat's
reverse Filter interpretation follows the original pedal's
[manufacturer instructions](https://c3.zzounds.com/media/RAT2_Sheet-ce9684eff457b7bf6520f17e649c740b.pdf):
increasing that control removes treble. This is musical modeling guidance,
not a measured frequency response or permission for another control/model.
