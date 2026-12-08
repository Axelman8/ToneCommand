# Axe-Fx III 33.02: original scene survey

This separate acceptance component is not an application capability upgrade.
It reuses the established scene-recall settling and complete-observation
comparison, while qualifying the actual current identity independently.
Changing scene is a mutation, not a passive read. The caller must confirm the
current target and external audio mute. No automatic restore follows a failed
or ambiguous recall. Close and inspect before reconnecting.

## Scope

- `Release3302SceneSurvey`, exact identity digest
  `7f6b964ac95cdab2512926d6f735a32328e133d76475b1aea7e443cd637ee0e5`.
- Owner-declared and editor-confirmed MK2, firmware `33.02.20261113`.
- Read the actual eight scene maps, not guessed copies of the current scene.
- Recall only through the inherited typed, one-use exact scene frame permit.
- Preserve every observed opaque parameter, model, route, modifier and name.
- Return to the original scene and compare the entire original observation.
- Refuse inherited Amp scalar review, apply and low-level scalar permits.
- No parameter, channel assignment, bypass assignment, preset Store, global,
  IR or NAM memory write. No automatic firmware alias or physical MK1 claim.

## Native acceptance, 8 December 2026

Preset 329, `AI-Eight Scene Lab`, scene 1 `CleanDry`, fourteen existing blocks
on one serial row. Presets 326 and 328 remained untouched. External audio was
muted throughout. The survey recalled scenes 2 through 8 and back to 1 with
zero parameter writes. All eight maps settled, and the complete original
observation returned unchanged. A second sequence selected each original scene
for a separate editor comparison, then explicitly returned to scene 1 again.

| Scene | Name | Drive | Chorus | Delay | Reverb |
| --- | --- | --- | --- | --- | --- |
| 1 | CleanDry | A off | A off | A off | A off |
| 2 | CleanSpace | A off | A on | A off | A on |
| 3 | EdgeCrunch | B on | B off | B off | B off |
| 4 | CrunchWide | B off | B on | B off | B on |
| 5 | RockRiff | C on | C off | C off | C off |
| 6 | RockLead | C off | C off | C on | C on |
| 7 | HeavyRiff | D on | D off | D off | D off |
| 8 | HeavySolo | D on | D off | D on | D on |

## Independent editor comparison

Axe-Edit III 1.15.04 was the sole MIDI owner during each independent read.
Its actual current-grid semantic accessibility labels matched all fourteen
block channels and active/bypassed states in each of eight scenes: 112 cells.
The exact current preset, scene number and scene name were checked as well.
No editor parameter or scene input was used in this comparison. The editor
was closed normally before each native recall. Scene Mgr separately matched
all eight names and 32 displayed Amp/Cab/Drive/Delay channel assignments.

Important negative finding: Scene Mgr's bypass-button accessibility labels
and toggle states were stale and did not reflect the individual scenes.
They were rejected as evidence. Actual current-grid labels were used instead.
The initial local comparison helper also stopped at a missing tool import,
before the first comparison or further recall. The import was corrected;
scene 1 was independently checked and the remaining sequence completed.
Failure records were retained. No screenshot or audible-tone claim is made.

## Verification and remaining work

Injected-port tests cover preservation, exact identity refusal, uncertain
recall latching, no write retry, no automatic restore and the absent scalar
surface. Simulator success is not hardware evidence. The native and editor
results above are separate evidence on one MK2 and one exact identity.

This prepares independently observable per-scene editing. It does not yet
implement effect bypass assignment, controller binding or an eight-scene AI
builder. Those require separate reviewed operations and native evidence.
