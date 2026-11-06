# Save the current Axe-Fx III preset

Permanent saving is separate from generating a proposal and sending changes.
The currently qualified profile is MK2, exact official33.01.20261031, on the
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

The developer qualification used only owner-authorized329. Current-firmware
Axe-Edit output supplied the exact Store frame. Native checks persisted and
reloaded a four-cell/two-shunt parallel fixture, four distinct compressor
thresholds and eight distinct scene names/channel/bypass assignments. Ordinary
Axe-Edit independently checked all eight scenes and all four thresholds. Separate
cleanup restored, saved and reloaded the original empty preset and all eight maps.
Reference326/328 and shared NAM/IR/global/firmware memory were not written.

Stored-name bytes after the first NUL are diagnostic `ghost` text, not the preset
name. The unit may clear those old bytes when storing. Native qualification
compares the complete edit state, all maps and the logical stored name; it does
not claim a byte-for-byte dump of persistent flash or preservation of ghost text.
