# Axe-Fx III versioned effect-name metadata

This follow-up builds on the read-only catalog in PR #345. The parent PR is
unchanged. It adds a second explicit metadata profile, not a model selector,
application integration, parameter registry or firmware write permission.

## Profiles

| Lookup key | Source | Drive | Compressor | Graphic EQ |
| --- | --- | --- | --- | --- |
| `33.00-beta.20261006` | Historical editor enumeration, preserved verbatim | 87 | 19 | 18 |
| `33.02` | Editor metadata read on 8 December 2026 | 87 | 19 | 18 |

Profile keys are metadata labels, not a physical firmware identification
mechanism. Unknown labels return no catalog. In particular, this does not add
FW34, MK1 hardware qualification or any automatic writer inheritance.

The 33.02 data came from a locally held Axe-Edit metadata cache with header
`[33, 2]`, fully validated before public enum names and ordinals were extracted.
It began as a cache read, not a live hardware model-list query. Afterwards,
Axe-Edit III 1.15.04 performed its normal Refresh After New Firmware action.
The resulting cache had SHA-256
`2ccdf391d52e628e60115a80a2baa1e49a470cb0de664cf1d2ae8b81ed042f6f`.
All three public enum maps were exactly equal to the initial extraction;
the bundled provenance continues to identify that initial source snapshot.
Private IR/NAM names, numeric parameter tables and the raw cache are excluded.

Provenance fingerprints:

- 33.02 source cache SHA-256:
  `2484edb4f6d90643e06aaa69e276e9edf9f98ae7b2520b3f63b0914616d91971`.
- Public family-data SHA-256, canonical sorted compact ASCII JSON:
  `1f058e2b16e01e6480c6dc3d3630e6675a28d0826f6d78a3e11b1dcfb0b4decb`.

The historical file and its fingerprints are unchanged. Each profile is
validated separately for provenance, exact families, complete ordinals and
semantic content. Substituting one profile's file for another is refused.

## Differences from the historical catalog

Only two Drive names differ; no model ordinal was added or removed:

| Ordinal | Historical label | 33.02 label |
| --- | --- | --- |
| 31 | Suhr Riot Ge (R) | Suhr Riot Ge (L) |
| 37 | Suhr Riot LED (L) | Suhr Riot LED (R) |

Compressor and Graphic EQ names and ordinals are identical. These are vendor
enum labels, not a claim about circuit identity or audible differences.

## Separate live observation, 8 December 2026

Before extraction, the contributor read the connected Axe-Fx III through the
existing guarded read-only observer. Owner-declared chassis: MK2. Exact
observed firmware: `33.02.20261113`. Product identity SHA-256:
`7f6b964ac95cdab2512926d6f735a32328e133d76475b1aea7e443cd637ee0e5`.
Preset 329, scene 1 was captured twice with matching complete observations.
The result matched the original saved reference exactly:
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.

This observation identifies the connected firmware and records unchanged state;
it does not independently verify selector encoding. No model, parameter, scene,
preset, NAM, IR, global, Store or firmware write was performed.

## Independent editor comparison and unresolved display names

Normal Axe-Edit navigation opened the three type pickers without choosing a
different model or channel. Compressor and GEQ names were read from actual UIA
MenuItem elements; Drive names were visually transcribed from the complete
87-entry screenshot because that picker in 1.15.04 does not expose row names.
All screenshots were inspected. The pickers sort names for display: their
display row numbers are not the device's enum ordinals.

- All 19 Compressor names matched exactly.
- 17 of 18 GEQ names matched exactly. The editor displays `4 Band JMPre-1`,
  while the metadata says `4 Band JMPRE-1`.
- 86 of 87 Drive names matched exactly, including both corrected Riot labels.
  The editor displays `Chiron Boost`, while the only unmatched metadata entry
  is ordinal 72, `Colortone Booster`.

The last pair is an unresolved display discrepancy, not an established alias
or a proven selector correspondence. The catalog deliberately retains vendor
metadata names verbatim. It does not add either display spelling as an alias
or guess the wire ordinal of `Chiron Boost`. Consumers must not interpret this
slice as complete editor-label matching or model-write authority. A display-name
resolver, if needed, requires a separately reviewed follow-up.

The native type menus were cancelled; the editor was closed normally. A fresh
independent complete read-only observation after picker inspection and refresh
again equalled the original reference exactly, including its full digest above.
No restoration or preset reload was needed or performed. The failed strict
name comparisons are retained locally alongside the final comparison report;
they were not silently normalised into a pass.

## Software and publication boundaries

Tests cover both exact profiles, the two differing names, unchanged historical
data, fresh returned mappings, unknown builds and malformed/substituted files.
Reports remain explicit: no live model list fetched, no generic setter enabled
and no hardware writer qualified by this metadata slice.

The raw observation/cache and private presets remain local. The distribution
contains only factual public model enums and their provenance fingerprints.
