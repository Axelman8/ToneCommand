# Codex CLI planning hold

The previous Codex CLI runner is suspended pending a verified tool-free
execution contract. Read-only execution alone does not prohibit tool use or
inherited configuration. The old process runner was removed, not advertised
as fixed with extra unverified flags.

Saved backend/model preferences are retained. Settings and the planning status
explain that Codex is unavailable. Selecting it refuses before CLI discovery,
account/config reads, process creation or output allocation. STOP before a
stream starts cancels without a blocking fallback. No other provider, account
or paid API is selected automatically.

To use another existing backend, choose and configure it explicitly in AI
settings. This hold does not change the unit's capabilities, physical levels,
controller mappings, reviewed SEND permissions or preset storage. It does not
grant a generated plan permission to use tools or hardware independently.

A replacement needs an independently verified all-tools-off contract,
configuration isolation, process-tree cleanup, cancellation and bounded pipe/
file output. Those requirements remain development work. Existing CLI backend
hardening tracked upstream in issue306 is separate; no blanket CLI-security
or complete Axe-Fx III support claim is made here.
