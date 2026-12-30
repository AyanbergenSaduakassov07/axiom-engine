# Orchestration

> **2026-12-30 (decisions 30, 34):** We fork Orca's source and build on it; Cezar and AgentMash are set aside and we write no orchestrator of our own. "Implemented today" and "Missing" still describe the pre-stage-3 code. In the target design below, orchestration (runners, scheduler, tasks, sandboxes, composer and claims) belongs to the Orca fork; the model store, checks, digest/approval gate and trust rules still apply to our server.

## Original design (2026-12-29)

Historical note (superseded by decisions 30 and 34): on 2026-12-29 the plan was to merge Cezar and
AgentMash ideas into one coordinator of ours. Neither was forked: AgentMash publishes only a client
for its hosted room, and Cezar's server is a large TypeScript program built around git and GitHub.
No Cezar or AgentMash code is in the repo. The current pre-stage-3 runners are our own (`server/app/`)
and are replaced by the Orca fork at stage 3; we write no orchestrator of our own.

The first three sections describe the code as of commit dfd1537 (46 server tests pass). Everything from
"The one rule" down is the target design.

## Implemented today
| Area | What works | Where (`server/app/`) |
|---|---|---|
| Agents | `claude -p`, `codex exec`, OpenAI-compatible API; attach mode for any MCP client | `providers.py:command`, `api_agent.py:run`, `main.py:connect` |
| Agent limits | Claude: our MCP tools only. Codex: read-only sandbox, shell off, can still read local files. API: our tools, 12 turns | `providers.py:command`, `api_agent.py:MAX_TURNS` |
| Child environment | Allow-listed variables | `runner.py:ENV`, `runner.py:AgentRun._launch` |
| One run at a time | A second start is refused (in-app runs only, not attached agents) | `runner.py:AgentRun._launch` |
| Plan | 2-10 tasks asked for, 1-10 accepted, validated; model and effort by complexity | `runner.py:plan_of`, `runner.py:AgentRun.run_task`, `providers.py:BY_COMPLEXITY` |
| Sequential swarm | The **browser** starts the next task when nothing awaits approval | `web/src/Harness.tsx` (auto effect), `main.py:agent_task` |
| Proposal and gate | Base revision, digest, stale refusal, repeat-safe approval, no agent approve tool | `store.py:Store.propose`, `store.py:Store.approve`, `mcp_server.py:create_server` |
| Model rules | Unknown fields refused; levels, hosts, opening overlap, outlines | `model.py:apply`, `model.py:_check` |
| Human token | Random per server start, kept in memory, needed on every `/api` call | `main.py:main`, `main.py:create_app` (`human`) |
| Norm check | On request (button or agent tool) or automatic (row below); draft rules; missing checker is `unavailable` | `checks.py:check`, `mcp_server.py:check_proposal`, `main.py:checks` |
| Stop | Own process group: TERM, KILL after 5 s; 15 min limit; token cap mid-run for API agents. Stops on server shutdown. Windows: agent process only | `runner.py:stop`, `runner.py:AgentRun._stop` |
| Task state | `queued, running, waiting, applied, rejected, failed` from the proposals of the task's run | `runner.py:AgentRun._status` |
| Auto norm check | With a building use set: new fails or errors go back once; `unavailable` is UNKNOWN | `runner.py:AgentRun._autocheck`, `checks.py:new_findings` |
| Resume | Claude chat follow-ups, also after a restart (session id and working folder are kept) | `runner.py:AgentRun._launch`, `runner.py:session_of` |
| Tokens | Totals per provider since app start; plan limits as the CLI reports them | `runner.py:AgentRun._count`, `providers.py:usage_of`, `quota.py` |
| Event log | Timed, hash-chained rows for proposed, stale, rebased, applied, rejected, undone, redone, run start and end, norm check; verified on read | `store.py:Store._event`, `Store.verify_events` |
| Swarm spending cap | Tasks started and tokens, checked before a task starts | `runner.py:AgentRun.run_task` |
| Plan editing | Queued tasks, with model and effort per task | `runner.py:AgentRun.edit_plan`, `POST /api/agent/plan/edit` |
| Restart | Chat lines, plan, totals and caps are kept, API key masked | `history.py` |
| Dependencies | A task starts only when the tasks it waits for are applied | `runner.py:_ordered`, `AgentRun._waits_for` |

## Missing
| Topic | Gap today |
|---|---|
| Parallel tasks, shared model | One approval marks **every** other waiting proposal `STALE` (`store.py:Store._advance`). A disjoint one can be rebased by hand (button on the stale card). No composer or claims |
| Resume | Swarm stops if the tab closes; Codex is `--ephemeral`. Claude and Codex report tokens only at the end, so only the time limit stops them mid-run |
| Token budget | Chat runs are uncapped; the cap stops a running task only for API agents |
| Audit trail | Rows cut off the end of the chain go unnoticed; MCP author is just `agent`; no `write_set`, approval or receipt tables |
| Team use | One token, one actor `human`, loopback only, SQLite. No members, roles or per-agent token scopes |

## Next tasks, ranked
Run tests with `cd server && uv run pytest <file>::<test>`. Only the tests of tasks marked built or partial exist.

### 1. Tie each proposal to its run; task state comes from the server
- Status 2026-12-29: built and tested.
- Files: `providers.py`, `mcp_server.py`, `runner.py`, `store.py`, `history.py`, `web/src/Harness.tsx`.
- Behaviour: each launch gets a `run_id`, passed as `AXIOM_RUN_ID` to the MCP process and stored on the proposal. Task state is `queued, running, waiting, applied, rejected, failed`, derived from that run's proposals. The plan survives restart. The UI advances only on `applied`.
- Test `tests/test_tasks.py::test_hand_edit_does_not_complete_a_task`: launch task 0 with a fake agent that proposes nothing, apply an unrelated edit, then a new `AgentRun` on the same folder reports task 0 `failed`.

### 2. Rebase a stale proposal when the changes are disjoint
- Status 2026-12-29: built; the server is tested, the button only type-checked and built. Any change to the levels also keeps a proposal stale.
- Files: `store.py`, `main.py`, `web/src/Card.tsx`.
- Behaviour: `POST /api/proposals/{id}/rebase` (human). If every element the proposal read or changed is the same at head as at its base, replay the operations. If the new diff and changed values match the old ones, create a new proposal with a new digest, still awaiting approval. Otherwise refuse and name the elements. Geometric clashes between disjoint walls are not detected.
- Test `tests/test_rebase.py::test_only_disjoint_proposals_rebase`: on walls w1, w2, propose a door in w1 and a window in w2; approve one, rebase and approve the other, both exist. Then move w1 and add a door to w1 from one base: after approving the move, rebasing the door raises `Refused`.

### 3. A stop that stops: cancel, time limit, budget
- Status 2026-12-29: built and tested on macOS (mid-run budget has no test).
- Files: `runner.py`, `history.py`.
- Behaviour: the agent runs in its own process group; cancel sends TERM, then KILL after 5 s. A run ends at a time limit, or when reported tokens pass the budget, chat included. Codex reports tokens only at turn end, so only the time limit stops it mid-turn. Keep the Claude session id and working folder, so a follow-up resumes after restart.
- Test `tests/test_stop.py::test_cancel_kills_an_agent_that_ignores_term`: fake agent ignores SIGTERM and starts a child; after `cancel()`, both process ids are gone within 10 s.

### 4. Automatic norm check with one retry
- Status 2026-12-29: built and tested with a checker stub; not run against Axiom BIM.
- Files: `runner.py`, `checks.py`, `store.py`, `web/src/Card.tsx`, `mcp_server.py` (fix `GUIDE`).
- Behaviour: when a building use is set, the server checks each new in-app proposal and the current head. Findings that are new (`rule`, element) with `fail` or `error` go back to the agent once; the first proposal is rejected by actor `check` only after a replacement exists. `unavailable` shows as `UNKNOWN`: no retry, never a pass. The result is stored with the proposal; approval stays with the human.
- Test `tests/test_autocheck.py::test_one_retry_then_human`: a checker stub that always fails leads to exactly two agent launches and one waiting proposal; an `unavailable` stub leads to one launch.

### 5. Complete the audit trail
- Status 2026-12-29: built. Event time, `stale`, `rebased`, run start/end and check events, `run_id`, `verify_events()`, the events route, migration. The person is always `human` (one token).
- Files: `store.py`, `runner.py`, `main.py`.
- Behaviour: events carry a UTC time inside the hash; new events for `stale`, run start and end (person, provider, model, tokens or `unknown`) and check results. `verify_events()` walks the chain; `GET /api/projects/{id}/events` lists it. Existing databases are migrated without rewriting old hashes.
- Test `tests/test_audit.py::test_edited_event_breaks_the_chain`: propose and approve, verify passes; change one `actor` with SQL, verify fails at that row.

### Later
6. **Dependencies** (needs 1). Status 2026-12-29: built; the server is tested, the plan list only linted, type-checked and built. `Task` has `id` and `depends_on`; a task may only wait for one listed before it, so unknown ids and cycles refuse the plan or the edit. A task cannot start until those are applied (undoing an applied change does not block it again). Retry also queues a rejected or failed task that a queued one waits for. Test `tests/test_tasks.py::test_blocked_task_does_not_start`.
7. **Parallel workers** (needs 1, 2, 3). At most 3 runs with separate scopes, then the composer makes one proposal. Stays off until it beats sequential on `evals/run.py`, which has two tasks today. Test `tests/test_compose.py::test_two_batches_make_one_proposal`.
8. **Team use** (needs 5). Members with their own tokens and roles; the actor is the member; optional two-person approval. Before any non-loopback access: login, HTTPS, Postgres. Test `tests/test_team.py::test_viewer_cannot_approve`.

## The one rule that makes it work
Every model change goes through our server. So a claim is enforced, not advised: no per-agent edit hooks,
no partial coverage, no fail-open. A claim the server cannot check refuses the write.

Limit: in attach mode the user's agent has its own shell. See "Trust" below.

## Parts
| Part | Job | Taken from | Stage |
|---|---|---|---|
| Runners | Start, stream, cancel agents in sandboxes | Orca fork (replaces pre-stage-3 `server/app/`) | 1, 3 |
| Event log | One hash-chained feed: who, what, tokens or `unknown` | Ours in server (model/proposal audit); Orca fork for agent runs | 1, 3 |
| Claims | Who may change which elements | Orca fork (server refuses conflicting/stale writes) | 3 |
| Scheduler | Task graph, waits, restarts | Orca fork (no own orchestrator, no DBOS) | 1, 3 |
| Composer | Joins several agents' operations into one proposal | Orca fork for coordination; server validates/merges into one proposal digest | 2, 3 |
| Checker | Schema, references, clashes, unintended changes, IDS rules | IfcOpenShell, ifctester | 1-2 |
| Gate | One human approval of one exact digest | ours | 1 |

## One run
1. Request. A single agent handles it unless it splits cleanly (by storey or discipline).
2. Planner lists tasks, each with a scope and dependencies.
3. Each worker claims its scope, then submits an operation batch: base revision, operations, read set, write set.
4. Composer applies all batches to **one** copy in dependency order and runs the checks.
5. A different agent with a read-only token reviews.
6. Human approves the combined result once.
7. Apply, write receipt, release claims.

Without the composer, approving one worker's proposal makes every other proposal on that base `STALE`.

## Rules
- Operations name new elements with a client `ref`, so another task can refer to a wall before it has an ID.
- Scope = project + storey + element IDs (+ discipline). A wall brings its doors, windows, joined walls and rooms. Unknown relation counts as overlap.
- Claims carry an epoch. A late write with an old epoch is refused. Dead process releases after a grace period.
- Overlap: at most two proposals between the agents, then queue one, or ask the human.
- Base moved (someone else approved): replay the operations if read and write sets are untouched, else redo the task. Either way, new digest and new approval.
- Caps: 1 planner, at most 3 workers, 1 apply at a time per model, a token and time budget per task.
- Parallel stays off for a task type until it beats one agent on the eval set.

## Trust
- Token scopes: `read` (planner, reviewer), `propose` (worker). No agent scope can approve.
- Launch mode: agent gets only our MCP tools.
- Attach mode: keep the approval secret in server memory and hand it only to the browser, and keep data outside the agent's working folder. This raises the bar but is not isolation on one machine. Real enforcement needs the team server.

## Weaknesses and fixes
IDs refer to `reference/CEZAR_AGENTMASH_ARCHITECTURE_AUDIT.md`. A row is fixed only when its test passes.

| ID | Weakness | Fix here | Test | Status |
|---|---|---|---|---|
| CZ-01, 02 | Skips permissions; shell allowed by default | No Antigravity runner; no built-in tools | agent cannot run a shell command | Built; only the command line is tested |
| CZ-03 | Secrets could reach the agent | Keep the curated child environment | planted secret never appears | Built; planted-secret test missing |
| CZ-04 | Background network calls | Set aside with Cezar (decision 30) | n/a | No Cezar code vendored |
| CZ-05, 10 | Uneven agent events and protocols | `unknown` status, recorded fixtures, version probe | contract tests | Partial: no version probe |
| CZ-07, 09 | Fan-out cost; quotas not comparable | Caps and budgets; never guess a quota | budget stop | Cap built, tested |
| CZ-08, 11 | Huge server, heavy run records | Do not take the server | n/a | Holds |
| CZ-12 | Approval not bound to exact content | Digest + base revision | altered digest refused | Fixed, tested |
| CZ-13 | No shared ownership of what is edited | Element claims | overlapping claims serialised | Not built |
| AM-01 | Prompts go to a hosted room | Local tables, no network | capture outbound traffic | Holds by design; traffic not captured |
| AM-02 | Advisory, fails silent | Enforced, fails closed | claim store down: write refused | Not built |
| AM-03 | Sees only some agents' edits | All writes pass the server | each runner blocked without claim | Writes pass the server; no claims |
| AM-04 | Plaintext backups left behind | Immutable revisions with retention | no stray copies | Revisions immutable; no retention |
| AM-05 | File and import heuristics | Relations read from the IFC model | hosted door follows wall claim | Hosts checked in the element document; no claims |
| AM-06 | No scheduler or recovery | DBOS durable steps | kill and restart mid-run | Not built |

## Shared environment
The shared environment is our server: one model history, claims, events and proposals that every agent and
person sees. It is not a modelling program. A desktop Revit document has one mutable state, so it gets one
writer and receives only approved operations.

## Modelling tools and free versions
| Option | Verdict |
|---|---|
| Autodesk education licence (free) | Learning and research only, no commercial use. Do not build or test a product for sale on it without Autodesk's written answer |
| Revit LT | No add-ins or API: cannot be a backend |
| AutoCAD LT | AutoLISP only (forum source, unconfirmed): limited bridge at best |
| APS cloud free tier | Stage 4 spike; check terms before serving customers |
| IfcOpenShell (LGPL), ThatOpen (MIT), ezdxf (MIT) | **Our free core** |
| ACadSharp (MIT, .NET) | DWG candidate, fits our C# side |
| BIMCraft (Apache-2.0) | Engine candidate, spike P0.5 |
| FreeCAD (LGPL), Bonsai (GPL) | Users may open our files in them; we do not embed them |

Sources: [Autodesk education](https://www.autodesk.com/education/edu-software/revit), [Revit LT add-ins](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-Installation/files/GUID-B51E757E-CEC1-48D8-B188-BF20EE19FC99.htm), [AutoCAD LT forum](https://forums.autodesk.com/t5/autocad-lt-forum/activex-or-other-script-and-or-programming-capabilities-in-acad/m-p/12005858). Checked by search summary 2026-12-29.

## 2D
Order: plan views generated from the 3D model (stage 2), DXF export (stage 4), PDF/DXF to model (stage 6),
free drafting operations (lines, dimensions, layers) after that and only if pilots ask.

## Studied projects and their status
Nothing on this list or in `REPOS.md` has been installed or run.

| Project | Status |
|---|---|
| bimwright/dwg-mcp | Compare with puran-water at stage 8 |
| ACadSharp | DWG spike, stage 4 |
| buildingSMART IDS, validate rules | Checker, stage 2 |
| ThatOpen engine_fragment | With the viewer, stage 1 |
| Speckle | Later interchange with other tools |
| Docling, Qwen3-VL | Title blocks and PDFs, stage 6 |
| structuralcodes | Out of scope: no engineering sign-off claims |
| floorplan2ifc | Research only |
| mixdog, rust-sdk, bubbletea | Dropped: we write no Rust or Go |
| xeokit | Dropped: AGPL |

## A whole engineering team
One shared server; each person runs their own agent on their own machine and plan.

| Role | Can |
|---|---|
| Lead | Everything, including members and norm packs |
| Modeller | Run agents, propose, comment |
| Checker | Approve or reject proposals in their discipline |
| Viewer | Look and export |

- Every agent acts for one named person. The log records person, agent, model and version.
- A project can require that the approver is not the person who asked (two-person check).
- Claims are visible to everyone: who is changing which level or elements now.
- Approvals wait in one review queue per discipline, with comments.
- Needs before a team uses it: login, per-member tokens with scopes, Postgres, HTTPS. None of this is built.

## Which tools supply what
| Need | Take from | Form |
|---|---|---|
| Run agents (Claude Code, Codex, others) | Orca fork (pre-stage-3 `server/app/runner.py`, `providers.py`, `api_agent.py` removed at stage 3) | fork, stage 1, 3 |
| Claims, presence, warnings | Orca fork | fork, stage 3 |
| Durable runs and waiting for approval | Orca fork (no DBOS) | fork, stage 1, 3 |
| Task graph view | React Flow | depend, stage 5 |
| Sessions shared across a team | HumanLayer ideas | ideas only |
| Board | Vibe Kanban ideas | ideas only |
| Roles, login | PyCasbin, Authlib, Keycloak | depend, stage 7 |

Nothing in this table below the first row has been installed or tested.
