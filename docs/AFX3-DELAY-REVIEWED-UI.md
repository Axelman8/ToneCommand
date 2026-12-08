# Reviewed Delay editing in the shared interface

This separate caller depends on the independently measured
[Delay component](AFX3-DELAY-CONTROLS-3302.md). It does not enable full rig
planning or inherit an FM9 parameter map.

## Explicit experimental selection

From a source checkout, set only this reviewed-writer flag before starting TC:

```powershell
$env:TONECOMMAND_AXEFX3_REVIEWED_DELAY_3302='1'
tonecommand
```

Select Axe-Fx III and declare MK2. The unit must match the measured 33.02
identity. An existing bypassed Digital Mono Delay 1 must be on channel A, with
independently verified Tempo NONE. The flag does not insert a block or change
a model or tempo. Conflicting flags, simulator-mode physical connection and
other chassis refuse before MIDI opens. Close other TC instances and Axe-Edit.

The Devices drawer offers three controls:

- Time: integer 1-2000 ms.
- Feedback: 0-35%, in tenths.
- Mix: 0-50%, in tenths.

Each has its own unit, range and step. Blank input is not zero. Feedback zero
uses the measured signed normalized setter, not the Mix-zero frame or a GET.
The effect stays bypassed, with shared-channel impact stated in preview.

Use the existing PLAN, REVIEW, CONFIRM and SEND stages. Confirm the exact
target and external audio mute, arm transmission and click SEND. Enter does
not send this edit. A stale, changed, refused or consumed proposal cannot be
reused. General controls, Store and automatic Undo remain unavailable here.

## Preserved boundaries

- One existing selected connection; no extra MIDI owner or provider call.
- Existing authenticated same-origin routes, no new HTTP endpoint.
- Typed Delay actions cannot use Amp, Drive, Phaser, Chorus or name writers.
- Independent display and complete opaque-state preservation for each SET.
- Existing Tempo NONE, bypass, Level, Balance, other channels and modifiers.
- Model identity from block data; the non-preserving model display query is
  refused at the final output boundary, not used as a getter.
- No retry or automatic rollback after an uncertain result.
- No model/tempo selection, insertion, binding, NAM/IR, global or Store write.
- Default III connection and ordinary AI capabilities remain unchanged.

Software tests include the production registered routes with independent fake
traffic, unit/range metadata, true zero and blank input, conflicting opt-ins,
tempo/model/mode/active-block refusal, cross-writer actions and the shipped
JavaScript lifecycle. Amp/name/Phaser/Drive/Chorus stages remain covered.
Language keys and shipped pack hashes are refreshed using the project tool;
missing translations retain the English base text.

Native component evidence does not prove this UI caller. A separate actual
browser/native SEND checkpoint must record the clean runtime source, full
consent/button sequence, independent editor comparisons and original-state
restoration. It must not be inferred from injected HTTP tests.

## Independent native UI acceptance

8 December 2026: actual Chrome, authenticated local HTTP, the shared TC page
and native Fractal on clean runtime source
`5dcfb5598284872c63aedfc9f95a268a8b0729d9`. No responses were mocked and no
provider/account calls were made. Blank input produced no preparation POST or
zero request. Three full workflows set 480 ms, 18% Feedback and 22% Mix;
three further workflows explicitly restored 320 ms, 0% and 15%. Every workflow
used REVIEW, target/mute confirmations, arming and the SEND button. The
Feedback-zero restoration was a real verified normalized-0.5 SET. No script
error or Store control appeared.

Each SET passed independent display and whole observed-state preservation.
A separate fresh full GET changed only Delay A words 2/4/17, then matched
the entire original saved329 observation exactly after restoration:
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
Ordinary Axe-Edit III 1.15.04 semantic UIA independently matched changed and
restored Time/Feedback/Mix, retained model, bypass, Tempo, Level and Balance.
No physical desktop screenshot is claimed. Servers and editors closed
normally between exclusive MIDI handoffs; no Store or memory/global write.
Presets 326/328 were not used.

The local full suite passed 5,177 tests, with 18 skipped and the inherited
Windows symlink-privilege fixture explicitly excluded. One USB-discovery
warning remains. The mandatory/affected/language/scalar pre-runtime suite
passed 562 tests. CI is unchanged; remote exact-head results are separate.
