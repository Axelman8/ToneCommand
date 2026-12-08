# Reviewed Drive editing in the shared interface

This separate caller depends on the [measured 33.02 Drive component](AFX3-DRIVE-CONTROLS-3302.md).
It reuses the Devices drawer and existing proposal/review/confirm/send stages.
This is not general AI rig planning or a second application.

## Explicit experimental selection

From a source checkout, set only this reviewed-writer flag before starting TC:

```powershell
$env:TONECOMMAND_AXEFX3_REVIEWED_DRIVE_3302='1'
tonecommand
```

Select Axe-Fx III and declare MK2. The unit must match the measured 33.02
identity. Existing Drive 1 must already be T808 Mod, channel A and bypassed.
This process option never inserts a block or changes a model/bypass state.
Conflicting writer flags, physical connection in simulator mode and other
chassis are refused before MIDI is opened. Do not leave Axe-Edit connected.

The drawer offers Drive, Tone and Mix with their own ranges, including zero.
An empty field is not converted into a zero request. Choose a control, enter a
value and prepare a proposal. Nothing is sent at preparation or review. Continue
through REVIEW and CONFIRM; confirm the target and external audio mute, arm
SEND, then click SEND. The exact native writer rereads the complete baseline and
verifies its one scalar. Matching values send no SET.

The effect stays bypassed. Engagement and listening at low physical volume are
separate steps, not implicit side effects of adjusting a gain control. Other
scenes sharing Drive A share the changed scalar; this is shown in preview.
No permanent save, automatic Undo or global/controller change is offered.

## Preserved boundaries

- One existing selected connection, shared host lock and Gig Lock.
- Static typed edit-to-writer dispatch; no client-supplied method names or
  fallback between Name, Amp, Phaser and Drive writers.
- Target, scene, native baseline, lifetime and matching writer rechecked at
  every stage; consent is not carried across edited/expired proposals.
- Existing authenticated same-origin routes only, no new server endpoint.
- Complete unrequested observed state and all modifier records preserved.
- Unknown post-write results stop and latch; no retransmission or rollback.
- Default III connections and general AI capabilities remain unchanged.

Software tests include the registered production routes with independent fake
traffic, explicit zero handling, unavailable/active-block refusal, cross-writer
requests and the shipped JavaScript dropdown/range/blank-input lifecycle.
Existing Amp/name/Phaser stages remain regression-tested.

Native component qualification does not itself prove this UI caller. A separate
actual-browser/native SEND checkpoint records the caller's exact source,
consent/button sequence, independent editor comparisons and original-state
restoration. Do not infer it from mocks or the component alone.

## Independent native UI acceptance

8 December: actual Chrome, authenticated local HTTP, shared TC page and native
Fractal on clean runtime source `94e1eaf75ab3b49aa721427bac9b4517aab4dad4`.
No HTTP mocks or provider calls were used. A deliberately empty numeric field
produced no preparation POST and no zero request. Three full UI workflows set
Drive 3.3, Tone 6.3 and Mix 75%; three further full workflows explicitly restored
0/5/100%. Every workflow required REVIEW, target/mute confirmations, arming and
the SEND button. No Store option or browser-script error appeared.

All six SETs passed native independent display and whole observed-state checks.
A separate complete GET comparison changed only Drive A words 1/2/4, then
matched the entire original saved329 observation exactly after restoration:
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
Ordinary Axe-Edit 1.15.04 semantic UIA independently matched changed/restored
Drive/Tone/Mix, retained model, bypass, Level and Balance. No foreground desktop
screenshot is claimed. Editors and test servers closed normally between MIDI
ownership transfers. Nothing was stored and 326/328 were not used.

Server.py remains unchanged at 9,404 source lines. No model selection, Level,
scene/channel/bypass map, routing, NAM/IR memory, global setting or Store operation
is enabled. Physical MK1 and other identities/models/instances/channels remain
separate qualification work.
