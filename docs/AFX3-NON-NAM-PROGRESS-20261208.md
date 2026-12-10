# Non-NAM delivery snapshot, 8 December 2026

Historical evidence snapshot. The current delivery order is the AI-first
10 December update in AFX3-NON-NAM-DELIVERY-PLAN.md. The family/UI sequence
below is retained as proof history, not a request to merge every manual UI.
New table draft24 and generic writer draft25 consume the measurements.

This is an evidence index, not a feature registry, release or deployment.
Baseline upstream remains1.6.9/c031373. The canonical broader integration
installation is unchanged. Every linked item below is a separate draft on
Axelman8/ToneCommand, not a merged monzta1/ToneCommand feature. NAM stays last.

## Qualified scalar increments

The physical fixture is a declared MK2 on exact identity33.02.20261113.
Only existing instance1/channel A and the listed model/control/range are
qualified. Other models, instances, channels and firmware identities are not
inferred from a catalog or common FM9 address. All except the isolated Phaser
fixture require the effect to remain bypassed. All tests used muted329;
326/328 were not used. No permanent preset, NAM/IR, global or firmware write.

| Family and measured fixture | Admitted controls | Component / manual caller | Component SETs / actual browser SETs |
| --- | --- | --- | --- |
| Phaser, Digital Mono | Depth0.1-9.9; Mix1-99%, tenths | [5](https://github.com/Axelman8/ToneCommand/pull/5) / [7](https://github.com/Axelman8/ToneCommand/pull/7) | 10 / 4 |
| Drive, T808 Mod | Drive/Tone0-10; Mix0-100%, tenths | [8](https://github.com/Axelman8/ToneCommand/pull/8) / [9](https://github.com/Axelman8/ToneCommand/pull/9) | 19 / 6 |
| Chorus, Analog Stereo | Depth0-100%; Mix0-50%, tenths | [12](https://github.com/Axelman8/ToneCommand/pull/12) / [13](https://github.com/Axelman8/ToneCommand/pull/13) | 14 / 4 |
| Delay, Digital Mono | Time1-2000ms integer; Feedback0-35%; Mix0-50%, tenths | [14](https://github.com/Axelman8/ToneCommand/pull/14) / [15](https://github.com/Axelman8/ToneCommand/pull/15) | 20 / 6 |
| Reverb, Room: Small Room | Time0.1-10sec; Mix0-50%, tenths | [17](https://github.com/Axelman8/ToneCommand/pull/17) / [18](https://github.com/Axelman8/ToneCommand/pull/18) | 14 / 4 |
| Compressor, Modern VCA | Threshold-60..0dB; Mix0-100%, tenths | [19](https://github.com/Axelman8/ToneCommand/pull/19) / [20](https://github.com/Axelman8/ToneCommand/pull/20) | 13 / 4 |
| Graphic EQ, 10 Band Variable Q | Ten band gains-12..12dB, tenths | [21](https://github.com/Axelman8/ToneCommand/pull/21) / [22](https://github.com/Axelman8/ToneCommand/pull/22) | 70 / 20 |

The batch contains160 component scalar SETs and48 actual browser scalar SETs,
plus the twelve separate bypass SETs below:220 qualified parameter/bypass SETs
with explicit restoration. Scene recalls and diagnostic reads are separate
operations, not included in this count. The latest caller's full local suite
passed5,412 tests with18 skipped; exact per-contribution counts are in each PR.

A subsequent [completion-strip follow-up23](https://github.com/Axelman8/ToneCommand/pull/23)
adds two separately counted native browser SETs and a verified no-write request.
It replaces the stale proposal-ready footer after SEND, without new write
authority. Including this UX acceptance brings the recorded SET count to222;
the24-control scalar surface itself is unchanged.

These are24 scalar controls, not every Fractal parameter. Every admitted
component SET had settled independent scalar display plus complete observed
state preservation. Explicit zero setters are distinct: signed Delay Feedback
zero0.5, signed Compressor Threshold zero0.75, EQ zero0.5 and ordinary percent
zero0.0. Phaser zero is not admitted. No silent clamping or generic zero-GET
sentinel is used as a setter. Existing Delay Tempo NONE is independently
required, not automatically changed by these contributions. Compressor
automatic modes must already be OFF; levels and timing remain unchanged.

Each caller is a separately tested authenticated real Chrome/shared-page/
native-server workflow, not an HTTP mock. One setting per proposal, explicit
target/mute consent, REVIEW, CONFIRM, arm and click SEND. Blank input is not
zero. The process opt-ins select one writer, never combined authority.
No ordinary AI-planner or generic executor capability is enabled by these
drafts; a caller pass is not full rig planning. General AI support remains
unqualified until a separate consuming-workflow contribution is accepted.

## Scenes, bypass and presentation

- [Survey10](https://github.com/Axelman8/ToneCommand/pull/10) repeated all eight
  original channel/bypass maps, returned the original scene and preserved
  complete state. Independent editor current-grid labels matched112 entries;
  separate scene names/channel matrix matched. Scene Mgr bypass labels were
  stale and explicitly rejected. Survey performs scene recalls, so it requires
  target/mute consent and is not an implicit read-only background poll.
- [Bypass11](https://github.com/Axelman8/ToneCommand/pull/11) qualified twelve
  native SETs on five existing A fixtures: Drive, Compressor, Chorus, Delay
  and Reverb. Each change preserved seven unrelated scene maps, all opaque
  words, modifiers and routing. A second-scene exact-head Drive trial passed.
  This is a separate component, not ordinary planner/GUI registration.
- Changed-state all-eight-map surveys additionally passed for Chorus, Delay,
  Reverb, Compressor and Graphic EQ. Do not infer this extra checkpoint for
  another group merely from its current-scene whole-block comparison.
- [Status16](https://github.com/Axelman8/ToneCommand/pull/16) distinguishes
  pending, verified write, verified matching-value no-op and unverified SEND.
  The exact-head native browser no-op and positive Reverb/Compressor/EQ caller
  checkpoints support the presentation change without new write authority.

## Evidence limits and retained failures

Independent Axe-Edit III1.15.04 ordinary semantic UIA matched changed/restored
numeric values and retained model/bypass/levels and relevant timing/modes.
This is not a physical desktop screenshot, pedal-direction, audible-tone,
scene-loudness or audio-limiter claim. Initial private-helper preflight and
startup/format failures are retained and distinguished from successful tests.

A private Delay model-display inventory and its isolated reproduction changed
five unrequested Delay words despite sending no SET. A separately qualified
saved329 recall restored the original state each time. This reconfirmed the
canonical fork's existing bulk-only rule for model selectors. The unshipped
diagnostic was not the default app path; the final Delay component refuses
that query and no preservation mask was widened. Numeric Compressor Threshold
parameter0 and numeric EQ band1 parameter0 are different, measured operations.

Every completed scalar/caller checkpoint restored the complete original329
observation, not just displayed values. The isolated Phaser fixture was removed
by the separately qualified original-preset recall. Restoration reference:

`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.

Local full suites explicitly exclude the inherited Windows symlink-privilege
setup fixture; skipped tests and a USB-discovery warning are reported in each
PR. CI was not weakened. Remote macOS jobs repeatedly cancelled before any
step; successful Windows/Linux jobs are not equivalent to a green aggregate.
Exact-head remote CI and maintainer acceptance remain separate completion
conditions. No physical MK1 qualification is implied by these MK2 results.

One Windows shard on the original PR22 run also hit a15-second Node subprocess
timeout in the unchanged device-selector rendering test, rather than a failed
rendering assertion. The failed log is retained and a bounded failed-jobs rerun
was requested. This is not a reason to skip tests, relax device guards or claim
that the aggregate passed; its exact rerun result must be checked separately.

## Next delivery order

1. Review/land small foundations and these explicit components/callers in their
   dependency order. A fork draft is not yet a production feature. Avoid one
   broad integration merge.
2. Qualify more useful controls, model/instance/channel operations and normal
   AI planning/reference/clarification integration, without losing approved
   existing behavior. A model-name list alone is not model selection.
3. Add independently tested scene/channel construction, free routing and user
   controller binding. Send/Return feedback analysis remains separate.
4. Complete Legacy Cab/mixer, DynaCab and FullRes workflows with the appropriate
   chassis/storage proof. MK1 and MK2 are not separate app forks.
5. Finish existing-preset retention, numbering349, backup/restore350 and Store
   with explicit permanent-save consent and independently verified recovery.
6. Finish end-to-end AI/GUI regressions and physical MK1 acceptance, then NAM
   inventory/installation/account work last. No deadline or support percentage
   in this snapshot substitutes for those remaining tests.
