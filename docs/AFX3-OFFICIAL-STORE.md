# Save the current Axe-Fx III preset

Permanent saving is separate from generating a proposal and sending changes.
The qualified profiles are MK2, exact official33.01.20261031 and
33.02.20261113 with connection-scoped compatibility consent, on the
existing native Windows x64/Python3.12/mido writer. Other firmware/chassis are
not granted Store by changing a dropdown. No destination allowlist is expanded.

## In the interface

1. Finish or explicitly discard any pending proposal or controller review.
   Store never applies an unsent proposal, and opening it does not discard one.
2. Open **Settings > Save current preset**, or use the Store section after SEND.
   A new AI request is not required, including when the selected planner is held.
3. Choose **PREVIEW STORE**. Check the current slot, stored name being replaced
   and edit-buffer name being saved. The preview does not change scenes or flash.
4. Confirm external audio mute and permanent storage separately, then choose
   **STORE CURRENT PRESET**. Only the selected, already-permitted slot is written.
5. Read the result. The workflow checks all eight scene maps and returns to the
   original active scene. It does not automatically reload, listen or install NAM.

Changing device, preset, scene, firmware or chassis clears the UI preview and
both acknowledgements. Closing the dialog clears them too. The server separately
binds a single-use ten-minute token to the connection, full state, destination
and existing allowlist. Changed settings, another review, expiry or unreadable
state require a fresh preview. A successful reviewed plan grants no Store right.

## Verification and failure behavior

The complete opaque blocks, grid, channel data, modifiers and names are read
before preparation. SEND STORE surveys all eight scenes under the acknowledged
external mute, rechecks state/destination/expiry immediately before one captured
Store command, and verifies full state and eight scene maps again afterwards.
Temporary flash-busy read failures permit bounded read retries, not another SET.

After an uncertain output or mutating survey, execution stops with sticky
uncertainty. There is no retry, rollback, forced preset reload or second Store.
Keep audio muted and inspect the unit. Store is not an audio limiter and cannot
prove audible balance, physical controller behavior or a match to a recording.

The original33.01 developer qualification used only owner-authorized329. That
firmware's
Axe-Edit output supplied the exact Store frame. Native checks persisted and
reloaded a four-cell/two-shunt parallel fixture, four distinct compressor
thresholds and eight distinct scene names/channel/bypass assignments. Ordinary
Axe-Edit independently checked all eight scenes and all four thresholds. Separate
cleanup restored, saved and reloaded the original empty preset and all eight maps.
Reference326/328 and shared NAM/IR/global/firmware memory were not written.

The33.02 follow-up used the same captured same-slot329 frame on the exact MK2
identity. A temporary preset name and Amp1/A Gain1.8 to2.0 were persisted,
explicitly reloaded and compared with complete state and all eight original
scene maps. Axe-Edit1.15.04 independently confirmed the new name and Gain2.0,
unchanged model/Mid/Level, active channel A and14-block/13-cable graph.
The original name and Gain1.8 were then deliberately restored, stored once,
reloaded and compared with the full original again. The second independent
editor comparison confirmed the original values and name. No other preset,
NAM/IR or global memory was selected or changed.

A private qualification helper initially stopped after the two edit-buffer
SETs because it called an existing verification function with the wrong number
of arguments. It had not sent Store. The failed receipt is retained. A fresh
read-only diagnosis classified the exact two edits, all unrelated state and
the unchanged saved destination; neither SET was resent. Only then did a
separate fixed-stage helper send its first Store. This was not retrying an
unknown permanent write. Normal application acceptance and frozen-source
integration tests are separate from these native primitive observations.

## FW33.02 application acceptance, 11 December2026

Exact runtime `17195b7535a7ba9091824608b2a53b0f7b36f9e9`, normal Windows
launcher, actual Chrome and the existing user configuration, not mocked HTTP:
Settings > Save current preset showed the current329 destination and stored
name. Preview sent no Store and left Commit disabled. External mute alone
still left it disabled; separate permanent confirmation enabled it. One normal
Store request completed in21.169s, reporting all eight maps verified and no
automatic reload. The consumed preview could not send again. No AI request,
proposal discard, raw frame endpoint or account change was involved.

The server closed normally and released MIDI. A separate scene-only reader
then verified the complete original preset digest
`ab0ff16c6c6cb70282d321c7e9a75cd4c89ccd7a16ae9727b81af7dbf4210e6e`,
all eight original scene maps, selected scene1 and stored destination name.
Axe-Edit independently confirmed the original name, Double Verb Vibrato,
Gain1.8, Mid5.5, Level-12, active Amp A and original14-block/13-cable graph.
It closed normally without parameter or Save inputs. No physical listening,
whole-flash dump or physical MK1 qualification is claimed.

The first launcher listener-enumeration check refused before connection; the
single live process was identified read-only, then the ordinary launcher reused
that exact source/process. No second server or forced stop was used. UI review
also caught a top-left translucent Store dialog; the following presentation-only
change centers it, uses an opaque panel and separates the acknowledgement rows.
Actual Chrome with mocked APIs tests this layout and all existing consent,
target-invalidation and SEND behavior. The final installed GET-only check is
separate; it does not repeat the permanent write merely to test styling.

Private receipts: `store3302-browser-20261211.json`,
`store3302-api-independent-20261211.json`, `store3302-editor-api-20261211.json`,
the native trial/restore reports and screenshots. Raw preset/account files are
not published. Final-source full regression is recorded outside these component
results, not assumed from the earlier controller-only full run.

Stored-name bytes after the first NUL are diagnostic `ghost` text, not the preset
name. The unit may clear those old bytes when storing. Native qualification
compares the complete edit state, all maps and the logical stored name; it does
not claim a byte-for-byte dump of persistent flash or preservation of ghost text.
