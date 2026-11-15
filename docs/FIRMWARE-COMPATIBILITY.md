# Firmware differences without blanket lockout

TC separates firmware recognition, metadata changes, compatibility consent and
actual write qualification. They are not synonyms.

The shared GET `/api/firmware/comparison` reads available local editor metadata.
The same normalized diff supports FM3, FM9 and Axe-Fx III. A known baseline and
both matching files are needed. Missing files or an unknown baseline are shown
as unknown, not as absence of features. Private IR/NAM labels are discarded.
Firmware downloads are never installed or treated as executable definitions.

On the exact recognized III33.02 build, the Request screen offers explicit
compatibility consent against33.01. Confirming reads the actual full firmware
identity, then stores consent only for that connection, firmware and declared
chassis. It writes nothing to the Fractal. Reconnecting requires fresh consent.
MK1 can opt in to the same bounded DSP route, not MK2 memory behavior; this is
not a claim of a physical MK1 qualification run.

The existing typed AMP/CAB/effect route supports up to eight scenes and four
channel voices. Every write still needs independent display/full-state checks,
normal review, target confirmation and external audio mute. Failure stops with
no write retry, rollback or Store. Output staging remains-18dB and final-6dB;
delay feedback is bounded. These are not a physical audio limiter.

The short read-only numeric parameter-zero query is recognized for Compressor,
GEQ and PEQ on this exact firmware. It is not a parameter SET or a model change.
An interrupted build must not replay its consumed ticket. After disconnect,
fresh independent inspection and a new review, TC can rebuild its exact
fourteen-block layout with all cables absent. Arbitrary or partially connected
layouts are still rejected; blocks are not automatically deleted. Connections
are added only after quiet staging and full voicing, with Input connected last.

This consent does not enable new NAM/Phaser controls, new controller bindings,
advanced amplifier extensions, extra Drive models, Dyna-Cabs, arbitrary graph
layout, global CC changes or Store. Existing memory/chassis filters remain.
Unrecognized firmware identities are not aliased to a measured build.

The AI receives the factual comparison and the host's available controls. It
may build with the unchanged supported surface. If a requested new option is
not available, it explains that limitation and asks about a supported alternative
instead of inventing parameter writes or refusing an unrelated whole preset.
