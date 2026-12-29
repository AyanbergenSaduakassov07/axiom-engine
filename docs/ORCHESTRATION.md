# Orchestration: Cezar and AgentMash merged for building models (2026-12-29)

Owner instruction: merge both, fix both sets of weaknesses, target 2D and 3D modelling work.
"Merged" means one coordinator of ours with both sets of abilities. It is not a fork of both codebases:
AgentMash publishes only a client for its hosted room, and Cezar's server is a large TypeScript program
built around git and GitHub. From Cezar we vendor the runners, event format and fixtures. From AgentMash we
take the ideas of presence, claims and collision warnings. Nothing here is built yet.

## The one rule that makes it work
Every model change goes through our server. So a claim is enforced, not advised: no per-agent edit hooks,
no partial coverage, no fail-open. A claim the server cannot check refuses the write.

Limit: in attach mode the user's agent has its own shell. See "Trust" below.

## Parts
| Part | Job | Taken from | Stage |
|---|---|---|---|
| Runners | Start, stream, cancel Claude Code, Codex, ACP agents | Cezar `core/` (vendored) | 3 |
| Event log | One hash-chained feed: who, what, tokens or `unknown` | Cezar events, AgentMash room | 1 |
| Claims | Who may change which elements | AgentMash idea, rebuilt | 5 |
| Scheduler | Task graph, waits, restarts | Cezar workflow ideas on DBOS | 5 |
| Composer | Joins several agents' operations into one proposal | ours | 5 |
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

| ID | Weakness | Fix here | Test |
|---|---|---|---|
| CZ-01, 02 | Skips permissions; shell allowed by default | No Antigravity runner; no built-in tools | agent cannot run a shell command |
| CZ-03 | Secrets could reach the agent | Keep the curated child environment | planted secret never appears |
| CZ-04 | Background network calls | Vendor `core/` only | capture outbound traffic |
| CZ-05, 10 | Uneven agent events and protocols | `unknown` status, recorded fixtures, version probe | contract tests |
| CZ-07, 09 | Fan-out cost; quotas not comparable | Caps and budgets; never guess a quota | budget stop |
| CZ-08, 11 | Huge server, heavy run records | Do not take the server | n/a |
| CZ-12 | Approval not bound to exact content | Digest + base revision | altered digest refused |
| CZ-13 | No shared ownership of what is edited | Element claims | overlapping claims serialised |
| AM-01 | Prompts go to a hosted room | Local tables, no network | capture outbound traffic |
| AM-02 | Advisory, fails silent | Enforced, fails closed | claim store down: write refused |
| AM-03 | Sees only some agents' edits | All writes pass the server | each runner blocked without claim |
| AM-04 | Plaintext backups left behind | Immutable revisions with retention | no stray copies |
| AM-05 | File and import heuristics | Relations read from the IFC model | hosted door follows wall claim |
| AM-06 | No scheduler or recovery | DBOS durable steps | kill and restart mid-run |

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
| Run Claude Code | built (`server/app/runner.py`) | own, about 130 lines |
| Run Codex and others | Cezar `core/` runners, Agent Client Protocol | vendor or depend, stage 5 |
| Claims, presence, warnings | AgentMash idea | rebuilt, stage 5 |
| Durable runs and waiting for approval | DBOS | depend, stage 5 |
| Task graph view | React Flow | depend, stage 5 |
| Sessions shared across a team | HumanLayer ideas | ideas only |
| Board | Vibe Kanban ideas | ideas only |
| Roles, login | PyCasbin, Authlib, Keycloak | depend, stage 7 |

Nothing in this table beyond the first row has been installed or tested.
