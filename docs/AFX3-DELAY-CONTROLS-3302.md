# Axe-Fx III 33.02 existing Delay scalar component

Separate non-NAM acceptance component, not app/AI/GUI registration. Existing
bypassed Digital Mono Delay 1/channel A, model ordinal 0 and mono mode 0, exact
measured firmware `33.02.20261113` and declared MK2 only. Four complete 89-word
channels, 356 words total. Other identities, models, channels, instances and
physical MK1 are not qualified.

## Explicit controls and wire laws

| Control | Parameter | Admitted values | Positive SET | Bulk law |
| --- | ---: | --- | --- | --- |
| Time | 2 | Integer 1-2000 ms | 0x09, seconds | Linear 1-16000 ms |
| Feedback | 4 | 0-35%, in tenths | 0x09, percent/100 | Linear -100..100% |
| Mix | 17 | 0-50%, in tenths | 0x09, percent/100 | Linear 0..100% |

Feedback zero requires 0x52 with normalized 0.5. Mix zero requires 0x52 with
normalized 0.0. Neither is the 0x09 zero-GET sentinel. Negative zero is canonical.
Time zero is not admitted. No values are silently clamped.

Existing Tempo NONE must be independently verified by both raw word 9 and its
literal enum display GET. This component never writes Tempo, BPM, divisions,
models, Level, bypass, channels, modifiers, routes, global state, IR/NAM memory
or Store. A modifier targeting the scalar or its tempo dependency refuses the
edit, including inactive/source-NONE records.

## Preservation and review

`DelayWriter.review_delay(DelayEdit(preset, control, value))` requires fresh
exact target state and coherent independent display plus complete block data.
Apply consumes an unexpired connection-owned review and requires external
audio mute. Matching values send no SET. A final exact single-use thread-bound
permit prevents direct, cross-thread or unrelated messages from borrowing
authority. Unknown or stale context refuses before SET.

Readback settles and compares every unrequested observed block word, including
unknown and system blocks 200/201, all 32 modifiers, names, current scene/channel
and bypass, and grid/cables. The effect stays bypassed. Other scenes sharing
Delay A intentionally share these scalar settings, as stated in preview.
Uncertain writes latch the connection, with no retransmission, automatic
rollback, reload or Undo. External mute is not a measured physical limiter.

## Important model-query preservation finding

On muted test preset 329, a diagnostic display inventory began with the model-name
query, function 0x01/sub 0x10, effect 70, parameter 0. Its first complete before/after
comparison showed these otherwise unrequested Delay word changes:

| Word | Before | After |
| ---: | ---: | ---: |
| 4 | 32767 | 39320 |
| 5 | 36044 | 39320 |
| 6 | 36044 | 39320 |
| 75 | 22903 | 0 |
| 80 | 0 | 65534 |

No SET frame was sent. After explicitly restoring the saved test preset through
the previously qualified navigation path, a second diagnostic isolated the
same five changes immediately after that single model query. This is measured
on one fixture and identity, not a claim about every Fractal getter or a proven
firmware implementation cause. The failed inventory and isolation records were
retained; no preservation masks were widened to hide the difference.

A separate sequence querying only Time 2, Feedback 4, Mix 17 and Level 18 retained
the entire original state and reported 320 ms, 0%, 15% and 0 dB. Ordinary Axe-Edit
block viewing independently matched those values without this model-query
path. Model identity here comes from the complete block observation, not the
unsafe display query. Both the explicit reader and the final output boundary
refuse model display GET; the read-only default adapter is not widened.
This reconfirms the wider local integration fork's existing bulk-only rule
for model selectors; it is not evidence that the default application had
been issuing that query. The over-broad diagnostic helper was not a normal
application path and is not included in this component.

## Native acceptance, 8 December 2026

Test preset 329, original 14-block/13-cable chain retained, external audio muted,
326/328 unchanged. Three matching-value requests sent no SET. Three reviewed
SETs changed Time 450 ms, Feedback 20% and Mix 25%, with independent display and
complete observed-state preservation. Axe-Edit III 1.15.04 semantic UIA matched
all three, retained Digital Mono, Tempo None, Level 0 dB, Balance 0, Thru bypass
mode and current bypass.

Three separate explicit writes restored 320 ms, 0% and 15%. The signed-zero
Feedback setter was a real verified SET. The entire original 329 observation
returned exactly and the editor matched the restored values. No screenshot,
audible-tone, physical-loudness or pedalboard-display claim is made. No preset
was stored and no NAM/IR/global/firmware write was made.

Eight further boundary/restore SETs passed: Time 1/2000/320 ms,
Feedback 35/0%, Mix 0/50/15%. The actual Feedback-zero frame carried normalized
0.5; Mix-zero carried 0.0. Fourteen native scalar SETs and three no-ops passed
in total. Complete original 329 returned exactly:
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
Committed-source follow-up results are recorded separately.
Native component evidence does not itself qualify a GUI caller or AI builder.
Independent injected traffic covers codecs, units, tempo dependency, opaque
preservation, stale/foreign reviews, modifier/identity/model/channel refusal,
unsafe model-query refusal, true zeros and uncertain outcomes without retry.
