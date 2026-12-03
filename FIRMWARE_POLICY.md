# Firmware updates: inherit approved behavior, test the delta

This is the application's central firmware-maintenance rule. It is not a
firmware updater and never installs firmware or writes a preset automatically.

1. Retain the approved parent implementation, evidence and exact supported
   device, chassis, instances, model/channel pairs, codecs and parameter ranges.
2. Compare the new firmware's matching editor definitions with that parent.
3. Reuse approval for unchanged dependencies. Do not repeat their hardware
   qualification simply because the version string changed.
4. Develop and test added/changed behavior and the functions depending on it.
   A new model appended to a catalog does not invalidate unchanged old models.
5. Report missing information separately. Unknown is neither changed nor
   demonstrated unchanged. Review protocol, layout and memory boundaries once
   per transition, not once for every unaffected knob.
6. Preserve normal target/mute/review/SEND consent, settled independent readback
   and unrequested-state checks. These are execution checks, not a repeat of
   the full hardware qualification suite. Never retry an uncertain write.

The next update starts from the last approved child, not an outdated initial
version. The core's `carry_forward` retains unchanged approvals and adds only
the delta qualifications recorded by the adapter. An untested changed function
does not become approved merely because the following release leaves it alone.

## Implementation

The product-neutral engine is `fm9/firmware_policy.py`; the package name is
historical, and the engine explicitly supports FX3, FM9 and FM3 dependency
plans. Adapters bind it to their own exact identities and boundaries. It does
not replace raw-write guards or identify another chassis by its version.

The FX3 binding is `devices/axefx3/firmware_policy.py`. The first recorded
transition is exact33.01.20261031 to33.02.20261113 on MK2. It retains72 existing
numeric control scopes and28 advanced Amp scopes. The Amp model/channel pairs,
modifier exclusions, units, bounds and quiet new-build staging are unchanged.
The AI and existing-preset/new-build compilers use those inherited scopes.
They are labelled inherited, not independently re-tested on the new firmware.

A compact bundled approved snapshot stores100 technical record signatures,
not an editor cache or private slot names. Removing the old editor cache does
not erase the parent approval. With only this snapshot, differences outside
its approved scope remain unknown rather than being reported as new options.
Unrelated private slot-name changes never revoke unchanged control approvals.
The recorded current transition also retains its unchanged scope snapshot
when the current cache is absent. This is prior recorded evidence, not an
inference that an unknown firmware must be compatible. MK1 retains its72
declared parent scalar scopes, without borrowing MK2's28 Amp-detail scopes
or claiming a physical MK1 test. Its flash-memory boundaries remain separate.

## What remains separate

An unrecognized build still needs a read-only identity observation and an
adapter boundary receipt. A cache filename, release number, AI response or
checkbox alone cannot establish compatible SysEx or flash layout. This small
transition registration replaces repeating unaffected function tests; it does
not require every existing feature to be reimplemented.

Current controller, arbitrary-grid, NAM-installation and persistent-storage
contracts are not proven by Amp parameter metadata. They remain explicitly
listed as requiring information. Existing permitted capabilities remain as
they were; previously unsupported features are never promoted by inheritance.
MK1 User2/NAM memory and MK2 dedicated NAM/FullRes memory remain distinct.
Physical MK1 acceptance is not borrowed from MK2.

The current transition's complete local metadata comparison has12 changed
or added records outside the100 inherited control scopes. Those options are
separate development/test targets, not a reason to re-test all100 scopes.

## Inspect without hardware

```powershell
python -m tools.axefx3_firmware_update --firmware 33.02.20261113 --chassis mk2
```

The normal firmware panel and AI planning reference expose the same plan.
The shared core is tested with unchanged, changed, added, removed, dependent,
unknown and renamed-model scenarios. Software-policy tests do not claim new
hardware qualification; unchanged parent tests are reused by design.
