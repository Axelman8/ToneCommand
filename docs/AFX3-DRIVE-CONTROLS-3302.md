# Axe-Fx III 33.02 existing Drive scalar component

8 December 2026. Separate non-NAM increment, not a new model selector or general
AI capability. Shared FM9 vocabulary is reused only after comparison with the
actual III context and retained historical III measurements.

## Explicit scope

- Exact observed 33.02.20261113 identity, owner-declared MK2.
- Existing bypassed Drive 1/channel A, T808 Mod model ordinal 8 only.
- Four complete 44-word channels, 176 words total. Other channels stay opaque.
- Drive: parameter 1, 0-10; Tone: parameter 2, 0-10; Mix: parameter 4, 0-100%.
- Finite values in tenths, no clamping. Level, Balance and all other words stay
  unchanged. The effect remains bypassed; engaging it is a separate operation.
- Positive SETs use subcommand 0x09 with display / 10 (Drive/Tone) or / 100 (Mix).
  Exact zero uses 0x52 with positive float zero, not the 0x09 zero-GET sentinel.
  Negative floating zero is canonicalized to the same explicit zero frame.

This does not qualify the other Drive models, other channels/instances,
physical MK1 or another firmware identity. The normal adapter remains read-only.

## Typed review and verification

`DriveWriter.review_drive(DriveEdit(preset, control, value))` reads the exact
target and complete observed preset and requires an independent display GET
consistent with the addressed bulk word. Applying that exact unexpired review
requires confirmed external mute. Matching values send no SET.

The final output boundary permits only literal measured GETs plus one exact
thread-bound SET. Target changes, modifier ownership (including source NONE),
active rather than bypassed Drive, model/channel/layout drift and unrequested
state changes refuse the operation. Reviews are consumed once; uncertain writes
latch the connection. Reads settle, but writes are never retried. There is no
automatic restore, model loading, insertion, modifier/global edit or Store.

All counted blocks, including unknown blocks and system 200/201, all 32 modifier
records, names, current scene/channel/bypass, cables and unaddressed words are
preserved. Shared-channel impact and retained bypass are explicit in preview.

## Hardware evidence

Muted test preset 329, scene 1; the existing original 14-block/13-cable chain
was not replaced. T808 Mod was already bypassed on Drive A. Ordinary Axe-Edit
III 1.15.04 semantic UIA baseline: Drive 0.00, Tone 5.00, Mix 100.0%, Level 0.00,
Balance 0.0, Input Select Left, Bypass Mode Thru.

| Stage | Drive | Tone | Mix | Result |
|---|---:|---:|---:|---|
| Three matching-value requests | 0 | 5 | 100% | Display/bulk coherent, no SET, whole original preserved |
| Three reviewed native writes | 3 | 6 | 80% | Each display/full-state check passed; independent editor matched |
| Three explicit restore writes | 0 | 5 | 100% | Zero setter verified; full original preset matched |
| Seven further boundary/restore writes | 10 then 0 | 0, 10, then 5 | 0 then 100% | All display/preservation checks passed, full original restored |

Thirteen native scalar SETs passed, including explicit zero on all three
controls and positive upper endpoints. Independent ordinary editor semantic UIA
confirmed changed/restored values, retained Level/Balance, model and bypass.
No desktop screenshot is claimed while the foreground desktop is unavailable.

The restored full observation matches original329 digest
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
No preset was saved, no scene/map/level was rewritten, and presets 326/328 were
not used. There were no NAM/IR/global/firmware writes. Readback does not prove
physical loudness or musical tone quality.

## Software tests

```powershell
$env:TONECOMMAND_SIM='1'
python -m pytest tests/test_axefx3_drive_writer.py -q
```

Independent injected traffic covers encoding, explicit-zero versus GET,
metadata/units, opaque preservation, modifiers, stale/forged reviews, active
Drive refusal, uncertainty and direct/cross-thread output. Synthetic tests do
not grant extra hardware capability. The separate reviewed UI caller follows
as another contribution.
