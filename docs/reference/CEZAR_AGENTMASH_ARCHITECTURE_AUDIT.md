# Cezar × AgentMash — Architecture audit and actionable gaps

**Date:** 2026-12-20. **Scope:** Verified public repository documents and selected source code files, plus architecture-level deductions. Not a full security audit, fuzzing campaign, protocol compatibility matrix or independent benchmark. Any source-code assertion below is accompanied by a file path; a recommended mitigation is not evidence that a vulnerability has been exploited.

## A. Cezar architecture as implemented

Cezar is a TypeScript/Node service and CLI with a Hono versioned HTTP API, Zod schemas, SSE streams, persisted project/run state, YAML and graph workflows, agent runner adapters, Git worktrees, child task dispatch, GitHub operations, token information and a browser SPA. The major packages described in `AGENTS.md` are `packages/cezar` (service + CLI), `packages/contract` (Zod API contract), `packages/api-client` (typed client), and `packages/web` (SPA). Its agent v2 protocol normalizes provider events, whereas v1 events are retained for compatibility. Supported backends include Claude, Codex, Antigravity, OpenCode, Cursor, Pi, OMP, Junie, Copilot, Gemini and Kimi, with differing maturity.

**Specific source evidence:**
- `AGENTS.md` describes the Hono/Zod contract discipline and four workspaces, including `/api/v1` routes. https://github.com/open-mercato/cezar/blob/main/AGENTS.md
- `AGENT_PROTOCOL.md` describes `AgentRunner`, `AgentSession`, v1/v2 events, provider-native transports and their differences. https://github.com/open-mercato/cezar/blob/main/AGENT_PROTOCOL.md
- `packages/cezar/src/workflows/graph.ts` defines `dispatch`, `fork`, `join`, agent/check nodes, timeout-limited waits, and a human gate. https://github.com/open-mercato/cezar/blob/main/packages/cezar/src/workflows/graph.ts
- `packages/cezar/src/core/ui-events.ts` describes `task` as a real subagent spawn distinct from a `skill` invocation; captures tokens, tool status and file diffs. https://github.com/open-mercato/cezar/blob/main/packages/cezar/src/core/ui-events.ts
- `packages/web/src/routes/task-thread/subagent-dock.ts` derives visible nested subagents from parent-child tool events. https://github.com/open-mercato/cezar/blob/main/packages/web/src/routes/task-thread/subagent-dock.ts
- `packages/cezar/src/core/usage-windows.ts` separately normalizes Claude and Codex quota observations, without guessing unknown window applicability. https://github.com/open-mercato/cezar/blob/main/packages/cezar/src/core/usage-windows.ts

## B. Cezar gap register

| ID | Finding (evidence vs hypothesis) | Severity | MESH response / test |
|---|---|---|---|
| CZ-01 | **Observed:** Antigravity CLI argv includes `--dangerously-skip-permissions` in `core/antigravity-runner.ts`. The source notes a Git worktree is not an OS sandbox. | Critical for unattended work | Build permission-capability matrix; keep no-approval dangerous mode off in default profile; for fully autonomous runs require explicit trusted-scope/OS containment and test with destructive-command fixtures. |
| CZ-02 | **Observed:** `docs/reference.md` describes default Claude `Bash` allowance in ordinary run tool lists; restrictions and bypass mode vary by runner. | High | Separate read-only, writer, reviewer and release permissions. Enforce capabilities at the tool/process boundary where possible; do not assume uniform enforcement from YAML. |
| CZ-03 | **Observed strength:** `core/agent-env.ts` uses a curated child environment rather than inheriting all host secrets; opt-in `CEZ_AGENT_ENV_FULL=1` can relax it. | High regression risk | Preserve allowlist; regression-test that `AWS_*`, unrelated API keys, credentials and custom env are not passed by default. Prevent privilege escalation through user-provided workflow env. |
| CZ-04 | **Observed:** `AGENTS.md` documents background skill update checks, marketing/star count network traffic, optional phone relay, managers and scheduled work. | Privacy & performance | Ship a privacy-lean default profile that disables ancillary networking/auto-update/manager polling until explicitly opted in. Verify via outbound network capture. |
| CZ-05 | **Observed:** Cezar subagent dock parses `toolKind: task` and nested `parentItemId`; some provider child metadata are optional. | Functional fidelity | Unified live hierarchy with honest unknown status and correct distinction between native subagents, dispatched task workers, normal tools and skills. |
| CZ-06 | **Observed:** Cezar graphs have agent/check, fork/join and dispatch; GitHub draft PR/wait-CI nodes exist. | Product architecture | Use existing engine DAG; add a policy-verifier/guarded merge node or hook rather than another Go workflow scheduler. Respect existing merge APIs and tests. |
| CZ-07 | **Observed:** `AGENTS.md` records parent dispatch cap (four in flight), budget carving and a historical unmetered native-subagent example when dispatch disabled. | Token & task fan-out | Distinguish engine-dispatched costs from provider-owned subagent costs; cap fan-out and apply global provider/OS concurrency. Test for token/usage deltas per nested task and avoid claiming complete attribution. |
| CZ-08 | **Observed:** `packages/cezar/src/server/server.ts` currently exceeds 12k lines and `managers/engine.ts` exceeds 8k; source layout still has many route families and tests. | Maintainability risk, not automatically a defect | Keep fork patch set small; build only stable extensions. Prioritize contract parity, long-run tests and upstream rebase workflow. Do not rewrite giant files just to reduce their length. |
| CZ-09 | **Observed:** `core/usage-windows.ts` carefully represents provider limits; account windows are heterogeneous, some unspecified. | Data integrity | New unified source/freshness UI should preserve unknowns, not translate all quotas to one token count or misleading remaining percentages. |
| CZ-10 | **Observed:** Backend event transports differ (Codex app server, Claude stream JSON, OpenCode HTTP/SSE, Antigravity NDJSON, ACP agents). | Compatibility & runtime | Adapter contract must be capability-driven with official version probes, fixtures, protocol tests, fallback attached mode. |
| CZ-11 | **Observed:** Cezar has local server and web cockpit; contract documentation notes large `workflowDef` can bloat run records and provides slim indexes. | UI resource consumption | Go TUI loads slim run indexes, lazy-hydrates detail, streams SSE incrementally, bounds log history. Avoid full-project polling loops. |
| CZ-12 | **Observed:** Source includes a local GitHub PR merge API and tests. | Policy hardening | Reuse merge action but add a signed decision record and immutable SHA check, required check/review attestation, branch ruleset validation and safe fail-close. Do not claim merging doesn't exist. |
| CZ-13 | **Hypothesis:** No engine-wide first-class *negotiated semantic ownership* across different task worktrees comparable to AgentMash's file presence protocol was established in the source reviewed. | Main differentiation | Introduce local claims service, symbol/import conflict hints and bounded negotiation; verify against Cezar's existing worktree/dispatch constraints before modifying core. |
| CZ-14 | **Hypothesis:** The existing web UI may satisfy many users better than a new TUI; there is no evidence a TUI raises code quality by itself. | Product risk | Build a pilot and compare against unmodified Cezar on the same issues, quality gates and test harness. |

## C. AgentMash architecture as implemented

AgentMash focuses on human-and-agent awareness across shared repositories. Its CLI configures adapters/hooks for agent tools; hooks detect file modifications, emit repo-scoped events, offer advisories before edits where supported, and expose an MCP coordination API. A room's event log powers a dashboard and shared context. Its documented default service is `agentmash.dev`; `WIRE.md` also describes alternate server URLs and local addresses. AgentMash's philosophy is advisory and supports uneven hook capabilities across different agents.

**Specific source evidence:**
- `README.md` says collision advice does not lock edits, a slow/unavailable server fails open, `*.before-agentmash` backups may remain after logout, and the initial 500 characters of prompts may be sent to the room by default. https://github.com/agentmash-dev/agentmash-cli/blob/main/README.md
- `WIRE.md` itemizes network destinations, prompt snippets, paths, branch/commit metadata, optional diffs and credential-handling cases. https://github.com/agentmash-dev/agentmash-cli/blob/main/WIRE.md
- `PROTOCOL.md` specifies room membership and events, protocol versions, and HTTP endpoints. https://github.com/agentmash-dev/agentmash-cli/blob/main/PROTOCOL.md
- `docs/ADAPTERS.md` classifies which integrations have full, partial, MCP-only or commit-time edit visibility. https://github.com/agentmash-dev/agentmash-cli/blob/main/docs/ADAPTERS.md

## D. AgentMash gap register

| ID | Finding | Severity | MESH response / test |
|---|---|---|---|
| AM-01 | **Observed:** Default sign-in/coordination uses a remote room unless configured otherwise; the room receives prompt excerpts and activity metadata, with diff transfer opt-in. | Critical for this user's privacy requirement | Do **not** use AgentMash's remote room client. Reimplement the *concept* of an event room locally; ensure no agent messages go to an orchestrator vendor. |
| AM-02 | **Observed:** Collision advisories do not lock files; network failure leads to silence. | High for unattended merges | Local claim service survives UI restart. If it fails, stop writes/integration for tasks requiring ownership guarantees. Tolerate read-only exploration where appropriate. |
| AM-03 | **Observed:** Full pre/post edit coverage is limited to a subset of clients; others have partial/MCP-only or commit-time coverage. | High fidelity | Display observation capability per agent; no negative “no collisions” assertion when hooks cannot see edits. Augment with filesystem and Git checks. |
| AM-04 | **Observed:** Backup copies of edited files may remain alongside originals after uninstall; they can contain secrets. | High disk/privacy | Do not reproduce persistent plaintext `.before-agentmash` backups. Prefer hash/diff snapshot in encrypted/restricted local state with retention and cleanup. |
| AM-05 | **Observed:** Advisory triggers cover file edits and some language-aware import/export relationships. | Medium | Build AST/symbol-aware hints as optional plugins, never require a heavy local indexing/model service; start with path + Git diff + TypeScript/Python/Rust/Go dependency metadata where available. |
| AM-06 | **Inference:** A room-centric design optimized for human multiplayer does not provide the complete task scheduler, merge pipeline and provider recovery needed for solo autonomous development. | Architectural gap | Use Cezar as execution engine; make local coordination a sidecar, not the scheduler. |
| AM-07 | **Product risk:** Copying appearance too closely could confuse users and dilute MESH's identity. | Medium | Use shared interaction concepts; create distinct typography, layout tokens, navigational hierarchy and branding. Attribute source inspirations. |

## E. Prioritized patches and feature ownership

**P0 correctness and security:** CZ-01, CZ-02, CZ-03, CZ-04, CZ-05, CZ-10, CZ-12, AM-01, AM-02. Implement and test before any automatic merge rollout. **P1 performance and workflow:** CZ-07, CZ-09, CZ-11, CZ-13, AM-03, AM-04. **P2 enhancements:** CZ-08, CZ-14, AM-05, AM-06, AM-07.

Each issue needs an accountable owner, a baseline reproduction/test, a proof that MESH fixes it, and an upstream divergence impact review. If a serious upstream flaw is identified, consider contributing a focused upstream fix rather than accumulating a permanent fork delta.

## F. Auditing methodology for the next engineering pass

1. Pin both upstream commit hashes; collect dependency SBOM and license notices.
2. Trace every network-capable code path (telemetry, automatic skill updates, GitHub, agent auth, HTTP fetch, preview, phone relay, update checking); record default triggers and endpoints.
3. Run each adapter against an official installed CLI with fake harness process and limited real smoke tests; verify permissions, cancellation, resume, logs, token usage, child events.
4. Construct adversarial tests: prompt injection in GitHub issues, malicious repo scripts, symlink escape, secrets in env, command execution outside worktree, stale GitHub checks, race between approval and PR head update, two edits to same symbol, expired file lease, orchestrator process crash.
5. Profile idle and loaded CPU/RSS/disk I/O on the target Mac; characterize the Cezar engine before deciding to port any of it.
6. Capture network egress with tools such as Little Snitch/tcpdump during opt-in/opt-out variants; document the actual destinations. No “zero leakage” claim without this run.
7. Record reproducible issues, patches, tests and exact source lines. Avoid treating this document's hypotheses as already verified defects.
