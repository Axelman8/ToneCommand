# Axe-Fx III weekend test, 11 December 2026

This describes the 11 December local integration, not an upstream release or
a claim that every Fractal function is supported. The native tests below and
the final installation check are separate evidence. Small public PRs remain
independent of installing this broader local fork. NAM stays last.

## Choose the right workflow

| Goal | Build, the normal shortcut | CurrentSound, the shared pilot |
| --- | --- | --- |
| Create a preset from text |1 to 8 scenes, up to 4 complete A-D voices|Not a new-preset builder|
| Choose amp/cab |Current host amp catalogue and Legacy Cab references|Only separately qualified model resets; not the whole catalogue|
| Configure effects |The bounded 14-block guitar route below|26 measured scalar rows across 8 families, depending on the loaded fixture|
| Adjust an existing preset |Separate scan and preserving scalar-refinement workflow|One current-sound action per reviewed request|
| Scene/effect states |Per-scene bypass and shared voice channels|Existing scene recall and 5 measured effect bypass families|
| New controller bindings on 33.02 |Wah, Volume and Advanced Whammy; explicit External1/2 choices within the qualified MK2 profile|Not admitted|
| Separately confirmed preset Store |Settings > Save current preset; current allowed slot only, exact MK2 profile|Not admitted|
| Automatic Store/NAM/Dyna-Cab on 33.02 |Not admitted|Not admitted|

The pilot is the smaller AI-first contribution being split for upstream review.
It does not replace the larger local builder or grant all hardware functions.

## Native verification snapshot

Real MK2, exact FW 33.02.20261113, external monitoring muted, test preset 329,
official Axe-Edit 1.15.04. These are individual trial timings, not guarantees.

| Actual typed-request trial | Plan | SEND | Functional result |
| --- | ---: | ---: | --- |
| Eight-scene AMP/CAB build |85.6s|537.252s|4 distinct voices, 254 reported edit-buffer writes, 8 scene maps verified|
| CurrentSound, Double Verb Vibrato Gain |30.386s|3.384s|Only the requested Gain changed; independently read and restored|
| CurrentSound, Double Verb Normal Gain |21.413s|3.239s|Only the requested Gain changed; independently read and restored|
| Two-scene controller Build |39.024s|448.627s|Review choice changed Wah2 to1 without revoicing; Wah/Volume bindings and both scene maps verified|
| Separate Settings Store |Not an AI action|21.169s|Current329 only, explicit permanent confirmation, 8 maps verified, no automatic reload|
| Four-colour Drive Build |57.281s|455.434s|Rat/PI/T808 OD/Blues OD on A-D, 276 reported writes, 4 planned maps/editor values verified|

The eight-scene build used clean, blues, British crunch and high-gain voices,
each with a rhythm/lead pair. Lead scenes added configured delay and chorus;
the pairs intentionally shared their complete amp/cab voice. A separate reader
checked 276 numeric words, all four voices, original routing/modifiers and final
Output 1 at -6 dB. A separate scene-only owner checked all eight maps; Axe-Edit
independently checked every scene's model, channel, bypass and amp values.

The test build was NOT stored. The known saved 329 was deliberately reloaded
after the tests, then its complete original state, all eight original maps
and independent editor values were checked again. 326/328 were not selected.
This verifies the selected saved preset, not a hash survey of all 1024 slots.
No hearing, artist-match, physical pedal or automatic limiter claim follows.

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
- Drive1 can use Rat Distortion, PI Fuzz, T808 OD, T808 Mod or Blues OD on
  A-D. Gain/tone names follow the model; Level is a0-10 knob, not dB, with
  the existing2.5 build ceiling. This is not all87 Drive models or advanced
  controls. See `AFX3-OFFICIAL-DRIVE-MODELS.md` for exact qualification.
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
The separate detached-shunt round trip in
`AFX3-FREE-GRID-3302-FOUNDATION.md` is measured preparation, not a released
arbitrary-routing feature or permission to create a Send/Return feedback loop.

On this exact MK2 FW33.02 path, first-instance Wah Control, Volume/Pan Volume
and Advanced Whammy Control can be assigned explicitly to External1 or2.
Choose in the request or the Review controller controls; apply a changed
Review choice before Confirm. Wah supports Off/Fast Pos, with channel scope
so an explicitly bypassed scene stays bypassed. Volume and Pitch use Off.
This is not arbitrary modifier targets, External3-16, custom curves or a global
pedal/CC setup. Existing supported bindings may be retained; unsupported
owners/curves refuse rather than being erased. See `AFX3-3302-CONTROLLERS.md`.
Automatic Store, NAM and Dyna-Cab conversion are still not admitted. Separate
confirmed saving is available under Settings > Save current preset, only for
the current slot inside your existing allowlist. Preview first, then confirm
permanent storage and external muting separately. It saves the actual edit
buffer, never an unsent proposal. See `AFX3-OFFICIAL-STORE.md`. Global
MIDI CC mapping is never set by choosing an External source. A wah filter
is not a pitch shifter. Physical sweep and audible balance need your own test.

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
qualified active Double Verb Vibrato and Double Verb Normal at -12 dB, and
Brit 800 at -12 dB in its separately qualified active or bypassed states.
Gain/Mid have a one-unit maximum change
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
No automatic Store is provided. If you want to retain a successful build, use
Settings > Save current preset or deliberately save on the unit. Check the
destination: permanent saving replaces the current slot, not a new free slot.
