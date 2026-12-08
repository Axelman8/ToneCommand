# Axe-Fx III 33.02 existing Reverb scalar component

Separate acceptance component for existing bypassed Reverb 1/channel A,
Room: Small Room model ordinal 0, on measured identity `33.02.20261113` and
declared MK2. Four complete 71-word channels, 284 words total. Other models,
channels, instances, firmware identities and physical MK1 are not qualified.

| Control | Parameter | Admitted values | Positive SET | Bulk law |
| --- | ---: | --- | --- | --- |
| Time | 1 | 0.1-10 seconds, tenths | 0x09, seconds | Linear 0.1-100 seconds |
| Mix | 13 | 0-50%, tenths | 0x09, percent/100 | Linear 0-100% |

Mix zero uses 0x52 normalized 0.0, not the 0x09 zero-GET sentinel. Negative
zero is canonical. Time zero and nonfinite, imprecise or out-of-range values
are refused, not silently clamped. Independent literal scalar displays use
seconds and percent. Model identity is read from bulk; model display parameter
0 is absent from the final output boundary.

## Review, preservation and limits

`ReverbWriter.review_reverb(ReverbEdit(preset, control, value))` produces a
connection-owned expiring single-use review. Apply requires external audio
mute, the same complete target context and coherent independent display and
bulk value. A matching value sends no SET. Direct, cross-thread, foreign,
expired and replayed writes are refused by the final output boundary.

Every unrequested observed word, including unknown/system blocks, all modifier
records, names, current scene/channel/bypass and complete grid/cables must
remain unchanged. A modifier targeting the scalar is refused even when its
source is NONE. Reverb stays bypassed; other scenes sharing channel A share
the intended scalar edit. Readback settles and compares both representations.
An uncertain result latches the connection with no write retry, automatic
rollback, reload or Undo. External mute is not a physical audio limiter.

No model, level, bypass, insertion, channel, scene, modifier, global, IR/NAM
or Store writes. No default planner, GUI registration or general executor
capability is enabled by this component.

## Native acceptance, 8 December 2026

Muted test preset 329 retained its original 14-block/13-cable chain. Presets
326/328 were not used. Two matching-value requests sent no SET. Two reviewed
SETs changed Time to 2.7 seconds and Mix to 25%; two separate explicit writes
restored 1.8 seconds and 15%. Independent Axe-Edit III 1.15.04 ordinary semantic
UIA matched changed and restored values, model, bypass, Level 0 dB, Balance 0
and Thru bypass mode. This is not a desktop screenshot or audible-tone claim.

Six further boundary/restore SETs passed: Time 0.1/10/1.8 seconds and Mix
0/50/15%. The zero setter used normalized 0.0. All ten scalar SETs preserved
complete unrequested observed state and retained bypass. The entire original
preset returned exactly; the editor independently matched the restored state:

`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.

No preset was stored and no NAM/IR/global/firmware write was made. Independent
injected-traffic tests cover literal codecs, unit/domain laws, true Mix zero,
opaque preservation, unsafe model-query refusal, strict target/model/channel/
modifier/identity gates and uncertain outcomes without retransmission.
Exact committed-source and any optional GUI results are recorded separately.
