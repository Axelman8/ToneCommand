# Existing-account Codex text planner

15 November2026. This restores the saved Codex selection without an HTTP
provider, new API key, account switch or relocation of authentication data.
It does not promote any device firmware, model, route, controller or Store.

## Root cause

The official `@openai/codex-sdk`0.169.0 distinguishes `ErrorItem`, described
as non-fatal, from fatal top-level `error` and `turn.failed`. Its normal run
collects completed items and treats a failed turn separately. The measured
CLI profile emits one completed error item between `thread.started` and
`turn.started`: code execution is unavailable because its host is disabled.
It then returns valid text, `turn.completed` and exit0. TC's earlier parser
incorrectly treated that capability-disabled item as a failed request.

Only the exact measured pre-turn notice, once, with the expected fields and
an explicit diagnostic recorder, is admitted. It is retained, not erased.
Unknown diagnostics, fatal events, failed exits, missing completion, extra
answers, tools, invalid JSON, duplicate keys and invalid host schemas fail.

## Execution boundary

- Qualified native Windows x64 CLI fingerprints:0.164.0-alpha.11.1 and0.169.0;
  currently qualified model `gpt-6.1-sol`. Other binaries/models remain closed.
- Resolve the existing configured model without changing its settings. A
  custom account home, profile or provider is not silently changed to OpenAI.
- Ignore user configuration for the child invocation only, not managed
  policies or exec rules. Keep the normal Codex-managed authentication home.
- Disable shell, helpers, apps, plugins, hooks, Code Mode host and other tools;
  set read-only permissions and never approve. Model-facing tool lists are empty.
- Some native handlers still recognize fabricated, unadvertised calls. The
  patch handler's exact read-only rejection and the unavailable question tool
  are tested explicitly; this is not a claim that handlers disappear.
- A Windows job permits one process, no breakaway,512MiB process memory and
  only three explicitly inherited pipe handles. Timeout, cancellation and
  output limits own that job, never another application or TC's MIDI handles.
  A job object is not itself a filesystem or network sandbox.
- Schema and prompt are in an owned temporary directory/stdin, not shell
  interpolation. Closed schemas use CLI structured output. Open-ended maps
  use JSON instructions, but keep the identical process restrictions and
  mandatory Draft2020-12 host validation. Existing device compilation follows.

## Verification

The host validates decimal step sizes using exact rational decimal arithmetic.
For example, 4.3 is a valid multiple of 0.1; binary floating-point rounding must
not reject it. Off-grid values such as 4.31 still fail, as do wrong types,
bounds and unknown fields. Only a bounded schema keyword is reported on
rejection, never model text or a raw parameter value. A schema rejection is
classified as unreadable output, not as a missing Codex connection.

The offline qualification includes valid proposals/questions, malformed and
duplicate JSON, attempted commands/patches/questions, private-file and network
probes, oversized output and timeouts. Positive answers must work; universal
refusal is not success. Full synthetic reports stay local with no real keys.

Real existing-account tests succeeded for a schema-bound connection reply,
the ordinary TC design conversation and one ordinary Gain5.0->5.6 proposal.
No actual MIDI, preset change or Store was part of those model tests. Normal
device permissions, plan compilation, review and SEND consent are unchanged.

Official interfaces:
[Codex SDK](https://learn.chatgpt.com/docs/codex-sdk),
[non-interactive output](https://learn.chatgpt.com/docs/non-interactive-mode),
[CLI flags](https://learn.chatgpt.com/docs/developer-commands?surface=cli).
