# Axe-Fx III Dyna-Cab foundation

Status: offline metadata/intent contract only. Not a released cabinet writer,
catalog discovery tool, GUI choice or hardware qualification.

## Why a separate source

Factory IR, User IR and native Dyna-Cab are distinct choices. An IR with a
similar cabinet name does not implement Dyna-Cab microphone selection or
placement. Existing guide-sidecar references and `resolve_dynacab()` describe
Factory IR pairings; those existing paths are unchanged by this increment.

`devices/axefx3/dynacab_intent.py` provides:

- Explicit `factory_ir`, `user_ir` and `dynacab` source kinds. A legacy IR
  boundary refuses `dynacab` rather than guessing a bank or slot.
- Immutable cabinet/microphone intent with descriptive position and distance
  goals. There are no assumed native units, ranges, selectors or tonal promises.
- Immutable, caller-supplied inventory metadata tied to a declared exact device,
  chassis and firmware, with a provenance record. No actual catalog is bundled
  or claimed measured. Labels remain untrusted metadata, not instructions.
- Missing/mismatched catalog, cabinet and microphone reports. Even a matching
  catalog has `can_execute=False` and retains every pending native check.

No caller is wired to this module yet. It creates no actions, reads no device,
opens no MIDI/network/file connection and registers no endpoint or feature
flag. It does not activate a Dyna-Cab mode or change existing permissions.
An imported inventory or declared chassis cannot authorize a hardware write.
The normal running application and its saved configuration are left unchanged.

## Next acceptance slices

1. Observe the installed FX3 Dyna-Cab catalog independently. Measure native
   mode, cabinet/microphone selectors, position/distance units, scales and
   ranges on exact firmware. Record what happens to other Cab-channel data
   during a mode change; do not assume Legacy data survives or matches FM9.
2. Implement qualified native writes with fresh context, independent readback,
   unrelated-state preservation, explicit restoration and Axe-Edit checks.
   Use the approved test target, no automatic Store, IR or NAM installation.
   Unknown writes stop; there is no blind retry or rollback.
3. Use the existing shared Request/Review/Confirm/SEND and cabinet picker.
   Show Factory IR/User IR/Dyna-Cab separately, disclose shared channels, ask
   about ambiguous/unsupported requirements and never silently convert modes.
   Prove an actual AI/browser/native case separately from synthetic tests.
4. Reuse upstream Epic G (#99, children #100 through #105), in particular
   `fm9/measure.py` and its acquisition/evidence/policy contracts, rather than
   build a second FFT or sound-check engine. FX3 capture/routing and writes
   need their own qualification; FM9 `OUTPUT_SCENE` words are not FX3 authority.

Source-guided planning and reference/output comparison can proceed alongside
native mapping. Use user-provided or authorized library audio, not downloads
of protected recordings. Compare level-independent spectral regions with
acquisition/repeatability limits and keep changes reviewable. Same-DI device
trials are more comparable than different performances. A full mix cannot
establish an isolated guitar spectrum or the original equipment.

Refinement uses ordinary qualified Amp/Drive/EQ/Cab and Dyna microphone
controls, never a Tone Match block, generated matching IR or hidden convolution
correction. Each new proposed adjustment returns to review/confirmation.
No automatic loudness boost, authenticity score, unbounded loop or Store.

## Evidence boundary

Tests use explicitly synthetic cabinet/microphone names and firmware labels.
They prove source separation, strict immutable input, context checks, explicit
missing facts and absence of native authority. They do not prove a real
catalog, Dyna-Cab unit operation, MK1 compatibility, audible matching or safe
physical volume. Hardware and GUI acceptance remain pending.

The collaboration proposal is published for discussion, not approved design:
https://github.com/monzta1/ToneCommand/issues/99#issuecomment-8283334271
