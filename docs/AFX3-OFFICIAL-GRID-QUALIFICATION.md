# Official 33.01 grid qualification

This is a developer fixture, not free AI routing or a new SEND action. It does
not authorize editing an arbitrary existing chain, Send/Return, Store or MK1.

`devices.axefx3.official_grid_fixture.Fixture` runs one named ordered round trip
on an empty MK2 preset329, scene1, exact firmware33.01.20261031, with explicit
external-mute confirmation. It never accepts caller-supplied bytes or positions.
The caller must own MIDI exclusively. No whitelist or older firmware guard is
changed, and no normal application route is registered for the fixture.

| Sequence | Frames | Measured operation |
|---|---:|---|
| `moves` | 12 | Place Comp1 at[5,1], move right/down/up/left, remove it. |
| `horizontal` | 10 | Place Comp1[5,1] and Drive1[5,2], connect, disconnect, remove. |
| `diagonal` | 10 | Place Comp1[5,1] and Drive1[6,2], connect, disconnect, remove. |
| `parallel` | 24 | Place Comp1/Drive1 on row5 and two shunts on row6, connect four forward cables, disconnect each, remove all four cells. |

Coordinates are human one-based. No Input/Output or Send/Return is present.
Cursor selection is included in the frame count. Every operation checks fresh
complete opaque state; only the expected added block, cell or cable may change.
All eight original scene maps are surveyed and checked after each round trip.
An uncertain output latches the component and device; there is no repeated SET,
automatic rollback, cleanup, preset reload or permanent save after failure.

Independent ordinary Axe-Edit comparisons verified each of the four moved
positions, horizontal/diagonal cables, both disconnections and the final empty
grid. Screenshots confirm cable direction; accessible cable counts independently
confirm presence/removal. These comparisons used the literal qualification pass,
not capture injection. The actual developer component also completed all32
operations on the unit, including complete restoration after each named batch;
that native result is separate from the literal pass and synthetic tests.
The additional parallel fixture is restricted to columns1/2, rows5/6, and the
previously captured insertion/cable order. Both horizontal and both crossing
connections are checked, including destination masks96. Shunts do not create
parameter/bulk records. They may not replace occupied cells, and connected
shunts may not be deleted. This is detached testing, not a playable parallel rig.
Native and independent current-firmware acceptance of this new component must
be recorded separately from synthetic tests. The current official33.01 MK2
literal pass checked every step's complete state, with ordinary Axe-Edit
screenshots of both shunts, all four cable directions and their removal. The
actual extended component then completed its24 operations, restoring the full
empty preset and all eight original scene maps. This does not qualify other
positions, instances or graph shapes.

Neither synthetic tests nor the fixture's existence qualify a general graph
executor, all block instances, arbitrary shunts/merges or controller preservation
on arbitrary existing sounds. A normal state-bound REVIEW/CONFIRM/SEND bridge
and wider independent measurements remain required before user-facing release.
