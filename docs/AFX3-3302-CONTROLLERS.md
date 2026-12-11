# MK2 FW33.02 controller qualification

This is the bounded controller follow-up to the 11 December weekend baseline.
It is not all modifier targets, external sources, custom curves or firmware.
The normal application acceptance and final integration checks are recorded
separately below; a literal primitive observation is not an application test.

## Scope

- Exact MK2 identity `33.02.20261113`, Windows x64/Python3.12/mido.
- First Wah Control, Volume/Pan Volume and Advanced Whammy Control targets.
- User-selected External 1 or External 2, not global CC mapping.
- Wah Auto Engage Off/Fast Pos and the existing All/channel-A scope grammar.
  Volume and Pitch remain Auto Engage Off.
- New native allocations must match all 25 independently observed parent
  defaults. Existing custom curves, unknown owners or occupied slots refuse.
- Full state and independent formatted Source/Auto/Scope displays are checked.
  Fresh review, external mute, exact target, single-use token and sticky
  uncertainty remain. No automatic retry, Undo, Store or global settings.
- Existing FW33.01 execution is retained without imposing this new display
  dependency on its accepted path. MK1 does not inherit the MK2 qualification.

## Native primitive observations

Muted owner-authorized preset329/S1, reference326/328 never selected. Three
device-native allocations, six source changes, two Wah mode changes and two
Wah scope changes: 13 SETs, each followed by fresh complete opaque/bulk/grid/
modifier/name observations and settlement checks. All unrelated state remained.
Passive formatted replies independently reported NONE, External1/2, OFF,
FAST POS, ALL and CHAN A; no active zero SET was used as a getter.

The initially unassigned slot contained stale curve/mode fields. Native
allocation reset them to the complete measured parent default; the caller did
not invent or overwrite curve fields. The new zero-pid display exception is
restricted to virtual modifier objects3-34. Actual effect model selectors
remain bulk-only and no SET permit is created by a display read.

One preflight stopped before any output because the two independent readers
represent firmware labels/broadcast accounting differently. A read-only dual
comparison proved the entire original was unchanged and isolated those two
representation differences. No connected firmware was relabeled or aliased.
One scope step stopped after a delivered SET because the expected caption was
`A`, while the unit reports `CHAN A`. The failed record is retained. A fresh
read-only complete-state/display diagnosis confirmed the exact expected state;
the SET was not resent before the remaining named steps continued.

Official Axe-Edit1.15.04 independently confirmed three Modifier Enabled
indicators, the 14-block/13-cable route and unchanged original amplifier values.
This was ordinary semantic UIA only, not a source-popup, foreground, screenshot
or physical-pedal comparison. Source/mode/scope labels were independently read
from the unit's passive formatted-display path. The editor closed normally.
An explicit known-state reload then returned the complete saved original329
to digest `ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
No preset was stored. NAM, IR, global, firmware and allowlists were untouched.

## Application acceptance

The separate integration candidate passed actual Chrome controller-screen
Review/SEND for three new allocations: Wah/External1/Fast Pos,
Volume/External2/Off and Pitch/External2/Off. A fresh independent reader
verified complete preservation and formatted Source/Auto/Scope labels; the
official editor confirmed the three enabled indicators and original tone.
An explicit saved reload restored the complete original329 again.

A real typed two-scene Build through the configured Codex backend then passed
the normal request, Review, Confirm and SEND flow. The first, earlier proposal
had stopped before SEND because its intent contract incorrectly required active
Wah in the explicitly bypassed scene. That failure is retained, not counted as
a successful write. The scene-intent fix rejects such contradictions before
design and lets the existing clarification/correction flow handle them.

In the successful trial, the user changed Wah from External2 to External1 in
Review. Confirm was unavailable until that choice was applied. A new review
token was issued without re-running AI or changing the voices/scenes. Planning
took39.024s; SEND took448.627s and reported254 edit-buffer writes, no Store.
The final choices were Wah/External1/Fast Pos/channel A and
Volume/External2/Off/All; no Pitch controller was requested in this build.

Independent reads checked276 numeric words, all four configured channels,
models, Cab mixer, Tempo NONE, compressor auto modes, all32 modifier records,
unchanged Input/opaque state, original graph and unselected scene names.
A separate scene-only owner observed all eight maps and checked the two
planned maps: Wah A with auto-engage in scene1, Wah B bypassed in scene2.
The volume binding remained active in both. The other six scenes were not
redesigned; shared-channel voicing can affect their sound.

With an accessible desktop, Axe-Edit1.15.04 independently checked both scene
maps and the actual modifier popups. Screenshots and semantic labels confirm
Source1 External1, Fast Pos, Chan A for Wah and External2, Off, All for Volume,
including the unchanged default mapping curve. Only navigation and popup
closure were performed, not parameter or Save inputs. The editor closed
normally. Explicit known-state reload restored the original AB0 digest above;
all eight original maps and the three Disabled modifier indicators were then
independently checked. Reference326/328 were not selected.

Private receipts: `controller3302-build-browser-v2-20261211.json`,
`controller3302-build-independent-20261211.json`,
`controller3302-build-maps-built-20261211.json`,
`controller3302-build-editor-20261211.json`,
`controller3302-build-restored-20261211.json`,
`controller3302-build-maps-restored-20261211.json` and
`controller3302-editor-restored-20261211.json`. No account, preset or raw
capture file is published. Frozen-source final regression and installation
are checked separately. No listening or physical-pedal result follows from
these functional observations. CurrentSound still does not admit new bindings.
