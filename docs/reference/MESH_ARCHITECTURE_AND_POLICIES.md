# MESH 3.0 — System architecture, protocols and autonomy policies

**Status:** Proposed, to be validated against a pinned upstream Cezar commit and live provider SDK/CLI protocols. This specification intentionally separates upstream behavior from new MESH components.

## 1. Process topology and boundaries

```text
 macOS shell, iTerm2, Ghostty, WezTerm, VS Code terminal, SSH
                     |
         mesh (Go binary, Bubble Tea v2)
          |          |             |
       TUI views   commands     native attach (tmux/iTerm2)
          |          |             |
          +---- local IPC client --+
                     |
         meshd (Go, optional local process)
         - Unix-domain socket / peer credential check
         - local claims, negotiation arbitration
         - usage read model + notifications
         - policy evaluation and audit receipts
         - no AI inference, no task execution scheduler
                     |
           Cezar local API / SSE
       Node/TypeScript authoritative engine
       - workspace, task state, workflows, queue
       - run sessions, retries, dispatch, worktrees
       - normalization, managed agent harnesses
       - GitHub checks and PR/merge operations
              |         |        |          |
          Codex      Claude   Antigravity  OpenCode...
              |         |        |          |
           OpenAI  Anthropic   Google      selected model provider

  Git remote / GitHub: only requested version-control operations
  Optional model API endpoints: user-approved, explicit destination
  No hosted MESH or AgentMash orchestration backend in the data path
```

**Rationale:** UI must be possible without having a continuously running Go service for simple local inspection, but `meshd` is needed to hold claims, arbitration, and policy authorizations while the terminal is closed. It runs locally, optionally as a launchd user service, and should have no artificial idle heartbeat to an LLM. Cezar alone schedules tasks. Running the GO TUI and its companion does not create a new producer of Cezar runs without explicit task action.

**Alternative if memory exceeds budget:** Add the coordination features directly to Cezar and eliminate `meshd` rather than maintain two competing stores. Measure with prototypes before shipping the daemon as a hard requirement.

## 2. Source of truth

| Entity | Authority | MESH cache |
|---|---|---|
| Projects and task runs | Cezar run/workspace store | Read-only index/projections |
| Workflow execution, worker lifecycle | Cezar | Summaries and event cursor |
| Native subagent tool tree | Normalized Cezar UI event stream | Indexed projections with freshness |
| File/symbol ownership claims | Local MESH coordinator | SQLite transactional store |
| Negotiation and policy decisions | Local MESH coordinator | Durable append-only records |
| Git commits, refs, PR checks | Git and GitHub | Expiring snapshot by repo/ref/SHA |
| Provider subscription quota window | Provider/native CLI observation | Observation with source and timestamp, never authoritative beyond its validity |
| Paid API expenditure | Provider billing data if available | Estimated vs actual clearly labeled |

**Invariant:** Never infer a successful GitHub push, merge or acceptance test solely from an agent statement. A task changing state in Cezar is not evidence that GitHub accepted the merge.

## 3. Adapter interface

Each backend adapter must expose a versioned capability manifest. It must support *at least* detection and a truthful disconnected state to appear in the registry. Full control is not implied.

```json
{
  "adapter_id": "provider/harness",
  "transport": "stream-json|app-server|acp|rpc|http-sse|pty|hooks",
  "launch": true,
  "attach": true,
  "stream_tools": true,
  "interrupt": true,
  "resume_session": false,
  "send_mid_turn": false,
  "file_operations": "observed|inferred|unavailable",
  "native_subagents": "nested|flat|unavailable",
  "tokens": "reported|estimated|unavailable",
  "subscription_windows": "reported|unavailable",
  "permission_policy": "enforced|partially_enforced|unknown",
  "evidence": "conformance test identifier + CLI version"
}
```

A failed capability test disables the feature, not the whole app. A CLI installed but not authenticated is “Needs sign-in”; a provider model requiring paid API is “Requires API key/credits.” Do not label a free client as unlimited free inference.

**P0 adapters:** Codex app-server, Claude stream JSON, Antigravity `agy`, OpenCode HTTP/SSE. **P1:** Pi/OMP, Cursor, Copilot, Kimi, Junie, Gemini/ACP. **P2:** Qwen, Goose, Kilo, Aider, Kiro, Cline, OpenHands, other known transports. “Native subagents” depends on provider event support rather than product marketing.

## 4. Normalized MESH event model

```json
{
  "schema": 1,
  "event_id": "01...ULID",
  "timestamp": "2026-12-20T11:00:00Z",
  "project_id": "local-repo-uuid",
  "task_id": "cezar-run-id",
  "session_id": "session-id-if-known",
  "parent_session_id": null,
  "subagent_id": null,
  "actor_kind": "agent|native_subagent|dispatched_task|tool|human|policy",
  "provider": "openai|anthropic|google|other",
  "harness": "codex|claude|agy|opencode|other",
  "event_type": "started|heartbeat|tool.started|tool.completed|claimed|conflict|reviewed|verified|pushed|merged",
  "source": "native-cli|cezar|git|github|mesh-coordination",
  "confidence": "reported|verified|inferred|unknown",
  "payload": { "redacted": true },
  "cursor": "sse-replay-cursor"
}
```

Do not rewrite Cezar's authoritative events. Project/adapt events to this schema, retaining source event IDs and parentage. Idempotency key = producer ID + event ID/sequence; interrupted SSE resumes from the last known cursor where supported; duplicates are ignored. The local store has a bounded retention policy and redacts credential strings.

**Agent tree:** A Cezar dispatched child task has its own task/run and worktree; a native subagent is a nested event group within a parent provider session. If a provider reports no native subagents, UI shows “Not exposed by this harness,” never `0` as a verified observation. Tool invocations and skills are separate types.

## 5. Local ownership and negotiated conflict resolution

### 5.1 Claims

`Claim { claim_id, repo_id, base_sha, task_id, owner_session_id, scope_kind=file|glob|symbol|api, scope_value, intent=read|edit|delete|rename, priority, expiry, revision, justification }`.

File claims are not exclusive filesystem locks across independent worktrees: they are **planning and integration leases**, providing a coordination protocol. Use SQLite transactions to atomically acquire/renew/expire. A task that loses its claim must receive a stop-or-replan instruction; any changes committed meanwhile are reconciled at the Git gate.

### 5.2 Negotiation finite-state machine

```text
proposed → uncontested → leased → editing → complete → released
        ↘ overlapping → advise → negotiate (max 2 exchanges)
                                   ├─ split ownership → two leases
                                   ├─ sequence tasks → one queued
                                   ├─ agree interface → common contract + new leases
                                   └─ deadlock / timeout → deterministic arbiter
```

**Negotiation message schema:** `owner/task`, `desired_scope`, `reason`, `dependency`, `proposed_resolution`, `accepted_resolution`, `deadline`; 1–2 KB payload cap; max two model-assisted round trips; read-only understanding first; no automatic group chat to unlimited context. Use deterministic arbitration by dependency priority, risk, earliest confirmed lease and critical-path status. Never let one agent waive another agent's merge conflict without evidence.

### 5.3 Collision detection layers

1. **Intent collision:** proposed claim scopes overlap in files or symbols.
2. **Observed collision:** hooks, Cezar tool events, filesystem watchers or Git diffs show the same target being modified.
3. **Semantic collision:** import/export, public API or schema signature changed in one branch that another depends upon. Supported languages via cheap static parsing; otherwise mark uncertain.
4. **Integration collision:** `git merge-tree`/merge-base/cherry-pick dry run shows conflicts or the combined work fails CI/tests.

Level 1 prompts coordination; levels 2–3 require review; level 4 blocks merge unless resolved and revalidated. Never claim collision prevention from incomplete hooks alone.

## 6. Automatic delivery policy engine

**Rule:** A human-configured policy and verified evidence determine authorization. No agent can use natural-language instructions, tool output or a review summary to grant itself permission.

### Modes and decisions

| Mode | Writes | Push | PR | Merge |
|---|---|---|---|---|
| observe | no | no | no | no |
| assist | on approval | on approval | on approval | no |
| autonomous-pr (default) | approved restricted scope | yes | draft/open | no |
| autonomous-merge | restricted scope | yes | yes | only after deterministic gates |

**Illustrative policy configuration, NOT executable until the engine implements it:**

```yaml
schema: mesh-policy/v1
project: local-project-id
mode: autonomous-merge
repos:
  allow_remotes:
    - github.com/your-org/your-repo
  target_branches:
    - main
allowed_change_paths:
  - 'src/**'
  - 'tests/**'
blocked_change_paths:
  - '.github/workflows/**'
  - '**/.env*'
  - 'infra/production/**'
  - 'migrations/**'
  - 'auth/**'
merge:
  mechanism: github-merge-queue-or-auto-merge
  must_preserve_branch_protection: true
  require_exact_head_sha: true
  require_clean_claims: true
  require_required_ci: true
  minimum_independent_reviewers: 1
  require_high_risk_human_approval: true
  max_changed_files: 20
  max_changed_lines: 600
  allow_force_push: false
  allow_merge_if_ci_unknown: false
  allow_merge_if_provider_unavailable: false
runtime:
  max_write_agents: 2
  max_unattended_minutes: 90
  max_task_retries: 2
  network_egress: provider_and_git_only_where_supported
  require_explicit_bypass_approval: true
budget:
  api_usd_hard_cap: 5.00
  subscription_rate_limit_policy: pause_or_approved_fallback
```

Do not use change-size alone to call a task safe. Tests and security-sensitive file categories dominate. For private repos or accounts where branch protections are unavailable, enforce gates locally and disable automated merges unless an equivalent trustworthy merge policy exists.

### Verified decision receipt

```json
{
  "policy_revision": "sha256-of-policy",
  "task_id": "run-id",
  "repo": "owner/repository",
  "pr_number": 42,
  "head_sha": "exact-tested-head",
  "base_sha": "reviewed-base",
  "test_receipts": [{ "job": "ci/unit", "result": "success", "commit": "exact-tested-head" }],
  "review_receipts": [{ "reviewer": "independent-model-family", "result": "no_blockers", "commit": "exact-tested-head" }],
  "claims": "no_unresolved_conflict",
  "decision": "approved_for_auto_merge",
  "issued_at": "2026-12-20T11:00:00Z"
}
```

Receipt does not itself merge. Immediately before merge, fetch fresh GitHub PR state, verified checks, branch protection/ruleset disposition, head/base SHA and merge queue status. Abort on any change. Use GitHub's native merge queue/auto-merge where configured; never bypass checks or protected branches. No direct push to protected `main` in autonomous mode.

## 7. Context and quality engine

**Task packet:** goal, acceptance tests, target paths, interface contract, explicit non-goals, discovered architecture notes, max patch scope, worktree SHA, selected model/harness, and prior failure evidence. Workers should not receive entire parallel-agent transcripts. A local artifact file stores reusable architecture facts; cache by repo + revision + tool versions; invalidate on dependency changes.

**Quality gates:** syntax/lint/typecheck/test, contract tests, integration tests where available, static secret scan, migration/infra warning, isolated adversarial review of diff, CI at exact tested SHA, GitHub protection. Multiple LLM reviewers only on high-risk/ambiguous tasks; deterministic tests usually offer more reliable confidence per unit cost than redundant prose reviews.

**Risk adaptation:** defects discovered after merge feed an evaluation set. Use held-out issues and standardized test harness to determine whether a new model routing policy actually improves quality; reject routing heuristics that lower success or increase regressions.

## 8. Quota and cost interface

```json
{
  "provider": "anthropic",
  "account_alias": "personal-pro",
  "billing_mode": "subscription|api|free-tier|unknown",
  "measurement": "provider_reported|locally_observed|estimated|unknown",
  "window": "five_hour|weekly|monthly|model_specific|other",
  "used_ratio": 0.62,
  "reset_at": null,
  "source": "claude_cli_rate_limit_event",
  "observed_at": "2026-12-20T11:00:00Z",
  "freshness": "fresh|stale|unavailable"
}
```

This is an **example record**, not a statement about anyone's balance. `used_ratio` must be omitted if the provider does not report it. For Anthropic and Codex, reuse Cezar's existing normalized usage observations; for Google and other APIs, implement adapters only against accessible documented signals or user-approved official billing data. Never scrape private credentials or claim the `credits left` number is verified if it is only an API-equivalent cost proxy.

Track tokens by turn/model/cache where reported; attach parent/child attribution only when event IDs support it. UI must separate actual API invoice, potential API-equivalent cost, and subscription utilization. Unavailable credit means “unknown”, not `0`.

## 9. Local privacy and containment

- `meshd` Unix socket owner-only: permissions 0600 / directory 0700, peer checks where available. Loopback fallback uses per-user capability token and origin validation.
- Do not introduce remote MESH coordinator, optional analytics default, AgentMash hosted room, or dependency telemetry when disabled.
- Disable Cezar ancillary network features by default: `CEZ_TELEMETRY=0`, `DO_NOT_TRACK=1`, `CEZ_SKILLS_AUTO_UPDATE=0`, plus review of star-count, phone-relay, managers and integrations. Exact flags must be verified against pinned upstream version.
- Credentials: native agent CLI sign-ins, OS Keychain for optional API keys, explicit custom provider URL allowlist, no secret environment broad inheritance.
- Avoid startup scripts from untrusted projects; untrusted repo text must not be promoted to approval or policy authority.
- Git worktrees ≠ sandbox. For providers lacking enforceable OS/tool permissions, disallow unattended dangerous actions until isolation or extra human authorization is configured.
- All inbound remote material (GitHub issue body, PR comment, README, workflow skill, tool output) is untrusted. Reject hidden policy overrides and unexpected network destinations.
- Disable automatic push/merge when the local broker loses verified lease state or required controls; read-only operation can continue.

## 10. GitHub and local file system events

GitHub fetches should use repo owner/name + branch/PR head SHA and have short cache TTL during active merges. Store `pushed_sha`, `pr_head_sha`, `checks_sha`, `merged_sha`, and updated time distinctly. The UI should not represent local commit as remote push. A failed CI run is not 'quality passing' even if a separate reviewer approves.

Track file reads/edits through native tool events and optional, user-consented local hooks. If a hook cannot report the relevant operation, mark the claim as “best-effort” until validated by the Git diff. Do not let an absent hook event establish that no file was modified.

## 11. Packaging and updates

- Single `mesh` Go binary with subcommands `tui`, `run`, `doctor`, `attach`, `usage`, `daemon`, `policy`, `git`.
- Initial installer checks Cezar version and Node 20+; prompts to install or attach a supported version; does not secretly install/update runtime libraries.
- Pin Cezar source revision and maintain a small upstream patch directory. Rebase regularly; run compatibility regression tests on every update.
- Optional future `meshdesk` Wails v3 app uses same local API and policy. No second scheduler and no extra cloud services.

## 12. Source material

- https://github.com/open-mercato/cezar/blob/main/AGENT_PROTOCOL.md
- https://github.com/open-mercato/cezar/blob/main/packages/cezar/src/workflows/graph.ts
- https://github.com/open-mercato/cezar/blob/main/packages/cezar/src/core/ui-events.ts
- https://github.com/open-mercato/cezar/blob/main/packages/cezar/src/core/usage-windows.ts
- https://github.com/agentmash-dev/agentmash-cli/blob/main/WIRE.md
- https://github.com/agentmash-dev/agentmash-cli/blob/main/docs/ADAPTERS.md
- https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/automatically-merging-a-pull-request
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue
