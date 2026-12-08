# Reviewed Chorus editing in the shared interface

This separate caller depends on the independently measured
[Chorus component](AFX3-CHORUS-CONTROLS-3302.md). It does not enable full rig
planning or inherit write authority from the FM9 control catalog.

## Explicit experimental selection

From a source checkout, set only this reviewed-writer flag before starting TC:

```powershell
$env:TONECOMMAND_AXEFX3_REVIEWED_CHORUS_3302='1'
tonecommand
```

Select Axe-Fx III and declare MK2. The connected unit must match the measured
33.02 identity. An existing bypassed Analog Stereo Chorus 1 must be on channel
A. The flag does not insert a block or change a model. Conflicting flags,
simulator-mode physical connection and other chassis are refused before MIDI
opens. Close other TC instances and Axe-Edit before connecting.

The Devices drawer shows Depth (%) and Mix (%) with separate ranges. Depth
accepts0-100%, Mix0-50%, both in tenths. Blank input is not zero. Preparing a
proposal sends no SET. A matching-value SEND also needs no SET. The effect
stays bypassed, and the shared-channel impact is explicit.

Use the existing PLAN, REVIEW, CONFIRM and SEND stages. Confirm the exact
target and external audio mute, arm transmission and click SEND. Enter does
not send this edit. The proposal cannot be silently changed or reused after
a target change, expiration, refusal or completed transmission. General
controls, Store and automatic Undo remain unavailable on this connection.

## Preserved boundaries

- One existing selected connection; no second MIDI owner or provider call.
- Existing authenticated same-origin routes, no new HTTP endpoint.
- Typed Chorus edits cannot use Amp, Drive, Phaser or name writers.
- Independent display and complete opaque-state preservation for each SET.
- Retained bypass, Rate, Tempo, Level, Balance, other channels and modifiers.
- No retry or automatic rollback after an uncertain result.
- No model selection, insertion, binding, NAM/IR memory, global or Store write.
- Default III connection and ordinary AI capabilities remain unchanged.

Software tests include the registered production routes with independent fake
traffic, conflicting opt-ins, zero/blank input, correct percent/range metadata,
unavailable and active-block refusal, cross-writer actions and the shipped
JavaScript lifecycle. Existing Amp/name/Phaser/Drive stages remain covered.
Language keys and shipped pack hashes are refreshed using the project tool;
missing translations retain the English base text.

The native component results do not prove this UI caller. A separate actual
browser/native SEND checkpoint must record the clean runtime source, full
consent/button sequence, independent editor comparisons and original-state
restoration. It must not be inferred from injected HTTP tests.
