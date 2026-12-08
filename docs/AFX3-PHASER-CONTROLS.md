# Axe-Fx III Phaser scalar qualification

8 December 2026. A focused non-NAM follow-up to the shared observation foundation.
This component is not automatically registered in the production planner or GUI.

## Explicit scope

- Axe-Fx III, owner-declared MK2, exact observed 33.02.20261113 identity.
- Existing Phaser 1, channel A, Digital Mono model (ordinal 0).
- Four complete 36-word channels, 144 words total. Other channels are opaque.
- Depth: parameter 5, display 0.1-9.9 in tenths, SET float display / 10.
- Mix: parameter 11, display 1.0-99.0 percent in tenths, SET float display / 100.
- Current preset is pinned explicitly. No selection, construction or saving.

The shared FM9 names and frame vocabulary were candidates, not authority to
write. Editor changes and independent whole-block reads established both III
addresses and linear bulk law (display / scale times 65534). Zero setters,
Rate/tempo, feedback, models, level, controllers and other instances remain
outside this increment. MK1 behavior is not physically qualified by an MK2 run.

## Review and execution

`PhaserWriter.review_phaser(PhaserEdit(preset, control, value))` performs fresh
complete observations and an independent scalar-display GET. `apply_phaser`
requires that exact unexpired review and explicit external-audio muting.
Reviews are consumed before execution; matching values are read-only no-ops.

The final output boundary permits only literal measured GETs plus one exact,
thread-bound SET frame. Even direct `outp.send` cannot insert a block, change a
channel/model/bypass/level, send controller MIDI or Store. The normal adapter's
capabilities and read-only output remain unchanged.

All counted blocks, including unknown blocks and system 200/201, all 32 modifier
records, grid/cables, names, current scene/channel/bypass and unaddressed words
must survive exactly. Modifier-owned target parameters are refused even if the
stored source says NONE. Reads settle; writes are never retried. Any uncertain
write or failed post-write preservation check latches the connection. There is
no automatic restoration or success based on an unverified cached value.

The scalar belongs to a shared channel: every scene using Phaser A sees it.
This component does not rewrite scene bypass maps or claim isolated scene edits.

## Independent hardware evidence

Fixture: muted test preset 329, scene 1, Phaser 1/A placed alone at zero-based
row 5, column 0 with no cables. The original 14-block/13-cable chain stays intact.
Editor: ordinary Axe-Edit III 1.15.04; no injection or automated save.

| Stage | Depth | Mix | Independent result |
|---|---:|---:|---|
| Native editor initial fixture | 5.00 | 50.0% | Complete 144-word block read |
| Editor Depth change | 2.50 | 50.0% | Only word 5 changed, 32767 to 16384 |
| Editor Mix change | 2.50 | 35.0% | Only word 11 changed, 32767 to 22937 |
| Reviewed native writes | 6.00 | 45.0% | Display GET plus full-state preservation; independent editor confirmed both |
| Explicit reviewed restoration | 2.50 | 35.0% | Display GET and full-state preservation; independent editor confirmed both |
| Positive boundary probes | 0.10, 9.90 | 1.0%, 99.0% | Six further reviewed native writes including two explicit fixture restores |

The initial apply and restore stages each repeated a matching-value request
and sent no SET. All ten scalar SETs passed settled independent display and
full-state preservation; the boundary run ended at the exact original fixture.
No preset was stored, no NAM/IR/global memory was written and no audio was
measured. Native/GUI value verification does not prove tone quality or physical
volume. Fixture deletion and the complete original-state check are recorded
separately before the work session ends.

## Reproduce software tests without MIDI

```powershell
$env:TONECOMMAND_SIM='1'
python -m pytest tests/test_axefx3_phaser_writer.py tests/test_axefx3_live_observation.py -q
```

Tests inject independent replies and check encoding, preservation, units,
modifier ownership, stale/forged reviews, uncertainty and the final transport
boundary. Synthetic results are not physical firmware qualification.
