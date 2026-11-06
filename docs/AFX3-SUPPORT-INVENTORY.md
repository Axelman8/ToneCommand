# Axe-Fx III support inventory

3 November 2026. This is an implementation inventory, not a firmware override.
Keep device features, metadata, native verification and AI/GUI execution separate.

## Reproduce without hardware

```powershell
python -m tools.axefx3_support_inventory --firmware 33.01.20261031 --chassis mk2
python -m tools.axefx3_support_inventory --firmware 33.01.20261031 --chassis mk2 --cache path\effectDefinitions_10_33p1.cache
```

The first command needs no editor, device or credentials. The second consumes an
explicit regular local cache, validates every declared record to EOF and discards
private IR/NAM slot names and special tables. It does not launch Axe-Edit, open
MIDI, change a catalog, qualify firmware or enable writes. No binary is shipped.
The parser reuses the attributed strict Gen-3 grammar in `amp_cache`.

The hardware baseline is the manufacturer's [November 2026 Blocks Guide, page 3](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf).
Its 43 block families are inventory facts, not TC capabilities. Physical instance
counts are not the four-ID reservation spans in the FM9 catalog.

## Current denominators

| Layer | Inspected result | What it does not mean |
|---|---:|---|
| Official device block families | 43 | Not 43 executable AI effect families. |
| Local official33.01 fixed route | 14 first-instance block families | Not free routing or additional instances. |
| Local fixed-route numeric controls | 72 | Excludes separate model, bypass, channel, CAB and controller operations. |
| Local33.01 cache records | 2,882 | Includes settings/selectors outside guitar blocks, not verified SETs. |
| FM9 catalog definitions | 2,052 | Candidates for reuse, not FX3 parameter addresses or permissions. |

Only eighteen cache sections are currently assigned to previously identified
block families. Forty remaining sections are explicitly unmapped rather than
silently dropped or guessed. Missing cache data is `null`, not a fictitious zero.
The JSON includes actual loaded control names, model counts, bounded instance
scope, declared chassis storage policy and unresolved gaps. Current existing-only
extensions are listed separately from the unchanged fixed-route numeric count.

The separately gated Drive extension prepares five exact new-build model
choices on MK2 and retains the old T808 Mod choice while held. Its87-name current
catalog remains factual metadata, not87 writable models. The inventory reports
these chassis-specific choices without promoting physical MK1 acceptance or
changing the72-control denominator. See
[Drive qualification](AFX3-OFFICIAL-DRIVE-MODELS.md).

The local application and upstream review slices are not equivalent. Upstream
main at inspected commit `b436b2b` has the merged read-only identity and observation
foundations. Drafts #299-#304 add bounded observation, scalar, survey, provider and
shared-UI pieces; they are not a port of every local effect or NAM workflow.
The retained legacy profile is also not permission for a newer official build.

## First selected expansion: advanced Amp controls

Amp has142 metadata records but only eight numeric tone controls in the fixed
builder. Some other records are selectors/flags already handled separately;
subtracting eight is not a reliable count of missing tone knobs. It is still the
largest mapped musical parameter family with a substantial implementation gap.

The existing-preset extension is deliberately scoped to official33.01,
MK2 and four explicit existing Amp1 model/channel pairs. It preserves models, routing, names, all scene
maps, modifiers and Input/Output/Amp Level. It does not add fields to a new-build
voice or promote the additional controls to every amp model/chassis/channel.

| Shared vocabulary | Measured III parameter | FM9 candidate parameter | Bounded display range |
|---|---:|---:|---|
| `DISTORT_TRIM` / Input Trim | 47 | 53 | 0.5-2.0 |
| `DISTORT_MVTRIM` / Master Volume Trim | 77 | 83 | 0.5-1.5 |
| `DISTORT_HITREBLE` / High Treble | 97 | 103 | -3 to +3 dB |

This directly demonstrates why the product byte alone is not enough. These III
SETs take physical float values. The two trim bulk laws are logarithmic over
0.1-10; High Treble is linear over -12 to +12 dB. Cache bounds are named
`metadata_minimum`/`metadata_maximum`, not asserted to be display ranges or SET
units. Only independently measured codecs may supply such conversions.

Native anchors and complete opaque-state preservation were checked on a detached
Amp fixture on muted329, with independent Axe-Edit changed/restored comparison.
The normal selected-provider proposal/review/confirm/SEND acceptance is a separate
checkpoint; it must not be inferred from those component tests. The existing edit
reference offers only qualified targets, excludes modifier-owned parameters and
rechecks parameter-specific model/channel qualification before SET. All other
existing controls retain their previous acceptance scope.

The next expansion uses a separate qualification set for each parameter.
Entries are explicit `(model ordinal, channel index)` pairs, not independent
model and channel lists: measuring model0/A and model14/B does not qualify
model0/B, model14/A, or another parameter on either pair. The planning reference
and inventory expose those exact pairs, human labels, units and musical purpose;
the review retains the technical identifier next to the readable name. These
qualification sets currently contain these independently measured pairs:

| Model ordinal | Model | Channel |
|---:|---|---|
| 0 | 59 Bassguy Bright | A |
| 14 | Brit 800 2204 High | B |
| 121 | Vibrato Lux | C |
| 267 | USA JP IIC+ Yellow | D |

Each pair has all three controls checked at minimum, maximum and baseline in
Axe-Edit, followed by native writes with complete preservation and independent
editor comparison of changed and restored values. These checks used detached,
muted preset329 without permanent Store. Missing per-control qualification stays
blocked; model14/A and model0/B, for example, are not implied. The separate
normal AI proposal/SEND checkpoint still applies before publishing an increment.

## Existing Amp gain and brightness

Six further existing-only controls are qualified on MK2, exact official33.01.
Normal Gain remains specific to Amp1/model0/channelA. Bright Cap, Boost, Cut, Fat
and Bright are independently qualified on the four explicit pairs listed above,
not inherited from trim qualification or promoted to every model/channel.

| Control | III parameter | FM9 candidate | Display range | Captured SET |
|---|---:|---:|---|---|
| Normal Gain / `DISTORT_DRIVE2` | 74 | 80 | 0-10 | 0x09, display / 10 |
| Bright Cap | 10 | 20 | 10-10,000 pF | 0x09, pF / 1,000,000 |
| Boost | 40 | 46 | Off / On | 0x52, explicit float 0 / 1 |
| Cut | 45 | 51 | Off / On | 0x52, explicit float 0 / 1 |
| Fat | 78 | 84 | Off / On | 0x52, explicit float 0 / 1 |
| Bright | 39 | 45 | Off / On | 0x52, explicit float 0 / 1 |

Normal Gain is the normal-input preamp gain on this dual-input model, not Amp2
or Output Level. Bright Cap has a logarithmic bulk law; switches store ordinal
0/1, not normalized65534. Repeating a verified On/Off SET is idempotent, not a
toggle. Model/channel-specific controls are offered only if no modifier owns
the target. Switch references contain numeric choices with readable labels.

Qualification includes twenty-one in-range editor anchors, twenty-five native
probe writes with complete opaque-state preservation, six separately requested
restore writes, and independent editor comparison of all six changed and
restored values. Earlier boundary-discovery entries were clamped by device
readback, not filtered by the editor; those out-of-range frames are not used
by TC. Only validated in-range controls are encodable. This is not a physical
volume limiter or an audible-tone-match test. The fixed new builder remains
at72 numeric controls; the inventory lists these six alongside the earlier
three as9 existing-only extended controls.

The five common gain/brightness controls have an additional15 context checks:
14/B,121/C and267/D. Seventy-five native scalar writes include repeated absolute
switch settings, followed by fifteen precise original restores. Ordinary
Axe-Edit comparisons check21 visible fields in changed and restored states;
both On and Off states are independently observed. Other model-specific fields,
all levels, all eight maps and the complete unrequested state are preserved.
Normal Gain is not invented on models that do not present that control.

## Further existing preamp controls

Ten additional existing-only controls have parameter-specific qualification on
exact official33.01 MK2 Amp1. All ten are qualified on model0/A; the table below
names the additional measured pairs. The new-build numeric count remains72;
existing-only Amp extensions total19 distinct parameters, not19 on every model.
Other models/channels/chassis retain their prior capabilities.

| Control | III parameter | FM9 candidate | Admitted display range |
|---|---:|---:|---|
| Boost Level | 122 | 128 | 6-18 dB |
| Saturation Drive | 105 | 111 | 2-6 |
| Low Cut Frequency | 6 | 16 | 10-200 Hz |
| Tube Hardness | 48 | 54 | 2-4 |
| Triode 1 Plate Freq | 67 | 73 | 10,000-40,000 Hz |
| Triode 2 Plate Freq | 66 | 72 | 10,000-40,000 Hz |
| Preamp Bias | 42 | 48 | 0.125-0.175 |
| Preamp Bias Excursion | 106 | 112 | 50-100% |
| Tonestack Freq | 8 | 18 | 500-1,000 Hz |
| Preamp Sag | 96 | 102 | Off / On |

Twenty-nine editor anchors,39 literal native checks and independent editor
comparison of all ten changed/restored values establish the component scope.
Low cut, tonestack and plate-frequency bulk laws are logarithmic. Hardness
SETs divide the knob value by10; bias-excursion SETs divide percent by100.
Preamp Sag uses absolute0x52 binary SETs. Other SETs use physical float units.
These addresses are not a uniform offset from the FM9 vocabulary.

Plate frequency10000Hz displays as9999.8Hz because of device quantization.
The test adopted that successful write by fresh reads without repeating it.
Typing a rounded bias display can alter hidden raw precision; the explicit
restore used the verified codec to recover the original exact raw word.
The complete original native snapshot was restored, not merely its labels.
Normal selected-AI and reviewed SEND acceptance is a separate checkpoint.

### Additional preamp context coverage

| Controls | Additional measured model/channel pairs |
|---|---|
| Boost Level, Saturation Drive, Low Cut, Tube Hardness, Triode 2 Plate Freq, Preamp Sag | Brit800/14/B, Vibrato Lux/121/C, USA JP IIC+ Yellow/267/D |
| Triode 1 Plate Freq | 14/B,121/C |
| Preamp Bias Excursion | 14/B,267/D |
| Tonestack Freq | 14/B |
| Preamp Bias | None; retains0/A only |

This adds23 qualified control/context combinations: nine on B, seven on C and
seven on D. It is not an all-model or all-channel cross-product. Native literal
SETs, independent displays and complete opaque-state checks are followed by
ordinary Axe-Edit comparison of all40 preamp fields, including the excluded
defaults, and precise restoration of the original full state and eight maps.
No capture injection or model reload is needed for these comparisons.

The C/D tonestack defaults, C zero bias excursion, D lower first-plate frequency
and B/C/D biases remain outside this increment's admitted ranges. They stay
unchanged rather than being replaced with the A channel's defaults. No new
range, controller binding, permanent Store or fixed new-build field is added.

## Existing power-amp shaping

Nine further controls are qualified for existing MK2 Amp1/model0/A on exact
official33.01. Distinct existing-only Amp extensions now total28. This does not
expand the fixed new-build count of72 or infer other chassis/model/channel pairs.

| Control | III parameter | Admitted display range | SET divisor |
|---|---:|---|---:|
| Negative Feedback | 24 | 2-4 | 100 |
| Presence Frequency | 25 | 0.5-2, dimensionless | 1 |
| Depth Frequency | 29 | 150-350 Hz | 1 |
| Master Vol Cap | 31 | 1-100 pF | 1,000,000 |
| XFormer Drive | 46 | 1-4 | 1 |
| XFormer Matching | 51 | 0.5-2 | 1 |
| Speaker Impedance | 127 | 0.5-2, dimensionless | 1 |
| PI Bias Excursion | 114 | 50-150% | 100 |
| Cathode Time Const | 94 | 2-10 ms | 1,000 |

SETs divide the display value, not the normalized bulk word. Negative Feedback
and PI excursion have linear bulk laws; the other seven use their independently
checked logarithmic domains. Presence Frequency is not Hz; Speaker Impedance
is not an ohm value or cabinet selection. No NFB Compensation, cathode resistance,
model, modifier, level, scene-map or storage operation is added.

Qualification includes36 in-range editor anchors,36 matching literal native
writes with complete opaque-state preservation and independent displays, nine
precise original restores, and ordinary Axe-Edit changed/restored comparisons.
The passive capture uses one observer only, no input callback interception and
no live agent unload; the comparison is not a captured-value replay. Current
normal AI/review/SEND acceptance remains a separately recorded checkpoint.

## Remaining workstreams

1. Continue Amp controls and validate model/channel/instance coverage explicitly.
2. Broaden effect model choice and model-specific voicing, not just effect names.
3. Add currently absent effect families and their actual scene representations.
4. Generalize placement, multiple instances and parallel routes; isolate Send/Return.
5. Add DynaCab and current-profile NAM/IR operations with their own memory checks.
6. Expand user-selected controller targets/sources/curves without global mapping guesses.
7. Treat preset storage, global settings, external Scene MIDI and firmware separately.
8. Validate chassis/storage-specific MK1 cases on MK1; preserve MK2 acceptance.

Each increment needs pure codec tests, exact identity/target validation, authorized
native writes, independent display/full-state checks, unchanged unrelated state
and real AI/GUI execution before claiming completion. No inventory entry widens
Store/CAB/NAM allowlists. External mute is not an audio limiter or a tone-match test.
