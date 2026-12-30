# Security

| Threat | Control | Test |
|---|---|---|
| Orca agent with full shell access edits the store or presses Approve (planned setup) | Store and token outside the agent sandbox; proof of a person per approval | stage 1 fork exit test |
| Agent applies its own change | No approve tool; agent token scope | P2, P9 |
| Agent uses its shell to get around the server | Launch mode: no built-in tools. Attach mode: server enforces; local files stay reachable by a shell agent, so true enforcement needs the team server | P6 |
| Prompt injection from model text or PDFs | Treat as data; typed operations only; approval | eval 10 |
| Code execution tools | Not registered; removed from vendored bridges | grep + test |
| Stale or altered approval | Digest and base revision | P2 |
| Other websites calling the local server | Loopback, host allow-list, token in a custom header (no CORS) | test |
| Secrets in logs | Redaction; curated child environment | test |
| Malicious IFC/PDF/DXF | Size limits; parse in a separate process with time and memory caps | test |
| Client data to third parties | The user's chosen AI provider receives what the agent reads; say so in the UI. No telemetry by default | review |
| Dependency compromise | Lockfiles, pinned vendored commits, scan in CI | CI |

Before release: independent review of the server, runner and add-ins; no open high findings.

## Built in stage 1
Loopback only; host header allow-list; per-run human token held in memory and required on every API call; MCP server has no approve, reject or undo tool; strict operation schemas; size limits on operations and elements. The MCP server and the web server share the SQLite file, so an agent with its own shell could still edit it (see "Trust" in `ORCHESTRATION.md`). Orca's Claude chats use the Agent SDK, which invariant 5 forbids on a subscription: turn them off in our fork and use terminal agents.

In-app agent: started only by the token holder; no built-in tools; strict MCP config; curated environment; temporary working folder. Claude is started with `--setting-sources ""`, so the user's own settings and hooks are not loaded. An agent you attach yourself, with its own shell, can write the database directly and bypass approval. The token is the only proof of a human: anyone with the printed link can approve.
