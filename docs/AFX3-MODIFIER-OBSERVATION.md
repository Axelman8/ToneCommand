# Passive modifier-label observations

This focused read-only component prepares independent controller readback.
It is not a controller writer, planner action or new application screen.
The normal adapter, observation output, scalar writer and default registration
are unchanged. There is no source assignment, allocation, scene recall, Store,
NAM/IR transfer, global setting or firmware/chassis write qualification.

`ModifierReader.observe([1, 2])` obtains a fresh complete observation, reads
three independent device-formatted labels for each explicitly selected modifier
slot, and requires another matching complete observation. Any missing display,
unknown modifier layout or concurrent change refuses the result. Unassigned
records may retain old fields; a label does not prove an active binding.

Only slots1-32 and fields0/10/17 are admitted. Virtual objects3-34 use field0
for Source; this is not an effect model-selector query. The exact14-byte passive
`01 10` form is checked both when constructing requests and at the final output.
Replies retain the existing bounded observation deadlines, traffic/byte limits,
checksum/model validation, fixed display envelope and ASCII/NUL requirements.
The result explicitly grants no hardware write or qualification.

## Evidence status

The first39 isolated software cases passed. Further mandatory/native checks
are in progress before publication; synthetic traffic is not hardware evidence.
Native qualification of a consuming controller writer remains a separate step.
