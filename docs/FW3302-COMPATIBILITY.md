# Official33.02 migration checkpoint

15 November2026, Mark II, Windows. This increment names an independently
observed build; it does not qualify a writer or reuse the33.01 identity pin.

## Read-only evidence

- The user's updated Axe-Edit1.15.04 displayed FW33.02 on the Mark II.
- A separate direct TC read through the strict read-only output wrapper
  observed the complete firmware response and unchanged329/scene1 context.
  Seven firmware/current-preset/current-scene GETs, no SET, recall or Store.
- The response contains build date13November2026 and time15:16:43. Its SHA-256
  is `7f6b964ac95cdab2512926d6f735a32328e133d76475b1aea7e443cd637ee0e5`.
- Only that full response names33.02.20261113. Unknown or changed responses
  do not inherit the label. Both adapters continue to refuse sound/storage
  mutations on this unqualified build.

## Firmware delta requiring verification

The manufacturer's33.02 release notes describe Amp output-transformer and
Drive algorithm changes, Phaser Vibe changes with three new Expert controls,
Multiplexer transition changes and a new5/8-band graphic EQ in NAM Player.
The fresh paired editor definitions contain2,893 parameter records versus
2,883 in the currently retained33.01 cache. Section19 adds one numeric record
and expands its model enum, section54 changes one type code and NAM section60
adds nine records. No public model roster changed in this pair. Earlier cache
snapshots are historical; metadata records are not write permissions.

Do not assume unchanged complete layouts for NAM or Phaser. Core Amp/Cab,
effect scalar/model, scene/channel/bypass, controller and Store compatibility
need their own applicable delta evidence and full preservation checks before
being enabled. Old32.06/beta/33.01 proofs stay recorded with their original
scope. No MK1 hardware verification or new NAM installation is claimed.

Source: manufacturer's[33.02 firmware ZIP with Release Notes.pdf](https://www.fractalaudio.com/downloads/firmware-presets/axe-fx-3/33p0/axefxiii_dsp_rel_33p02.zip),
linked by the[regional downloads page](https://www.g66.eu/en/products-fractal-audio-axe-fx-iii-downloads).
No firmware was installed by TC or by this verification tool.

## Closed grid qualification fixture

`devices/axefx3/qualification3302.py` is an opt-in developer experiment, not
registered in the application, AI reference or device capabilities. It tests
only the ten previously captured horizontal Compressor1/Drive1 steps on a
detached fifth row of empty329, scene1, exact33.02 identity and declaredMK2.
The final output wrapper consumes one exact step permission before output.
Full counted native state must settle after every step, and the complete
original state must match at the end. A900-second lifetime, foreign state
change or ambiguous output stops the sequence without repeating a SET or
automatically recalling/rewriting the preset.

An editor checkpoint releases MIDI first. Reacquiring it requires the entire
held checkpoint to match before proceeding. No input/output blocks, models,
levels, effects parameters, scene/channel/bypass, controllers, Store or NAM
commands can be emitted through this experiment. Synthetic tests alone are
not qualification and do not enable any production33.02 write capability.

Count metadata remains part of that comparison: insertion adds exactly the
new block's validated count and deletion removes only that count. A separate
explicit Comp-only cleanup requires a retained full empty baseline and a
fresh state differing by exactly one disconnected Compressor1 at the measured
position. It cannot continue an ambiguous write or clear unrelated blocks.

## Native component acceptance, 15 November

The closed horizontal Comp/Drive fixture completed all ten steps on the
exact observed Mark II33.02 build. Ordinary Axe-Edit1.15.04 accessibility
reads independently showed both blocks and one cable at the midpoint, and
84 empty cells with zero cables after removal. Complete counted native state,
including system200/201, all32 modifiers and eight scene names, matched the
original current-scene state again. No scene recall or Store was issued.

The separate `Release3302AmpWriter` retains its own full-response fingerprint
and the existing exact one-use Gain/Mid codec/review. A detached Amp1/A,
model0 (`59 Bassguy Bright`), had the expected568-word block. Four real SETs
changed its primary Gain and Mid from5.0 to5.6 and back to5.0. Independent
Axe-Edit reads confirmed both changed and restored values; this model labels
the primary control `Treble Gain`, not `Gain`. `Normal Gain` remained5.0.
Every other captured surface was preserved. The detached Amp was explicitly
removed and a fourth independent editor checkpoint confirmed the empty grid.

These are developer components, not normal AI/new-rig/SEND qualification.
No production33.02 writer gate was widened. No model choice, channel/scene
transition, effect voicing, level, controller, cabinet/IR/NAM memory or Store
was tested by the Gain/Mid experiment. All eight separate scene maps were not
surveyed, and no physical audio, loudness or matching-tone proof is claimed.
