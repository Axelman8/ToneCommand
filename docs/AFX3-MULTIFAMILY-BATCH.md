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

## Public component evidence, 23 December 2026

Exact clean public `bc2b04b7a3c5aba5ab7ae6a16b557a5aa00a238c` passed a
three-setting batch on muted329/S1/MK2 FW33.02.20261113: existing active
Double Verb Vibrato Gain1.8->2.3, bypassed Digital Mono Delay Mix15->17 and
bypassed Small Room Reverb Mix15->17. Three exact SETs, unchanged60s deadline,
independent formatted device readback and complete unrelated-state preservation.
Ordinary Axe-Edit1.15.09 independently confirmed all three models, values,
bypass/channel/level contexts and DelayTempoNone. A separately reviewed
three-SET restoration passed the same comparisons and fresh full-state check.
Original observation digest is
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
Reports:multifamily-public-native-{baseline,apply,restore,read}-20261223.json
and editor-{baseline,apply,restore} comparisons. No Store, scene recall,
model/controller/level/global/NAM/IR write, retry or automatic rollback.
Bypassed effects remained bypassed. This is native component proof, not an
actual public-provider/GUI request, listening or physicalMK1 qualification.

Software:497 mandatory/affected tests passed on public source. A bounded local
full run passed5861tests/18skips, with only the unchanged Windows1314 symlink
fixture deselected after reproducing that host limitation on the old base.
CI assertions remain unchanged. The consuming-fork integration gates passed
713tests, including preserved origin/new-request/runtime/language guards.
Its actual saved-Codex three-setting browser/SEND test remains pending until
the clean integration source is committed and separately verified.
