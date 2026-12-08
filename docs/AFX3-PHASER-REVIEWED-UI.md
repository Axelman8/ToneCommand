# Reviewed Phaser editing in the shared interface

This separate caller increment depends on the measured component described in
[Phaser controls](AFX3-PHASER-CONTROLS.md). It does not enable full rig planning.

## Explicit experimental selection

From a source checkout, set only this reviewed-writer flag before starting TC:

```powershell
$env:TONECOMMAND_AXEFX3_REVIEWED_PHASER_3302='1'
tonecommand
```

Select Axe-Fx III and declare MK2. The connected unit must match the measured
33.02 identity, and an existing Digital Mono Phaser 1 must be on channel A.
No flag installs a block or changes a model. Conflicting reviewed-writer flags,
simulator-mode physical connection and other chassis are refused before opening
MIDI. Leave other TC and Axe-Edit MIDI connections closed.

The Devices drawer shows Depth and Mix with their own ranges rather than Amp
Gain/Mid. Select a control, enter a value and prepare a proposal. Nothing is
sent while preparing or reviewing. Continue through REVIEW and CONFIRM; confirm
the target and externally muted monitoring, arm SEND and click SEND explicitly.
The writer then rereads the complete baseline and independently verifies its
single scalar write. No permanent save or automatic Undo is offered.

This is manual existing-block editing, not AI interpretation of a guitar-tone
request. The general planner and other III controls stay read-only in this
review slice. The shared UI is reused, not replaced by a standalone application.
Remove the process opt-in for the normal read-only III connection.

## Preserved boundaries

- One existing selected connection; never open a second MIDI owner.
- One typed action and one exact native writer, no cross-writer fallback.
- Shared host lock, Gig Lock, selected device, target, scene and review lifetime
  checked at every stage. Editing or late context changes invalidate consent.
- Preparation cannot displace an unrelated pending normal plan.
- Authentication and same-origin checks remain active.
- Unknown post-write results stop and latch; no retransmission or rollback.
- No changes to scene maps, models, level, controllers, routing or flash.

Other scenes sharing Phaser A hear the same Depth/Mix setting. That is shown
on review and confirmation; this is not isolated per-scene voicing.

## Evidence and exclusions

The component's ten native scalar writes and independent ordinary Axe-Edit
comparisons are not replaced by UI tests. This caller additionally has
independent injected registered-route tests and a shipped-JavaScript DOM/HTTP
scenario, including real Phaser parameter names and ranges. Existing Amp/name
workflow and UI scenarios remain regression-tested.

The development acceptance log separately records a real-browser preview with
actual backend GET/prepare/review/discard calls, no mock HTTP, no SET and no
browser-script errors. Native click-SEND acceptance is a separate checkpoint;
do not infer it from that read-only preview or simulator tests.

This change leaves server.py unchanged at 9,404 source lines. It modifies the
already registered shared bridge; no new server endpoint or capability bypass
is introduced. It is not a production-release or physical MK1 qualification.
