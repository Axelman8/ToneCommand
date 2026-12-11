# Axe-Fx III weekend test, 11 December 2026

This describes the local integration candidate, not an upstream release or a
claim that every Fractal function is supported. Installation and native
acceptance must be confirmed separately. Small public PRs remain independent
of installing this broader local fork. NAM stays last.

## One installation, two explicit workflows

Use the existing installation and port 8909 only. The default shortcut still
opens the full FX3 builder at `/axefx3`. The alternative CurrentSound startup
opens the shared request/Review/Confirm/SEND interface at `/`.

From the installation directory:

```powershell
powershell -NoProfile -File tools/start_tonecommand.ps1 -Workspace Build -Connect -AxeFxVariant mk2
powershell -NoProfile -File tools/start_tonecommand.ps1 -Workspace CurrentSound -Connect -AxeFxVariant mk2
```

Run only the command for the desired workflow. If another mode is running,
the launcher refuses instead of starting another server, taking MIDI from
it or terminating it. Close that server normally before switching modes:

```powershell
powershell -NoProfile -File tools/start_tonecommand.ps1 -Stop
```

Stop verifies this checkout's listener/process, uses authenticated Disconnect
and waits for MIDI release before normal Ctrl+C. Busy/refused/unknown owners
are not forcibly terminated. Stop does not undo, reload or save the edit buffer.
Keep Axe-Edit closed while TC owns MIDI. Account/provider choices and stored
settings paths are retained; this does not add a paid provider fallback.

The new startup mode is MK2-only. Choosing MK1 does not transfer MK2 hardware
qualification. General MK1 development support and memory rules are separate.

## Build: larger local preset workflow

On the current MK2 FW33.02 compatibility path, explicitly acknowledge the
displayed exact firmware/chassis warning for each new connection. This is
bounded compatibility, not blanket firmware qualification.

- Text-based AMP/CAB design, clarification questions, review and deliberate
  SEND; one to eight scenes with up to four complete channel voices.
- The measured fixed first-row chain is Input, Wah, Drive, Compressor, Amp,
  Cab, Chorus, Delay, Reverb, GEQ, PEQ, Pitch, Volume/Pan and Output.
- Effects can have different scene bypass states. A shared channel has shared
  voicing: eight scenes do not mean eight independent Amp1 channel settings.
- Amp catalogue and Legacy Cab selection use the verified host references.
  The effect palette is not the whole on-device effect-model catalogue.
- Final Output1 is -6 dB after quiet construction staging. This is neither
  automatic loudness matching nor a physical limiter.
- Supported existing-preset refinement has its own read/scan/review flow.
  It preserves the admitted original settings and route; arbitrary insertion,
  unknown modifiers or an unsupported existing graph are not a scalar tweak.
- Local audio/URL analysis can inform a musical interpretation. Measurements
  do not prove isolated guitar, original equipment or an exact recording match.

Empty grids and the exact supported chain have bounded build paths. A different
occupied graph is refused, not silently erased. Start weekend experiments on
a deliberately chosen test preset. Keep good references 326 and 328 intact.

On this FW33.02 path, new controller-binding writes, automatic Store, NAM and
Dyna-Cab conversion are not admitted. Existing pedal bindings can be retained
where the preservation checks allow it. Global MIDI CC mapping is never set
by choosing an External source. A wah filter is not a pitch shifter.

Suggested build request:

> Build four scenes for warm blues rock: clean with a little room, a punchy
> edge-of-breakup rhythm, a darker driven rhythm, and a singing lead with
> clearly audible delay and chorus width. Use AMP/CAB, no NAM. Explain which
> channel each scene shares. Keep the final output at -6 dB and do not save.

Set the scene-count field to four too. Review the proposed effects and voices;
do not infer an effect was applied merely because it was mentioned in prose.

## CurrentSound: smaller measured shared workflow

This pilot changes the current sound, one reviewed action per request. It is
not a full-preset builder. Fresh observed firmware/model/channel/Level/modifier
conditions determine what the AI may propose. A catalogue name alone does
not authorize a write.

The shared table has 26 measured scalar rows across Amp, Drive, Chorus,
Phaser, Delay, Reverb, Compressor and GEQ. Not all rows are available in every
loaded preset: each retains its specific model/instance/channel conditions.

Amp Gain/Mid contexts include the original measured Bassguy, the separately
qualified active Double Verb at -12 dB, and Brit 800 at -12 dB in its separately
qualified active or bypassed states. Gain/Mid have a one-unit maximum change
per review, in 0.1 steps. None of these scalar qualifications permits the
planner to engage an amp, raise Level or use other unmeasured contexts.

Existing measured effect bypass or scene recall can be requested through the
same stages. The staged-model profile additionally admits the specifically
measured Amp A model resets, with explicit shared-voicing reset consent. It
may bypass the current amp before a model reset and leaves it bypassed. It
does not automatically engage the amp or raise Level. No new blocks, route,
controllers, scene names, Store or NAM are authorized by this pilot.

On the qualified Double Verb fixture of saved preset 329, try:

> Set the current Amp1 channel A Gain to 2.4. Keep its Double Verb model,
> Mid, Level, bypass, other channels, effects, scenes and route unchanged.
> Do not save.

Then separately request the original Gain 1.8 if desired. Review shows the
actual model and warns that other scenes sharing channel A share its setting.
This is not automatic Undo. A changed target or uncertain readback stops the
flow; do not repeat SEND after a possibly delivered write.

## Audition and report

Keep external monitoring muted throughout construction and transitions.
After a fully verified SEND, audition at low physical volume. Check audible
scene contrast, bypass, pedal direction and relative loudness yourself.
Software readback does not establish those listening results.

Record the TC revision/workflow, exact firmware/chassis, preset and scene,
typed request, proposed changes, final result and what you heard. On a refusal,
include the message and a screenshot with account/key data removed. Do not
share access keys, provider settings, account files or raw private captures.
No automatic Store is provided on this FW33.02 path. Save on the unit yourself
only if you intentionally want to retain the edit buffer in a chosen slot.
