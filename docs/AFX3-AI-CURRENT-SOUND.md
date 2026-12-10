# Axe-Fx III AI-first current-sound pilot

This consumes the measured settings table and generic preserving writer.
It is a deliberately bounded first end-to-end caller, not all Axe-Fx III
support. No per-family screen is added. Existing default read-only behavior
is retained unless the process explicitly selects TONECOMMAND_AXEFX3_AI_3302=1.
That opt-in cannot overlap the older writer flags. Physical MK1, other exact
firmware identities, models and channels remain outside this qualification.

## Player workflow

Use the ordinary request field, for example: "Give this current sound a
little more bite without changing its volume." The conversation receives the
available measured settings, and the ordinary plan endpoint receives the
same limits. A request can produce one current-sound scalar proposal or a
clarifying question. Review, Confirm and SEND use the existing shared stages.
The legacy manual Amp input is hidden for this selected writer.

Before Review, strict validation rejects invented settings, wrong instances,
booleans as numbers, out-of-range values and unsupported operations. This
initial caller refuses multi-action plans rather than partially sending them.
It does not build a new preset, select models/cabs, enable effects, recall
scenes, assign channels/controllers, rename or Store. Those transitions need
separate integration of their component evidence. The 26-row vocabulary is
not a promise that all 26 are available in the loaded sound: fixture/model/
channel/bypass/dependency conditions determine what is offered.

AI planning does not write. The connection and complete original observed
state are rechecked after the AI reply and inside preparation's host lock.
The single-use native review starts after planning; target changes, disconnect,
Gig Lock, changed proposals and stale tickets cannot authorize SEND. There is
no fallback to the generic FM9 executor or a different writer. Stored presets
remain untouched by construction: the writer has no Store operation.

The selected existing planner/account is used; this contribution changes no
provider, authentication or model configuration. It currently calls the
ordinary blocking planner under the settings lock. A cancelled client cannot
prepare or send its reply, but prompt cancellation latency still depends on
the backend's blocking call. No claim that every provider is interruptible.

## Acceptance status

Tests drive the ordinary API and review/confirm/send routes using independent
synthetic MIDI ports and an isolated fake AI. They cover successful application,
no duplicate SEND, unsupported requests and state/connection races. This is
not native browser, real-provider, MK1, audible or stored-memory hash evidence.
Native MK2 regression of the refactored writer and real typed-request/browser
acceptance are still required before deploying this pilot to the normal app.
The installed broader fork is not changed by publishing this draft.

The qualification mute requirement and previous bypass conditions are retained.
Player auditioning with monitoring on needs a separate justified policy and
test. Parameter bounds are not a physical audio limiter. NAM stays last.
