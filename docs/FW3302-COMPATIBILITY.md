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
The current editor definitions contain2,893 parameter records versus2,882 in
the earlier33.01 inventory. Metadata records are not write permissions.

Do not assume unchanged complete layouts for NAM or Phaser. Core Amp/Cab,
effect scalar/model, scene/channel/bypass, controller and Store compatibility
need their own applicable delta evidence and full preservation checks before
being enabled. Old32.06/beta/33.01 proofs stay recorded with their original
scope. No MK1 hardware verification or new NAM installation is claimed.

Source: manufacturer's[33.02 firmware ZIP with Release Notes.pdf](https://www.fractalaudio.com/downloads/firmware-presets/axe-fx-3/33p0/axefxiii_dsp_rel_33p02.zip),
linked by the[regional downloads page](https://www.g66.eu/en/products-fractal-audio-axe-fx-iii-downloads).
No firmware was installed by TC or by this verification tool.
