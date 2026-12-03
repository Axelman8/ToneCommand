# Axe-Fx III: an explicit Amp model-reset component

This focused follow-up adds a separately constructed component, not a new
normal app capability, AI action, settings flag, route or GUI. It depends only
on existing main's read-only observations, model catalog and exact 33.02
identity. It does not depend on the manual Gain/Mid UI draft.

## Deliberately small scope

- Axe-Fx III Mark II, exact firmware/build 33.02.20261113 identity only.
- Existing Amp 1, channel A, four complete 142-word channel records.
- Exact choices: `59 Bassguy Bright` (0) and `Brit 800 2204 High` (14).
  The historical 336-name catalog does not grant 336-model write authority.
- Amp must already be bypassed and at a verified -60 through -12 dB level.
  This component never writes bypass, level, scene, channel or grid staging.
- No modifier may target Amp 1, even an inactive or source-NONE assignment.
  Unrelated controllers must be read completely and retained exactly.
- Physical external mute and an explicit acknowledgement of the shared
  Amp A voicing reset are both required. This is not a physical limiter.

Loading another amp model can reset the whole channel's voicing. Unlike a
scalar edit, the review explicitly declares that reset. Other scenes sharing
Amp A inherit the new voicing; this component does not survey their bypass
or channel assignments and must not claim which individual scenes share A.
It leaves the amp bypassed for a later separately reviewed voicing step.
Selecting an already matching model sends nothing and preserves all voicing.

## Review and verification contract

```python
from devices.axefx3.amp_model_choice import AmpModelChoice, AmpModelWriter

# Developer example, not an unattended user workflow. Connect only after
# the previous app/editor releases MIDI, with a prepared muted test fixture.
dev = AmpModelWriter(chassis='mk2')
try:
    review = dev.review_model(AmpModelChoice(329, 'Brit 800 2204 High'))
    description = review.preview()  # Present this reset to the player.
    # Only after explicit target/reset and external-mute confirmation:
    result = dev.apply_model(review, external_audio_muted=True,
                             acknowledge_channel_reset=True)
finally:
    dev.close()
```

The connection owns one expiring review. A complete repeated observation and
independent numeric Level read must match before transmission. The final
output permits only that exact single-use frame on the owning thread, and
consumes it before transport. Direct unreviewed output still refuses.

After the one selector SET, readback settles/repeats. Only the addressed A
142-word reset region may differ, and even there Level and the stored bypass
word must survive exactly. Identity, preset, scene, all other Amp channels,
every other counted block including opaque system blocks 200/201, all 32
modifiers, complete grid/current status and all eight scene names must match.
The final model ordinal must be exact and Level must independently agree.

An unknown outcome consumes the review and latches the connection. There is
no write retry, automatic rollback, re-engage, Store, reload or GUI Undo. A
caller must not offer a fresh review on the same uncertain connection.

## Evidence and remaining work

The historical full fork already contains model choice, staging and broader
build support. Its results are provenance, not acceptance of this extraction.
Synthetic tests cover exact choices, zero ordinal, reset-region preservation,
custom modifiers, stale state/reviews, source and firmware refusal, one-shot
output and uncertain outcomes. Fresh native comparison of this exact source
and independent Axe-Edit checks are recorded separately before any claim of
hardware acceptance.

Physical MK1/Turbo, other models/amp instances/channels/firmware, complete
multi-scene surveys, scalar voicing, normal review/SEND UI wiring and AI model
choice remain separate increments. No audible match or safe physical level
is inferred from parameter readback. The normal III remains read-only.
