# Adjust selected scenes in an existing preset

This workflow changes only qualified scalar settings. It does not replace a
model, move or add blocks, copy channels, change bypass assignments or store
the preset. Existing firmware, model, instance and chassis gates still apply.

1. Choose **Adjust the loaded preset**.
2. Under **Scenes to adjust**, select the scenes you want to change. All eight
   are selected by default for compatibility with the earlier workflow.
3. Confirm the target and external audio mute, then read all eight scenes.
   TC needs every scene map even for a one-scene edit to detect shared channels.
4. Describe the musical adjustment. The AI receives only qualified parameters
   isolated to your selected scenes. It explains the target for each selected
   scene and asks if the available settings cannot achieve the request.
5. Review the selected scenes and each actual before/after parameter change.
   Confirm the target and external mute, then send. Every original scene map
   is verified afterward and the original selected scene is restored.

## Shared channels

If Amp A is used by scenes1,3,5,7, changing its gain affects all four. Selecting
only scene1 does not authorize that write, even if Amp A is bypassed in another
scene. TC does not silently copy or reassign channels to work around this.
Select all four scenes and read again, or choose another achievable adjustment.
Answering a question in text cannot override the scene checkboxes.

Changing the selection discards an unsent proposal and its survey, but does
not change the device. An empty selection cannot scan or generate. Dialogue
continuations and review tokens are bound to the selected scope.

## Verification boundary

Automated contract, normal API/SEND simulator and shipped-widget Node tests
cover scoped editing and preservation. These tests do not prove a new native
parameter, model or MK1 behavior, nor acoustic correctness. Current native
end-to-end acceptance of this increment is recorded separately in the local
evidence, not inferred from simulator success.
