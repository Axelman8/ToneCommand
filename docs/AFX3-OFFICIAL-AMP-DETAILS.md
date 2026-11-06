# Optional Amp details in new official builds

This increment exposes the twenty-eight measured existing-preset Amp controls
for the official new-build grammar. It does not expand the basic72-control
profile, the amplifier catalog, effect families, routing or controller rights.

The new-build path has native typed review/SEND and independent editor
acceptance on exact official33.01 MK2. Existing scalar editing is unchanged.

## Planning and review

Each channel voice can carry an optional `amp_details` list. Each entry has an
exact host-supplied parameter name and a finite numeric value. Duplicate names,
raw addresses, additional fields, unknown names and out-of-range values fail.
An omitted list keeps the previous compiled design and operation sequence.

The planning reference describes friendly labels, physical units, bounds,
musical purpose and explicit per-control model/channel pairs. This is not a
Cartesian product: a control measured on model0/A and14/B is not approved on
model14/A. MK1 is not promoted by the software selector. The current detail
scope is exact official33.01 MK2 only; ordinary builds retain their old scope.

The optional controls cover input/master trim, high treble, gain/brightness,
preamp response and power-amp response. They reuse the existing scalar codecs,
including pF, Hz, ms, percentages, dimensionless values and On/Off switches.
Presence Frequency is dimensionless, not a literal Hz value.

Review lists each requested detail in a collapsed Amp/channel widget in every
scene using that voice; opening it does not change the device. Contrast
checks compare only details explicitly supplied for all voices. Omitted model
defaults do not establish a tonal difference. Numeric differences are not proof
of a matching recording or sufficient audible scene contrast.

## Execution boundary

The host compiles a distinct typed `amp_detail` operation, not an arbitrary
parameter or raw MIDI action. Immediately before SET or skip, the observed
model/channel/chassis/firmware must still match the parameter-specific scope.
Any modifier ownership blocks the operation, even with Source1 NONE.

The Amp must be bypassed, with Amp Level and Output staged at-18dB. Detail
writes follow model and basic non-level controls but precede final Amp Level.
Requested details are not copied to unused channels, whose model/channel pair
may be unqualified. Existing construction, scene and final-6dB Output checks
remain in force. Expiry is rechecked before each operation and immediately
before output after preflights.

Each write must pass complete opaque-state preservation and the existing
independent device-display codec. An already matching value still requires
that display check. Failure stops without retrying a SET, automatically
reloading, rolling back or storing. External audio mute remains required;
staging is not a physical volume limiter.

## Evidence and remaining scope

Synthetic tests cover all28 codecs, bad values, duplicates, explicit qualified
pairs, modifier ownership, quiet staging, omitted defaults, unused-channel
isolation, review expiry, ambiguous output and registered HTTP confirmation.
The shipped browser is separately exercised with mocked APIs for per-scene
detail rendering and the existing controller/Store/SEND gates.

Two muted329 native builds completed356 and301 edit-buffer SETs. The second
used four scenes and model/channel pairs0/A,14/B,121/C and267/D, with28,17,15
and15 parameter-specific detail SETs respectively. All75 detail SETs passed
complete-state preservation and independent device display checks. A separate
ordinary Axe-Edit comparison confirmed all75 values and returned Amp1 to A.
The first single-scene build also received its own28-value editor comparison.
No parameter-specific qualification matrix was expanded.

Native/editor acceptance and source-matched final results are recorded in the
local evidence log. No synthetic planner or mocked API result is represented
as a real selected-provider hardware build. The selected planner's separate
availability issue and physical MK1 verification remain open.
