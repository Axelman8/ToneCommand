# Axe-Fx III 33.02 existing ten-band Graphic EQ component

Separate acceptance component for existing bypassed Graphic EQ1/channel A,
10 Band Variable Q model4 at parameter15, exact measured33.02.20261113 identity
and declared MK2. Four complete20-word channels,80 words total. Other models,
instances, channels, identities and physical MK1 are not qualified.

| Control | Parameter | Independently observed band label |
| --- | ---: | --- |
| band1 | 0 | 31 |
| band2 | 1 | 63 |
| band3 | 2 | 125 |
| band4 | 3 | 250 |
| band5 | 4 | 500 |
| band6 | 5 | 1k |
| band7 | 6 | 2k |
| band8 | 7 | 4k |
| band9 | 8 | 8k |
| band10 | 9 | 16k |

Each admitted gain is-12..12dB in tenths. Nonzero SET uses0x09 literal dB;
the bulk law is linear-12..12dB. Zero uses0x52 normalized0.5, not a0x09
zero-GET sentinel. Negative zero is canonical. No clamping, booleans,
nonfinite values, finer precision, arbitrary addresses or hidden model edits.

Native numeric displays are unitless two-decimal strings. The fixed measured
model and independent editor band labels supply the gain domain. The reader
does not guess a unit from an arbitrary response. Model identity is bulk-only;
model display parameter15 is not in the final output boundary. Numeric band1
parameter0 is not a model selector.

## Review, preservation and limits

Use `GEQWriter.review_geq(GEQEdit(preset,control,value))`. Apply consumes an
unexpired connection-owned review and requires external audio mute and the
same complete target context. Matching values send no SET. Direct, foreign,
expired, replayed and cross-thread authority is refused at final output.

Every unrequested observed word, unknown/system block, modifier record,
name, grid/cable and current scene/channel/bypass must remain unchanged.
Modifier ownership refuses a gain edit even with source NONE. Bypass is
retained; other scenes sharing A share the intended band change. Independent
numeric displays and bulk values must agree after settled readback. Uncertain
writes latch and stop without retransmission, automatic restore, reload or
Undo. External mute is not a physical audio limiter.

No Q, Level, Balance, bypass, model, channel, scene, insertion, route,
modifier, memory/global, NAM/IR or Store write. No default planner, GUI or
general executor permission is enabled by this acceptance component.

## Acceptance evidence

8 December2026, muted329 retained the original14-block/13-cable chain;326/328
were not used. All ten numeric display GETs independently reported0.00 and
preserved the complete original observation. Axe-Edit III1.15.04 ordinary
semantic UIA independently identified all ten frequency/gain labels, model,
bypass, Level0dB, Balance0, Master Q1 and Thru. No screenshot or audible-tone
claim. One initial private helper wrongly expected a dB suffix and stopped
after a scalar GET, before any SET. That failed record was retained; a separate
exact-format read sequence verified every gain and full preservation.

Native endpoint/zero calibration, exact committed-source replay and any GUI
caller require their own recorded acceptance in this PR. Independent injected
traffic tests do not by themselves qualify hardware. Restoration reference:

`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`.
