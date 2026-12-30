# Decisions

On 2026-12-29 the owner asked the agent to finalize the stack and open decisions.

| # | Decision | Why |
|---|---|---|
| 1 | Axiom Studio is one brand over three separate products and repos | Owner |
| 2 | Axiom Agents repo sits beside Axiom BIM | Separate products; Axiom BIM's remote is public |
| 3 | Users plug in their own agents | Owner |
| 4 | Reuse open source for every module | Owner |
| 5 | **Stack:** Python 3.12 (server, engine), TypeScript/React (web, runner sidecar), C# (Autodesk add-ins only), SQLite then Postgres. We write no Rust or Go | IFC libraries are Python, Cezar's runners are TypeScript, Autodesk requires .NET. A third language slows one builder; agent runs are limited by model calls, not server speed. Rust enters only as reused binaries (Tauri, maybe BIMCraft) |
| 6 | Licence-free workspace first, then cloud Revit, then live Revit/AutoCAD | No Windows or licence today |
| 7 | One proposal loop, typed operations, no code tools | Safety |
| 8 | Vendor Cezar's runners into a Node sidecar | Reuse without its git-coding model |
| 9 | Never the Agent SDK with subscription login | Anthropic terms |
| 10 | Pascal editor is not the core | Lossy IFC |
| 11 | Engine choice (IfcOpenShell or BIMCraft) is decided by spike P0.5 | BIMCraft covers roofs, stairs and agent control but is very new |
| 12 | No open-source tool replaces Revit/AutoCAD for delivery (`ALTERNATIVES.md`) | Maturity, families, file formats |
| 13 | Cezar and AgentMash are merged as one coordinator of ours, not as two forks (`ORCHESTRATION.md`) | Owner asked for the merge; agent chose the form |
| 14 | Parallel workers produce one combined proposal and one approval | Separate proposals on one base make each other stale |
| 15 | Proposals record author, run, read and write sets from stage 1 | Avoids a rewrite at stage 5 |
| 16 | The free core is IfcOpenShell, ThatOpen and ezdxf; free Autodesk editions are not a product base | Licence and API limits |
| 17 | A revision is a typed element document; IFC is generated from it with stable GlobalIds | Exact diffs, simple composing and claims, one source for Revit. Cost: existing IFC files cannot be edited yet |
| 18 | Engine spike P0.5 is deferred; IfcOpenShell is used now | Operations do not depend on the engine; BIMCraft needs a review of its build scripts first |
| 19 | First viewer is a 2D plan; 3D (ThatOpen) is next | Smallest view that makes approval meaningful |
| 20 | No `ifcdiff` or DBOS until needed: the document diff and SQLite transactions cover stage 1 | Less code and fewer dependencies |
| 21 | The in-app agent is our own small runner around the unmodified `claude -p`; Cezar's runners come with Codex | Stage 3 needed about 130 lines, not a Node sidecar |
| 22 | UI: Axiom BIM theme, Revit/AutoCAD/Blender conventions, own three.js view | Owner asked for a familiar modelling platform |
| 23 | Keep our own core; Bonsai and FreeCAD open our IFC; no GPL code in this repo | Research 2026-12-29; proposed, owner can reverse |
| 24 | Norms come from versioned project packs with cited clauses and code checks, reusing Axiom BIM | A model's memory is not evidence |
| 25 | Norm checks call the sibling Axiom BIM checkout in a subprocess instead of copying its rules | One source of norms; missing checker reports unavailable, never a pass |
| 26 | Providers: Claude Code, Codex (read-only sandbox), any OpenAI-compatible API, and attach mode for other MCP clients. Antigravity is attach-only | `agy` has no per-run way to limit tools |
| 27 | The swarm plans first, then runs tasks one at a time, each approved before the next; model chosen by task complexity | Proposals are bound to a base revision, so parallel tasks would go stale |
| 28 | Hand drawing applies immediately through the same validation and log as proposals | The human is the approver |
| 29 | 2026-12-30: the product is an agentic modelling layer beside Revit and AutoCAD, not a replacement (`VISION.md`) | Owner |
| 30 | Orca is the agent orchestration engine; Cezar and AgentMash are set aside. Supersedes 8, 13 and 21; replaces how 27 is carried out once stage 3 lands | Owner. Orca is MIT and already runs agents, tasks and worktrees |
| 31 | Start with installed Orca plus our plugin, MCP server and skills, not a fork; the stage 1 spike decides | A fork means maintaining a large app that changes almost daily. Agent's recommendation |
| 32 | The model store and approval stay outside the agents' sandbox | Orca agents get shell access by default and could write the database |
| 33 | A project starts as 2D, 3D or both over one element document; our editor stays | Owner asked for the choice; one document keeps one approval path |
| 34 | 2026-12-30: fork Orca's source and build the product on it, connected to AutoCAD and Revit; write no orchestrator of our own. Supersedes 31 | Owner uses Orca and wants its behaviour unchanged. Accepted cost: merging upstream releases |
| 35 | 2026-12-30: the fork is published as public `axiom-agents` (one snapshot commit of Orca v1.4.327); this repo is `axiom-engine` and is copied into the fork's `axiom/engine`. The Claude Agent SDK is removed from the fork; Claude runs as a terminal agent | Owner. Full upstream history was too large to push; the SDK is proprietary |

Decisions 17-20 were made by the agent while building (2026-12-29); the owner can reverse them.

Supersedes the old spec's Rust core (`reference/spec-v1`).
