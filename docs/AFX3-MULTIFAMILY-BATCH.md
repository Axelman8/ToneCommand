# Optional three-setting Amp/Delay/Reverb caller

This slice follows the separate active-Delay qualification and the finite
Reverb batch. Select only `TONECOMMAND_AXEFX3_AI_MULTIFAMILY_3302=1` for the
experimental MK2 current-sound caller. Other writer flags refuse overlap.
Default connections stay read-only. The older `AI_BATCH_3302` Reverb-only
profile still admits only one or two Reverb settings; it is not widened.

| Existing block1/channel A | Already mapped controls |
| --- | --- |
| Amp, separately measured model/Level contexts only | Gain, Mid |
| Delay, Digital Mono/Tempo NONE only | Time, Feedback, Mix |
| Reverb, Room: Small Room only | Time, Mix |

At most three distinct controls per proposal. All must match the fresh actual
state, ranges, small Amp delta, model/channel/dependency/modifier conditions.
The planner sees only the currently available subset, not a model catalog as
permission. Unsupported requests need clarification or an explicit limitation,
not an invented full tone. No model selection, effect creation/enable, routing,
scene/channel/controller/level change or Store. PhysicalMK1 remains separate.

Example: "Give this current sound a little more sustain, echo and space.
Preserve the amp model, levels, routing, scene assignments and everything else;
do not save." The planner may propose measured Gain, Delay Mix and Reverb Mix
within the observed bounds. A bypassed effect remains bypassed; this request
does not grant an automatic enable or audible-result claim.

The ordinary Review shows all before/after rows and actual block names.
One target/mute consent covers that exact immutable finite list, not future
requests. One click-only SEND consumes the ticket. All settings retain the
original60s deadline, independent formatted readback and complete unrelated
state checks. Partial/uncertain outcomes stop/latch; no retry or automatic
rollback/Undo. SET counts distinguish checked no-ops from actual transmissions.

Software and native acceptance are tracked separately. The public source lacks
the owner's Codex backend, so a real public-provider end-to-end run cannot be
claimed from a consuming-fork Codex test. Do not silently change accounts or
bridge/mock a planner to erase that distinction. No NAM integration is added.
