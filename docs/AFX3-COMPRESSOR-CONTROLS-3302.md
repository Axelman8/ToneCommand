# Axe-Fx III 33.02 existing Compressor scalar component

Separate acceptance component for existing bypassed Compressor 1/channel A,
Modern VCA Compressor model0 at parameter12, measured identity33.02.20261113
and declared MK2. Four complete37-word channels,148 words total. Other models,
instances, channels, identities and physical MK1 are not qualified.

| Control | Parameter | Admitted values | Positive/nonzero SET | Bulk law |
| --- | ---: | --- | --- | --- |
| Threshold | 0 | -60..0 dB, tenths | 0x09, literal dB | Linear -60..20 dB |
| Mix | 11 | 0..100%, tenths | 0x09, percent/100 | Linear 0..100% |

Threshold zero uses0x52 normalized0.75; Mix zero uses0x52 normalized0.0.
Neither is the0x09 zero-GET sentinel. Negative zero is canonical. No clamping,
nonfinite values, booleans or precision beyond tenths. Numeric Threshold
display parameter0 is safe in this measured fixture and is not a model-name
query; model display parameter12 is absent from the final output boundary.

Auto Makeup6 and Auto Attack/Release16 must already be OFF. Modifiers targeting
the scalar or either automatic mode refuse the proposal, including source NONE.
No automatic-mode, Level, Ratio, Attack, Release, model or bypass write occurs.

## Review and preservation

Use `CompressorWriter.review_compressor(CompressorEdit(preset,control,value))`.
Apply consumes a fresh connection-owned expiring review and requires external
audio mute and the same complete target context. Matching values send no SET.
The final output boundary refuses direct, foreign, expired, replayed and
cross-thread authority. Every unrequested observed word, unknown/system block,
modifier record, name, grid/cable and current scene/channel/bypass must remain
unchanged. Bypass is retained; scenes sharing channel A share the intended edit.

Independent literal displays and bulk values must agree after settled readback.
Uncertain writes latch and stop without retransmission, automatic restore,
reload or Undo. External mute is not a physical audio limiter. No insertion,
route, channel, scene, global, IR/NAM, Store or general AI/GUI permission.

## Acceptance evidence

8 December2026, muted329 retained its original14-block/13-cable chain;326/328
were not used. Safe numeric display GETs independently reported-36.0dB and
100.0%, with the complete original observation preserved. Ordinary Axe-Edit
III1.15.04 semantic UIA matched model, Threshold/Mix, automatic modes OFF,
Level-12dB, Ratio2, Attack10ms and Release150ms. This is not a screenshot,
audible-tone or physical-loudness claim.

Two matching-value no-ops and the changed/restored native Threshold/Mix
calibration are recorded separately from injected-traffic tests. Endpoints,
exact committed-source replay and any GUI caller require their own recorded
acceptance results in this PR; none is inferred from simulator success.
The original complete-state restoration reference is:

`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.

The initial private read-only helper refused its numeric GET in inherited
preflight before sending it. A separate corrected forwarding harness retained
the strict final read-only output boundary and verified full preservation.
No application permission was widened to work around that private helper error.

Native calibration SETs changed Threshold-30dB and Mix75%; independent editor
values and all retained controls matched. Two separate SETs restored-36dB and
100%. Five further SETs covered Threshold-60/0/-36dB and Mix0/100%. Threshold
zero was a real verified0x52 normalized0.75 SET, distinct from Mix zero0.0.
All nine calibration/boundary/restore SETs preserved every unrequested observed
word and retained bypass. The entire original329 observation returned exactly.
The independent editor matched changed, restored and final boundary values.

Fifty independent injected-traffic tests and104 mandatory/affected tests pass.
The full suite and exact committed-source follow-up remain separate results.
