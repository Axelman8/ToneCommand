# Axe-Fx III 33.02 existing Chorus scalar component

Separate non-NAM increment, not a model selector or general AI capability.
Shared control vocabulary is reused only after comparison with the actual
Axe-Fx III context and retained historical III measurements.

## Explicit scope

- Exact measured identity, firmware `33.02.20261113`, declared MK2.
- Existing bypassed Chorus 1/channel A, Analog Stereo model ordinal 3 only.
- Four complete 32-word channels, 128 words total; other channels stay opaque.
- Depth: parameter4, 0-100%. Mix: parameter10, 0-50% under this bounded policy.
- Finite values in tenths, no clamping. Rate, Tempo, Level, Balance, bypass and
  all unaddressed words remain unchanged.
- Positive SETs use subcommand0x09 with percent/100. Exact zero uses0x52 with
  positive float zero, not the0x09 zero-GET sentinel. Negative zero is canonical.

Other models, channels, instances, firmware identities and physical MK1 are
not qualified. The ordinary adapter remains read-only. Engaging the effect
is a different operation, not a hidden side effect of scalar preparation.

## Review and verification

`ChorusWriter.review_chorus(ChorusEdit(preset, control, value))` requires the
exact current fixture, a complete stable observation and independent percent
display GET consistent with the addressed word. An unexpired connection-owned
review, current target and external-mute confirmation are required at apply.
Matching values send no SET.

The final output boundary permits only literal GETs and one exact single-use
thread-bound SET. Modifier-owned targets, including source NONE, are refused.
Changed target, model, channel, bypass or opaque context refuses the operation.
All counted blocks, including unknown and system blocks200/201, all32 modifier
records, names and grid/cables are preserved. Other scenes sharing Chorus A
intentionally share these scalar settings; preview states that impact.

Readback settles, but SETs are never retried. Uncertain outcomes latch the
connection with no automatic rollback, preset reload or Undo. No insertion,
model, timing, level, controller, NAM, IR memory, global or Store write exists.

## Native and independent editor evidence

8 December2026, muted test329, original14-block/13-cable chain retained and
326/328 unchanged. Initial independent display and whole-block reads agreed
on Depth35% and Mix20%, leaving the complete original observation unchanged.
Ordinary Axe-Edit III1.15.04 independently matched Analog Stereo, Depth35%,
Mix20%, Rate0.700Hz, TempoNone, Level0dB, Balance0 and Bypass ModeThru.

Two matching-value native requests sent no SET. Two reviewed native writes
set Depth45% and Mix25%. The independent editor matched both changed values
and retained timing/level/model/bypass. Two explicit reviewed writes restored
35/20%; complete original329 returned exactly and the editor matched again.
The initial private editor helper attempted comparison before startup had
connected; it stopped without any parameter input. The helper now waits for
the exact connected preset/scene before comparison. No production gate was
weakened and no screenshot or physical-tone claim is made.

Six further boundary/restore SETs verified Depth0%,100%,35% and Mix0%,50%,20%.
Both zero setters were real writes with independent display and full-state
verification, not matching-value or GET-only successes. Ten native scalar SETs
and two matching-value no-ops passed in total. The complete original329 digest
returned exactly:
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
Committed-source follow-up results are recorded separately.
Native component proof does not itself qualify a GUI caller or AI builder.
No preset is stored and no physical limiter or measured sound match is claimed.

## Software tests

Independent injected traffic covers percent encoding, explicit-zero versus
GET, strict units and fixed buffers, opaque preservation, modifiers, stale or
forged reviews, active-block refusal, uncertainty and direct/cross-thread
output. The uncertainty handler is explicitly audited. Synthetic tests grant
no additional hardware capability. The separate reviewed UI caller follows
as another contribution.
