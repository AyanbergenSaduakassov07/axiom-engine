# MESH 3.0 — Product Requirements Document

**Status:** Revised, founder-approved product specification; not a claim of completed implementation.  
**Date:** 20 December 2026  
**Working name:** MESH (verify trademark/package/binary name before public release).  
**Primary audience:** Solo developers managing one or many projects with heterogeneous AI coding agents.  
**Product:** Terminal-first, local-first autonomous coding-agent command center.  
**Lineage:** Cezar execution/workflow engine + AgentMash-inspired presence, file-collision awareness, and operator experience.  
**License strategy:** Respect Cezar and AgentMash MIT licenses and attribution; reuse code selectively, not another company's name or visual identity.

## 1. Executive summary

MESH transforms multiple independent coding agents into an observable, coordinated engineering workforce. The user works primarily inside a refined, iTerm2-inspired terminal interface; a narrow navigation rail and contextual sidebars expose agents, native subagents, task ownership, active commands, code changes, test verification, GitHub state, usage ceilings, and an immutable audit history. The user can work interactively or delegate an entire issue, receive a verified PR, and—where explicit policy allows—permit automatic merging.

MESH is **not** a new LLM, a hosted multi-agent service, or a desktop code editor. It is the application layer around existing official agent harnesses. AI inference takes place with the configured provider: OpenAI, Anthropic, Google, or an explicitly chosen model provider. MESH coordination stays local on the developer's computer; there is no mandatory third-party relay or analytics service.

**North-star metric:** correct, independently verified task completions per active developer-hour; quality and safety are hard gates. Secondary metrics include time from issue to verified PR, operator interventions, escaped defect rate, actual collisions, task retries, model usage, and coordination overhead.

## 2. Founder decisions and consequences

| Decision | Product consequence | Deliberate compromise |
|---|---|---|
| Solo-developer first | Single-device local control plane, no org accounts or shared cloud backend | Cross-device multiplayer deferred |
| Fully autonomous, including merging under policies | Durable workflow engine and policy-enforced GitHub delivery | Unprotected, unreviewed production merges remain disallowed by default |
| Terminal first, companion later | Bubble Tea v2 TUI is fully capable on its own; iTerm2 integration optional | No feature parity requirement for a desktop app at MVP |
| Maximum code quality | Independent checks, risk-adjusted reviewer selection, reproducible acceptance tests | Quota savings are subordinate to quality |
| Agents negotiate ownership | Local negotiation protocol with finite rounds and deterministic arbitration | No unbounded agent chat loops |
| All providers, optional paid APIs | Capability-tiered adapter contract, provider-aware billing/credentials | Full parity across all agents is not an MVP promise |

**Tension to acknowledge:** Full autonomy conflicts with guaranteed code correctness. MESH can automate a bounded, evidence-based decision to merge; it cannot guarantee absence of bugs. A policy must specify the expected residual risk.

## 3. Product principles

1. **Terminal is home.** Start with `mesh`; a real terminal and the navigation system share one screen. A user never needs the future desktop companion for task control, debugging, approval, or recovery.
2. **One authoritative scheduler.** Cezar remains authoritative for run lifecycle, queues, workflow execution, child dispatch and persistent run state. Do not create a second Go scheduler.
3. **Shared awareness, not shared mutable workspace.** Each write-capable task gets a separate Git worktree/branch; agents coordinate through bounded claims, manifests and review gates.
4. **Truthful observability.** Display provider-reported facts with provenance and freshness. Never fabricate remaining subscription tokens or subagent visibility unavailable from the adapter.
5. **One agent does the work, another verifies it when risk requires.** Repeated independent full implementations are an explicit high-cost option, not a default.
6. **No hosted coordination.** A local Unix socket or loopback API is the control plane; outside network use is restricted to selected model providers, GitHub/remotes, package registries and optional disclosed integrations.
7. **Never silently weaken safety.** An unsupported approval mechanism, missing CI result, stale merge-base or failed agent adapter produces a blocked state, not an implicit pass.
8. **Low-resource by default.** No local inference, no always-on frontier model supervisor, no browser/WebView in TUI mode; idle processes should do little work.

## 4. Target users and primary jobs

**Persona A — Solo power developer:** owns multiple software repositories, uses several subscriptions and free-tier agents, wants to scale output without losing architectural consistency. Frequently runs Go/Node/Python toolchains, works in terminal and GitHub, and wants quantified effort and usage.

**Persona B — Advanced beginner:** can describe a feature and follow a test/PR result, but does not know every agent flag. Needs plain-English labels, shortcuts with visible hints, clear status, and reversible operations.

**Primary jobs to be done:**
- Open project and immediately understand active work and blockers.
- Assign a request to a capable agent or invoke automatic routing.
- Inspect exactly which agent, dispatched worker, native subagent, tool call and file a task is touching, to the extent the underlying client reports it.
- Prevent two agents from planning incompatible changes without requiring each to read all other conversations.
- Continue work after a CLI crashes, the terminal closes, a provider hits quota, or GitHub reports a failed CI job.
- Review trust evidence: diff, tests, checks, reviewer findings, GitHub PR, release risk.
- Allow automatic push / PR / merge according to explicit policies; retain a kill switch.
- See subscription utilization, token traffic, cached-token share, provider-reported limits, reset windows and estimated paid-API spend without confusing these concepts.

## 5. Navigation and information architecture

**Primary navigation:** Overview, Workspace, Agents, Tasks, Activity, GitHub, Workflows, Usage, Analytics, Settings. A 10–14-cell-wide adaptive rail becomes an icon-only strip at modest terminal widths; inside the Workspace, the agent terminal always receives most width.

**Overview:** project selector, fleet health, active tasks, blockers, recent successes, GitHub sync, quota health, conflict warnings, release status, single natural-language task entry. Prioritize the three things requiring attention, not decorative charts.

**Workspace:** main terminal-like agent stream with tabs for multiple agents; task breadcrumbs; right context dock; slim bottom activity timeline; optional bottom subagent drawer. Support switching between normalized stream (readable, inspectable, searchable) and native session attachment when feasible. A CLI is not a simulated terminal: there must be an honest distinction between event-log rendering and an actual PTY.

**Agents:** live roster with provider, runner, model, account type, per-run task, last heartbeat, status, context use (when reported), native subagents, supported controls. An unavailable capability is marked “Not reported,” not zero.

**Tasks:** Kanban/table/tree, filters by project/owner/risk/status, dependency edges, per-task branch, conflict graph, attempts, verification receipt, PR URL and merge eligibility. Dispatch trees and native subagent trees are separate hierarchies linked to a common task.

**Activity:** event journal, tool invocation hierarchy, permission requests, agent messages, file claims, conflict negotiations, failover decisions and Git actions. Each item has timestamp, actor, source, confidence and affected artifact.

**GitHub:** dirty/clean branch, remote tracking, commits, push state, draft/open PR, latest head SHA, required checks, review status, merge queue/merge state, merged status; action buttons guarded by policy. Never treat a locally committed change as “pushed.”

**Workflows:** templates such as Fix Bug, Build Feature, Refactor, Review PR and Investigate; accessible graph/tree with clear preconditions and outcomes. The user can change routing, checks, failover and merge policy per project.

**Usage:** subscription window cards and reported source time; per-model token traffic; provider-reported vs inferred costs; API key account budgets; weekly aggregates; cache hit share and expensive idle calls. No universal “tokens remaining” across providers.

**Analytics:** completion, test pass rate, review defect density, interventions, time per stage, conflict-caused rework, agent success by task type, trend by project and provider. Distinguish meaningful outcomes from vanity metrics.

**Settings:** providers, OAuth/CLI health, API keys via OS Keychain where feasible, safety modes, allowed external integrations, local data retention, optional update checks, telemetry disabled, theme, keybindings and terminal preferences.

## 6. Experience model: terminal + application

**Entry points:** `mesh` opens the TUI; `mesh run "task"` queues work without a screen; `mesh agents`, `mesh tasks`, `mesh usage`, `mesh doctor`, and `mesh attach TASK_ID` are scriptable. `mesh --demo` uses only simulated local data.

**Focus rules:** Terminal input, global palette and navigation must never compete. `Ctrl+K` opens a universal command palette; `Esc` closes overlays; `Tab` moves between primary panes; `Alt+1..9` changes sections. Agent keystrokes pass through only when the terminal pane owns focus. The user must be able to copy logs without accidentally triggering actions.

**Two terminal modes:**
- **MESH Stream (default):** headless agent events normalized by the Cezar engine, shown with a terminal aesthetic: tool rows, collapsible reasoning metadata where appropriate, command output, diffs and subagent cards. No claim of a full PTY.
- **Native Attach (optional):** attach to tmux or open an iTerm2 split/window for an actual interactive CLI session, with a command/PTY bridge. Do not implement a custom xterm emulator in the MVP.

**Responsive terminal layouts:** compact <=90 columns; standard 91–135; expanded >=136. At compact widths there is one content pane and overlay side panels, not a squeezed six-column layout. Handle 80×24 screens, resize, alt-screen restoration, sensible colorless fallback, screen-reader-friendly alternative plain text, and remote SSH sessions.

**Desktop companion:** Deferred until the TUI is validated. If later needed, use Wails v3 and the OS WebView, **never** duplicate orchestration state or launch a WebView in TUI mode.

## 7. Supported agents: capability tiers

**Execution tier E3 — managed:** stable launch, stream events, interruption, continuation, structured tool operations, session recovery, usage when reported, explicit permissions. Release goal: Claude Code, Codex, Antigravity and OpenCode where protocol conformance tests pass.

**Execution tier E2 — supervised:** launch, stdout/events and completion detection, but limited mid-turn steering or attribution; supported through an explicit adapter and health checks. Candidates: OMP/Pi, Kimi, Copilot, Cursor, Junie, Gemini CLI and some ACP-based tools.

**Execution tier E1 — attached:** MESH can open and observe a shell/PTY; no promise of native task control. Candidates as implementations permit: Qwen Code, Goose, Aider, Kilo, Cline, Kiro, OpenHands and others.

**Observation tier O:** External terminal/IDE process has visible activity via optional local hooks but is not actively controlled by MESH. Hook or MCP support alone is **not** equivalent to robust execution support.

Adapter support and account eligibility are probed at runtime, never inferred solely from installed binary names. A free harness might still require paid model inference. Show **Harness / Model / Inference provider / Billing mode / Capability tier** separately.

## 8. Agent, dispatched worker and subagent visibility

**Definitions:**
- **Task:** business-level unit with goal, acceptance criteria and Git branch.
- **Run:** Cezar-controlled execution attempt, potentially involving workflow nodes.
- **Agent session:** one provider harness instance.
- **Dispatched child task:** Cezar child run with its own worktree, budget and lifecycle.
- **Native subagent:** provider-created subordinate unit reported within a parent agent stream, which may or may not expose a unique session ID or full telemetry.
- **Tool operation:** file read/write, shell execution, search, approval and other normalized event.

All views must use these types consistently. A child task is not a native subagent. A skill invocation is not a spawned agent. Nested native subagents may be visible only to a provider-specific depth; missing children should not be invented.

Each node shows role, model if available, assigned goal, current operation, location/worktree, status, started time, last observed time, token usage only when attributable, and error/blocked cause. Uncertain or stale activity is labeled “last observed.” An agent with a dead parent process cannot continue displaying “working” forever.

## 9. Local AgentMash-inspired coordination

**Capabilities:** presence, task/region ownership, file claims, dependency and symbol awareness, stale-context warnings, shared decisions, direct local messaging, bounded negotiation, conflict receipt, deterministic arbitration. MESH does not contact `agentmash.dev`.

**Claim scope:** repository UUID + base revision + file glob or symbol identifier + operation kind. Claims have an owner, task ID, purpose, priority, expiry and monotonic revision; all mutating claims are persisted locally. Git worktrees isolate working directories but do not prevent parallel agents making incompatible architectural changes.

**Claim process:** Agent declares intended targets; coordinator checks overlapping claims and affected exported APIs/dependencies; agent receives a short notice; if conflict, the two agents may exchange **at most two structured proposals**, each limited in size. Accepted outcomes: split ownership, sequence tasks, establish a shared interface contract, or escalate. If no agreement, a deterministic arbitrator queues one owner based on dependency, risk and original claim time; a human receives a concise notice if required. No indefinite model-to-model negotiation.

**Safety gates:** A claim is advisory for exploration but a conflicting write blocks integration/merge until ownership and tests are reconciled. Repo writes are verified by Git, not by model testimony. Expired/abandoned claims are reclaimed on process death plus grace period. Per-repository fairness avoids starvation.

## 10. Autonomy and GitHub delivery

**Four policy modes:** Observe; Assist (writes need approval); Autonomous PR (implement/test/push/open PR); Autonomous Merge (PR merge permitted only on explicitly allowlisted repositories/branches when all gates pass).

**Autonomous Merge gates, conjunctive:**
- Worktree and branch match a known project, user-authorized remote and target branch.
- Deterministic lint/typecheck/unit/integration checks or repository-specific required tests pass on the exact commit being merged.
- All configured GitHub branch protections/rulesets and required checks are satisfied; no bypass privileges may be used.
- Diff excludes restricted paths (secrets, production infrastructure, billing, auth, legal, migrations or other marked high-risk areas) unless separately authorized with stricter policy.
- No unresolved merge conflicts, pending ownership disputes, stale head SHA or unacknowledged blocker findings.
- A risk-appropriate independent agent review completes against the same head SHA; reviewer cannot directly waive policy.
- GitHub reports the PR mergeable or accepted into the configured merge queue; target repo and PR identity are rechecked immediately before invoking merge.
- The system records a machine-readable verification and merge decision receipt, and can stop on any new uncertainty.

**Default:** Autonomous PR; automatic merging disabled until explicitly enabled per repository. For enabled low-risk tasks, auto-merge may run without requiring approval each time. For high-risk tasks, policy requires human approval. The product supports autonomy but never promises that any feature, regardless of risk, will merge unattended.

**Backout:** Cancel or stop agent, prevent future auto-merges, revert PR/commit by new PR where possible, restore worktree snapshots; do not imply all GitHub merges are perfectly reversible.

## 11. Routing for maximum code quality

1. Run deterministic repo discovery (file tree, relevant configs, tests, Git history) once; cache the resulting scope facts by revision and share a concise artifact.
2. Select an architect only if scope is ambiguous or architecture changes are substantial. Otherwise assign directly to a capable implementer.
3. Permit parallel agents only for independent tasks with explicit interfaces, worktrees and completion criteria.
4. Allocate independent review to a different provider family when useful; for high-risk work, require more than one review and validate against tests.
5. Escalate based on observable failure or uncertainty (repeated red tests, unresolved planning conflict, permission limit, CI failure), not model marketing rank.
6. A deterministic policy engine makes all release/merge decisions. LLM opinions are evidence, never the authorization source.

**Routing policy:** provider model catalog, per-model strengths measured locally, adapter capability, task risk/complexity, quota freshness, spending cap, and success history. Default concurrency one per provider and maximum two write-capable agents until benchmarks justify more. Secondary/free-tier agents can do bounded, reviewable tasks but never gain stronger execution permissions simply because they are cheap.

## 12. Usage, quota and pricing truth model

**Data classes must never be collapsed:**
- `reported_subscription_window`: provider/CLI account utilization and reset, where legitimately exposed.
- `observed_tokens`: input/output/cached/reasoning counts for a specific run/turn where available.
- `api_estimated_cost`: token counts × documented API price, never represented as actual subscription debit.
- `actual_api_billed_cost`: only when confirmed from provider billing or a trusted receipt.
- `unknown`: no reliable data, no forecast disguised as an account fact.

A card displays provider name, billing account alias, source (`native CLI`, `rate-limit message`, `manual`, `API billing`), as-of time, window type, reported percent if known, reset estimate only when known, and status (`fresh`, `stale`, `unavailable`). Use reserved/used instead of invented token balances. A subscription's 5-hour window is separate from its weekly window. Google model-family windows and credits are not silently treated as equivalent to OpenAI or Anthropic tokens.

**Alerts:** provider exhausted, nearing observed limit, stale observation, spending budget exceeded, unexpectedly high cache misses, runaway loop, task with no completed verified output. Never scrape or copy provider login secrets from unrelated clients.

## 13. Git, GitHub and delivery UX

Every task has one explicit Git state: local uncommitted, committed, pushed, PR draft, PR open, checks pending, checks failed, checks green, review passed/failed, merge queued, merged, or closed/unmerged. Use actual repo/PR/commit identifiers to bind state. Provide a timeline with actor and exact SHA; if a provider cannot fetch GitHub data, show last known state and a retrieval error, not “merged.”

Git credentials are used through supported `gh` / Git integrations, scoped to the user's GitHub account. Auto-merge honors repository rulesets and merge queues. Do not bypass protections, force-push protected branches, or create fake check results.

## 14. Security and privacy

- Only local coordination processes and local storage; no mandatory MESH account, hosted relay, cloud sync, analytics, prompt collection or external vector DB.
- Local RPC uses an authenticated Unix-domain socket or a narrowly bound loopback endpoint with a real capability token and strict same-origin controls. Other local apps are not assumed trusted.
- Store API credentials in macOS Keychain (later platform vaults), not text config, task transcripts, command-line arguments, or SQLite event JSON. Provider CLI logins stay owned by provider clients.
- No arbitrary SDK/model endpoint is allowed by default; custom API base URLs require explicit user approval and visible provider/egress destination.
- Model calls go to their chosen model provider by design; Git pushes to the configured remote. Package downloads, update checks and user-enabled connectors are separately disclosed.
- Disable Cezar telemetry, automatic skill updates, phone relays, background managers and external integrations by default in MESH distribution until explicitly reviewed and consented. Verify environment and actual network behavior after installation.
- Keep worktree and repo isolation clear: Git worktrees are **not** OS security sandboxes. Permission bypass modes and unrestricted shell execution are blocked by default, or require a trusted-task capability and explicit setup. Where an adapter cannot guarantee enforcement, restrict autonomous actions rather than claim a nonexistent sandbox.
- Redact secret-like strings in logs; configurable retention and local purge. Encrypt optional sensitive logs at rest when supported; metadata audit receipts remain tamper-evident where possible.
- Protect against prompt injection in files/PRs by treating repository text, tool output and external issues as untrusted task data, not authorization instructions.

## 15. Resource budget and performance targets

**No model inference locally.** TUI renders a stream of compact events and only the currently open viewport. Local processes: Go `mesh` binary, optional small Go coordination daemon `meshd` for persistent claims/events, and existing Cezar Node service. The daemon is not a second scheduler. Cezar owns run execution while MESH owns auxiliary claims, local policy decisions and projection caches.

Targets to test on a representative Apple Silicon Mac—not claimed benchmarks:
- TUI first useful screen <1s on warm local service.
- TUI idle CPU <2% and typical standalone UI RSS <100 MiB.
- Go auxiliary coordination process typical RSS <100 MiB.
- Local-event-to-visible-update p95 <250ms when not overloaded.
- Stream updates coalesce; 10,000 events do not cause unbounded in-memory transcripts.
- No WebView/Chromium started in TUI mode; OS build/test agents excluded from client memory targets.
- Run Cezar baseline memory/CPU tests before imposing an overall RSS target; don't promise a sub-300MiB total if upstream cannot meet it.

## 16. User stories and acceptance

**S1:** On first run, detect installed CLIs without opening cloud logins; show connected, missing, unsupported and needs-sign-in separately.  
**S2:** Launch a task in an isolated worktree with chosen runner and model; see live events under 250ms p95 target.  
**S3:** Change project, inspect agent tree, return without losing place or stopping a background task.  
**S4:** When Claude spawns native subagents, display them as child nodes with last observed activity and no invented token attribution.  
**S5:** When a Cezar task dispatches another Cezar run, show the separate worktree, budget and dependency edge.  
**S6:** When two workers claim overlapping files, warn; negotiate within bounded rounds; mark both outcomes; block unsafe merge until reconciled.  
**S7:** A provider quota event parks or reroutes a task only according to explicit configured fallbacks and provider TOS.  
**S8:** Display available quota observations with source and freshness; show “unknown” when not available.  
**S9:** Show full exact GitHub delivery state and SHA, including checks and queue.  
**S10:** When auto-merge enabled for a safe task, perform checks, independent review, merge eligibility and merge queue or auto-merge without manual click.  
**S11:** When high-risk path changes, require explicit intervention by policy and explain why.  
**S12:** Shut down UI and reopen; running tasks, claims, audit receipts and provider sessions recover where harness protocols allow.  
**S13:** Disable outbound MESH vendor traffic; verify no orchestration event reaches AgentMash or Cezar's telemetry endpoint.  
**S14:** On an 80×24 terminal, navigate agents, tasks, logs, usage and approvals without hidden required actions.  
**S15:** Unknown/free-provider agent runs only within tested capability tier and clear billing identity.  
**S16:** User can reproduce an agent decision from preserved task input hash, model identity, relevant diff hash, test results, review results and merge policy version.

## 17. Out of scope initially

Cloud-hosted MESH accounts; real-time multi-human collaboration across different machines; a new LLM or local model; fully custom terminal emulator; automatic deployments to production; unlimited API providers; IDE plugins; a workflow marketplace; multi-device sync; complex enterprise RBAC; browser-based chat replacement; enterprise private-inference guarantees.

## 18. Release criteria and honest claims

Release only after three native providers and OpenCode pass repeatable adapter tests, no runaway unbounded loops appear in soak tests, GitHub merge policy has regression and adversarial tests, Cezar source provenance/licensing is correct, and the local-only networking promise has been verified by observing outbound connections.

**Marketing claims allowed:** “Local orchestration”; “Terminal-first”; “Works with supported native coding agents”; “Provider-reported usage, when available”; “Policy-driven PR and merge automation.”

**Claims prohibited until independently demonstrated:** “Any agent fully supported”; “Zero leak risk”; “X% fewer tokens”; “Guaranteed correct code”; “Unlimited quota”; “No external network traffic”; “Entire system written in Go.”

## 19. Source references used

- Cezar: https://github.com/open-mercato/cezar , https://github.com/open-mercato/cezar/blob/main/AGENT_PROTOCOL.md , https://github.com/open-mercato/cezar/blob/main/packages/cezar/src/workflows/graph.ts .
- AgentMash: https://github.com/agentmash-dev/agentmash-cli , https://github.com/agentmash-dev/agentmash-cli/blob/main/WIRE.md , https://github.com/agentmash-dev/agentmash-cli/blob/main/docs/ADAPTERS.md .
- Bubble Tea v2: https://github.com/charmbracelet/bubbletea .
- iTerm2 APIs: https://iterm2.com/features.html and https://iterm2.com/python-api/window.html .
- GitHub auto-merge and merge queues: https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/automatically-merging-a-pull-request and https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue .
