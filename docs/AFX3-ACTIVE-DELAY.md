# Active Digital Mono Delay scalar qualification

This focused slice retains either existing bypass state for the three already
mapped Delay1/channel A Digital Mono settings on exact MK2 FW33.02.20261113.

| Shared setting | III word | Existing range |
| --- | ---: | --- |
| DELAY_TIME |2|1-2000 milliseconds|
| DELAY_FEED |4|0-35 percent|
| DELAY_MIX |17|0-50 percent|

Both observed Tempo words remain zero; the existing independent formatted
Tempo NONE readback is retained. Modifier ownership, model0, channelA, complete layout/identity,
strict finite ranges and signed feedback-zero encoding remain unchanged.
Every proposal and write observes afresh; a changed bypass after Review still
refuses even though either initial bypass state can qualify.

No model selection, automatic enable, scene/channel/level/modifier/controller
write, new output permit, default capability, Store or physicalMK1 promotion.
The existing explicit scalar/AI writer must still be selected. Monitoring
mute, complete unrelated-state preservation and stop/latch on uncertainty
remain; no automatic retry/rollback or physical limiter is introduced.

Native qualification is pending on this new source. Synthetic tests alone
must not be described as a completed hardware qualification. The owner has
authorized muted preset329/noStore with reference326/328 preserved.

Software gates:345 mandatory and affected tests passed on Windows/Python3.12,
including active/bypassed read-write-restoration, dependency/refusal faults,
unknown-write latching, old scalar/batch/planner and scene-transition cases.
Report:active-delay-precommit-20261223.xml. This count is not hardware evidence.
