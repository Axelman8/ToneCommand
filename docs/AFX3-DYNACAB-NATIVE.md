# Axe-Fx III Dyna-Cab component

Status: native component and a normal four-scene AI/build workflow verified on
the exact MK2 profile below. This is an unofficial integration, not an upstream
release or a blanket firmware/MK1 qualification. The final editor comparison was
semantic-only; four-scene visual cycling needs an accessible Windows desktop.

## Measured source

- Axe-Fx III MK2, exact firmware 33.02.20261113; editor 1.15.09.
- Identity SHA256: 7f6b964ac95cdab2512926d6f735a32328e133d76475b1aea7e443cd637ee0e5.
- Editor definition SHA256: 98af8a096c0a1ce5376e515d64f42688aff88b7902102c44ff6680fec3e6989b.
- Cab1, channel A, first cabinet/microphone slot only; block62, 424 words.
- User-approved test preset329, scene1, external monitoring muted. No Store,
  installation, firmware, shared NAM/IR-memory or global-I/O action.

Ordinary Axe-Edit selections were correlated to a single passive outgoing
WinMM trace. The unchanged observer opens/sends no MIDI, replaces no arguments
and observes no input callbacks. It stays resident until normal editor exit,
with no live unload/detach. This records the editor's traffic, not a simulator
or a successful TC write.

All 58 cabinet names were checked independently in the editor picker and
against the local definition roster. The editor numbers/sorts the choices
differently from the native roster. For example, display8 is 1x12 Blankenship
(native45), and display44 is 4x12 1960TV (native31). Never subtract one from an
editor display number or resolve these names to a static Factory IR.

The recorded controls are:

| Control | Cab word | Physical/enum domain | Captured setter scalar |
| --- | --- | --- | --- |
| Mode | 31 | Legacy0 / Dyna-Cab1 | Enum value |
| Cabinet | 85 | 58 named native choices0..57 | Native enum value |
| Microphone | 89 | Condenser, Ribbon, Dynamic1, Dynamic2 | Enum0..3 |
| Position | 93 | Cap0 to Edge10 | Physical position /10 |
| Distance | 97 | 0..24 cm | Physical distance /24 |

All five use the captured01/09 setter, including literal zero. Do not substitute
the generic82 zero setter. Position endpoints display Cap/Edge, not numbers.
Normalized numeric bulk values use the existing65534 scale; enum bulk words are
direct indices. Codec corpus comparison covers82 correlated editor steps and86
captured SET frames, including all58 native cabinet ordinals, all microphones,
numeric endpoints/intermediates and the mode round trip. Corpus and component
native evidence are recorded separately.

After the changed fixture, two complete matching native observations differed
only at Cab words31/85/89/93/97. Other channels, blocks, modifiers, grid, bypass,
target and scene labels were unchanged. Explicit editor restoration and a fresh
complete native observation returned exactly to the original digest:
ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e.
References326/328 were not selected or changed.

## Implementation boundary

`dynacab_map.py` contains the captured vocabulary/codecs, not a firmware or
application permission. `dynacab_writer.py` subclasses the existing preserving
scalar engine. Small internal typed-edit/review/display hooks keep its existing
fresh-state, deadline, once-only, full-preservation and uncertainty behavior.
The old scalar boundary still accepts only its original SettingEdit type and
displays. There is no second copied transaction/retry/rollback implementation.

The new output boundary accepts only DynaCabEdit, one control at a time, and
only the five literal display queries. Existing Cab1/A is required. Controls
other than mode require Dyna-Cab already selected; no hidden mode transition.
Modifier ownership of any of the five controls stops editing. No level, mute,
pan, second slot, other channel/instance, route, controller or Store permission.

The separate scalar component remains unregistered. The consuming normal build
compiler uses its captured codecs through closed typed operations, not a second
transaction or copied preserving writer. One shared Cab1/A/IR1 microphone setup
may serve all1-8 scenes; other voices may have different Amp/effect settings.
All voice.cab objects must use the same Dyna setup. Mixed sources/different mic
setups refuse before Review. Dyna transitions require bypassed CabA and quiet
OutputA staging, then independently verified physical settings. Static IRs are
not a fallback. No pack installation is performed; the Dyna pack must exist on
the unit. Physical MK1, other firmware and the actual shared AI/browser workflow
remain separate qualification scopes. A name/cache never grants write rights.

## Component acceptance on the exact MK2

Clean source04a3b215d5448c952c82165430a22733fc2bcc88 passed669 mandatory and
affected tests, plus native tests with Cab active and bypassed. Each case used
nine Dyna SETs, including literal-zero position/distance and maximum distance,
then five explicit restoration SETs. Independent editor checks verified cabinet,
mic, physical position and distance, then the restored Legacy configuration.
Two additional native Amp Gain SETs tested the unchanged scalar transaction.
Total30 native SETs; no Store, install or global write. Complete final state
matches the original digest above. The editor's accessible Bypass button name
did not reflect its state; independent grid bypass and native status were used
instead. This is not proof of other Cab slots/channels or an audible tone match.

## Normal AI/build acceptance

Consuming source707288804d6b44f906bd4f58cfcb8f869f201f3f used the owner's saved
Codex/gpt-6.3-astra connection, not a synthetic planner or MIDI simulator. An
original four-scene request went through normal PLAN, REVIEW, CONFIRM and SEND.
TC chose 2x12 LEAD80, Dynamic1, position3.8/10 and distance5cm for shared CabA.
Glass Clean, Warm Crunch, Full Rhythm and Singing Lead used four different Amp
models and configured effect states. All631 operations were checked,314 actual
SETs read back, four persisted scene maps verified and Output1 set to-6dB.
No Store, controller, pack/NAM installation, global-I/O or firmware action.

Independent Axe-Edit1.15.09 semantic reads confirmed the named Dyna cabinet/mic,
physical position/distance and Cab1/A. The two visible M buttons both expose the
stale name "M: Off"; their actual TogglePattern states were0 and1 respectively,
with both Solo states0, independently confirming IR1 unmuted and IR2 muted.
No parameter, scene, channel or save input was used by that check. The editor
closed normally, and fresh complete native state matched the completed SEND
state exactly. This is not a screenshot or independent four-scene visual tour.
Windows returned no foreground window and screen capture failed; no desktop
security setting was bypassed. The earlier visual attempt stopped before input.

The test leaves preset329/scene1 as an UNSAVED AI-DynaStudio fixture. References
326/328 remain untouched. Component restoration proofs above concern the
earlier component fixtures; the complete new preset was not automatically
discarded or silently stored. Functional readback does not establish a matched
reference recording, safe physical loudness or a successful listening test.

## Using the normal workspace

In REQUEST, open Design Options and choose Cabinet source: Dyna-Cab (shared A).
State the desired scenes/roles and any preferred supplied cabinet/microphone or
physical position/distance in the request. Automatic, Factory IR and User IR
remain separate choices. Check the shared CabA disclosure and physical mic
settings in PLAN/REVIEW, then use normal CONFIRM/SEND with external audio muted.
Changing the cabinet-source preference invalidates the old proposal. Afterwards
audition at low physical volume. Saving is a separate, explicitly confirmed
action. The Dyna pack must already be installed; TC does not install it here.
Reference-spectrum comparison/refinement is a later scope, not Tone Match or a
generated correction IR, and is not claimed complete by this cabinet feature.

## Negative evidence retained

The older development-only cache parser stopped on the NAM scratchpad grammar.
The existing production amp_cache full-file parser handled that exact grammar;
its bounds were not relaxed. Initial window screenshots were unusable because
the saved editor window lay outside the visible desktop. Ordinary window
repositioning fixed that; earlier semantic-only captures are not visual proof.
The first numeric calibration stopped at the Cap endpoint label, and the next
stopped at the picker label format. Fresh reads resolved each state before
continuing. Their incomplete reports are retained and are not called successes.
