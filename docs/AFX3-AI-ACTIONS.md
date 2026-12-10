# AI current-sound actions

This caller follows the scalar pilot and the preserving transition component.
It uses the same normal Request, Review, Confirm and SEND stages; there is no
per-family manual screen. Only one action per proposal, not a full rig build.

The new explicit process flag is
TONECOMMAND_AXEFX3_AI_TRANSITIONS_3302=1. It selects CurrentSoundWriter and must
not overlap TONECOMMAND_AXEFX3_AI_3302 or any older writer flag. Conflicts are
refused before opening MIDI. Without either AI opt-in, normal read-only behavior
is retained. Physical MK1 and other exact firmware identities remain unqualified.

The planner note, reply schema and strict raw pre-Review validation agree on
the available measured setting rows, existing qualified instance1 bypass
fixtures and existing scenes1 through8. Unknown operations, model/cab choice,
channel assignment, controller binding, topology, renames, Store and multi-action
plans are refused in words. A clarifying question authorizes zero changes.

Examples within qualified current-sound context:

- Give the current amp a little more bite without changing its level.
- Switch on the existing Chorus1 in this scene, leaving the other scenes alone.
- Select existing scene2; do not rebuild or rename it.

An effect with modifier ownership or unqualified layout/dependencies is not
offered for bypass. Enabling also checks existing mapped scalar ranges, so
an excessive existing delay feedback value is not enabled just because its
bypass command is measured. The scalar table retains its separate bypass
conditions: enabling an effect does not qualify every active-effect knob write.

Planning and Review only read. They do not run scene surveys, stage levels,
load models or silently change the live sound. After explicit target and
external-mute confirmation, SEND alone may perform verification recalls and
the requested change. Complete current state and every other scene map must
be preserved; the connection latches after uncertainty without retry or
automatic restoration. Scene/bypass impact is not mislabeled as a shared
Amp-channel edit in Review/Confirm/the completed outcome.

This is not a physical limiter or unmuted-audition policy. Software, native
boundary, real-provider browser and audible acceptance must each be recorded
against their actual sources before deployment. No normal installation or
provider/account/model configuration is changed by publishing a draft.
