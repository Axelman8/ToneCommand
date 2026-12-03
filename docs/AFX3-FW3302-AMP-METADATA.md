# Current amplifier library and refresh

The exact33.02.20261113 profile now shows all336 known amplifier names and
ordinals. Refresh chooses only `effectDefinitions_10_33p2.cache` for this
build. A numerically higher historical97p0 beta cache cannot override it;
an absent or invalid33p2 cache cannot silently fall back to another release.

The complete installed33p2 metadata was parsed to EOF and all336 names and
ordinals compared with the bundled strict catalog, with no added, renamed
or removed model. The observed complete cache SHA256 is
`2484edb4f6d90643e06aaa69e276e9edf9f98ae7b2520b3f63b0914616d91971`.
Only public Amp names and ordinals are reported; private IR/NAM names and
the raw editor resource are not included.

MK1 and MK2 may inspect these metadata facts. This does not claim independent
physical MK1 verification. Refresh does not write MIDI, grant compatibility
consent, broaden model selection, mutate a pending review or replace the AI's
compiled choices. The separately reviewed current-build route still decides
which model operation is permitted. New or changed cache names are reported,
not silently installed or promoted to writable selectors.

This fixes a stale library/refresh eligibility check, not all-model hardware
qualification or the remaining advanced Amp, controller, free-grid, cabinet,
NAM and persistent-storage workstreams.
