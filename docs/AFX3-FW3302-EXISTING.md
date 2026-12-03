# Existing preset refinement on exact FW33.02

This continues the existing scalar-edit workflow without rebuilding the
preset. It separates existing-edit eligibility from controller-binding
eligibility: support for one does not prove or enable the other.

The original exact33.01 path is retained. The new path requires the exact
full33.02.20261113 identity, a declared MK2, the normal supported runtime,
and explicit compatibility confirmation bound to this live connection.
A generic33.02 string, another build, new connection or chassis selection
does not inherit this approval. Physical MK1 remains a separate test scope.

## Retained workflow

1. Select the existing-preset adjustment mode and intended scenes.
2. Confirm the target and external audio mute, then read all eight maps.
3. Give text feedback describing the desired adjustment.
4. Review the actual bounded scalar changes and their shared-channel impact.
5. Confirm the target/mute and deliberately SEND the reviewed delta.

The original models, grid, cables, names, bypass/channel assignments,
controllers and unrequested parameter words remain unchanged. Input, Output
and Amp Level remain protected. A bypassed unselected scene still owns its
channel settings; shared parameters are excluded rather than silently
changing that scene. Unknown blocks stay readable but opaque and unwritable.

The AI receives only the current measured editable controls. This does not
enable the28 old-build extended Amp controls on a new firmware, replace a
missing Chorus, reset a model, reconfigure modifiers, write NAM, Store or
automatically Undo. Independent readback is not proof of audible matching.

Software and current-head native/editor/normal GUI acceptance are recorded
separately. Do not treat compatibility consent alone as complete Fractal
function support. The support-inventory command now reports the conditional
33.02 builder separately from the independently qualified baseline, instead
of implying that its zero baseline count means no compatibility route exists.

## Current hardware evidence, 3 December 2026

Sourcef007c7e, exact33.02.20261113 on the owner's MK2, testpreset329.
The original eight-scene preset was not rebuilt or stored. A native fresh
survey and review changed Gain and Mid on all four existing Amp channels:

| Channel | Preserved model | Gain | Mid |
|---|---|---|---|
| A | Double Verb Vibrato | 1.8 to2.1 | 5.5 to5.7 |
| B | Plexi 50W Jumped | 3.4 to3.7 | 6.0 to6.2 |
| C | Friedman BE V2 | 5.2 to5.5 | 6.2 to6.4 |
| D | PVH 6160 Block Lead | 7.0 to7.3 | 6.0 to6.2 |

All eight scalar SETs passed independent display and full-state checks.
A separate GET-only observer allowed differences at exactly those eight
words. Ordinary Axe-Edit then checked the models, values and all fourteen
blocks' channel/bypass assignments in each of the eight scenes.

A new, separately reviewed eight-SET operation restored the original values.
A second independent editor pass checked all eight restored maps and values,
returned to scene1 and closed normally. Final separate GET-only comparison
matched the complete original preset exactly, including all opaque blocks,
models, controllers, cables, names and unrequested words:
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
No uncertain write, Store, reload, NAM/IR/global change or reference326/328
write occurred. This component test does not substitute for the installed
normal GUI, selected-AI and registered SEND acceptance, which remains separate.
