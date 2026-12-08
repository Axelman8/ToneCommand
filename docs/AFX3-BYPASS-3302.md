# Axe-Fx III 33.02: explicit current-scene effect bypass

This separate acceptance component depends on the independently qualified
[original-scene survey](AFX3-SCENE-SURVEY-3302.md). It is not registered with
the ordinary adapter, AI planner or GUI. A readable block is not automatically
an editable block. NAM remains outside this increment.

## Explicit scope

Exact measured MK2 identity, firmware `33.02.20261113`. Existing effect 1,
selected channel A, four complete channels, and these measured fixtures only:

| Target | Effect ID | Whole-block words | Measured model constraint |
| --- | ---: | ---: | --- |
| Compressor 1 | 46 | 148 | No model field inferred |
| Reverb 1 | 66 | 284 | Model 0 |
| Delay 1 | 70 | 356 | Model 0 |
| Chorus 1 | 78 | 128 | Model 3 |
| Drive 1 | 118 | 176 | Model 8, T808 Mod |

Only the selected scene's bypass assignment is changed. No scalar, level,
model, channel assignment, modifier, route, preset name, Store, global, IR or
NAM memory write is available. Wah, Volume/Pan and Pitch are excluded because
their modifier and auto-engage behavior require separate qualification.
Another firmware identity, instance, model or physical MK1 is not qualified.

## Review and execution

```python
edit = BypassEdit(preset=329, scene=1, effect_id=118, bypassed=False)
review = writer.review_bypass(edit, external_audio_muted=True,
                             target_confirmed=True)
preview = review.preview()  # Inspect before explicitly applying.
result = writer.apply_bypass(review, external_audio_muted=True)
```

This example is not permission to open MIDI or run a test on an arbitrary rig.
The caller supplies the existing explicit connection. External mute and target
consent are required before preparation, not only before SEND, because the
verification recalls all eight scenes. It returns to the original scene.

The connection pins the full identity and current preset/scene. It requires a
strict, correlated official function 0x0A bypass GET to agree with independent
status and stable complete observations. Any modifier targeting the effect,
including an inactive or source-NONE record, refuses the edit. Unknown bypass
ownership is not assumed safe.

Preparation records every original scene map and all observed opaque state.
SEND consumes a connection-owned unexpired review and obtains a fresh complete
survey before its single SET. Matching bypass state sends no SET. A final
thread-bound exact-frame permit is consumed before transport. Other frames,
threads and overlapping scene/scalar permits cannot borrow it.

After the SET, independent GET, repeated complete observations and a second
eight-scene survey must prove that only the requested current-scene bypass
changed. All seven other scene maps, all block words including unknown/system
blocks, all 32 modifier records, names and grid/cables remain exact. This
detects scene-ignore or other unexpected cross-scene behavior instead of
silently accepting an effect that changes everywhere.

An ambiguous transmission or failed post-write verification latches the
connection. There is no SET retry, automatic rollback, preset reload or Undo.
Keep monitoring muted and inspect before reconnecting. This is edit-buffer
work only, not a physical limiter or a permanent save.

## Acceptance evidence, 8 December 2026

Muted test329, original fourteen-block/thirteen-cable serial chain retained;
reference presets326/328 unchanged. Initial strict bypass queries for all five
effects agreed with status and left the complete original observation intact.
A matching Drive request was verified as a no-op. Five independent reviewed
native SETs then activated these effects in scene1. Each SET preserved all
other scene maps and every unrequested observed word.

Ordinary Axe-Edit III1.15.04, with exclusive MIDI ownership, independently
matched all fourteen current-grid channel/bypass labels with the five effects
active. Its read-only comparison initially stopped at a hard-coded scene-name
spelling in the private harness. That harness now takes the exact name from
the independently captured baseline; the full comparison then passed. No
editor parameter change or desktop screenshot is claimed. Scene Mgr's stale
bypass-button labels are not used as evidence.

Five further explicit reviewed SETs restored the original bypass states in
reverse order. Every restoration again preserved all other scene maps and
unrequested observed words. Axe-Edit independently matched all fourteen
restored current-grid labels and closed normally. The complete original329
observation returned exactly:
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
Ten native bypass SETs and one matching-state no-op were verified in total.
Nothing is stored; no audible-tone, physical-loudness or pedalboard-display
claim is made.

## Software tests

Independent injected traffic covers literal frames, no-op, reviewed apply and
explicit restore, preservation of seven other scenes and opaque words,
modifier/identity/model/channel refusal, malformed GETs, stale/foreign/replayed
reviews, cross-thread permits and uncertain outcomes without retransmission.
The initial other-scene fault fixture assigned an already-matching value and
therefore did not exercise a real mutation; the failure was retained and the
fixture corrected to invert that other scene's state. Simulator results never
qualify extra hardware behavior.
