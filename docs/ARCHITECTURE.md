# Architecture

```
web/ (React, assistant-ui, ThatOpen viewer)
        | HTTP + SSE
server/ (Python, FastAPI): projects, revisions, proposals, approvals, events
        |-- mcp/ (FastMCP)  <---- user's own agent (attach mode)
        |-- engine/ (ifcopenshell.api; ifcdiff, ifctester)
        |-- runner/ (Node sidecar, vendored Cezar runners) -> claude, codex, ACP agents (launch mode)
        |-- backends: ifc (local) | revit-cloud (APS) | revit-live | autocad-live
SQLite + files (local). Postgres + object storage when team stage starts.
```

## Core loop
1. Agent calls `propose_change` with a list of typed operations and the base revision.
2. Server validates, applies them to a **copy** of the IFC, runs checks, computes the diff (`ifcdiff`).
3. Proposal is stored with digest = hash(base revision, operations, diff).
4. Human views it and approves that digest. The agent has no tool for this.
5. Server makes the copy the next revision, if the base is still current, and writes a receipt.

An IFC copy per proposal is our "branch". No git worktrees for models.

## Operations (typed, one schema each)
`level.create`, `wall.create|move|delete`, `slab.create`, `opening.create`, `door.create`, `window.create`, `space.create`, `roof.create`, `stair.create`, `column.create`, `property.set`. Lengths in metres, explicit. Unknown operation or field is rejected. A new element carries a client `ref` that later operations may use.

The same JSON drives every backend. Revit gets it through our C# command library; we do not rely on IFC import into Revit.

## MCP tools
`project_info`, `model_query`, `propose_change`, `proposal_status`, `export`. Read-only tokens do not see `propose_change`.

## Proposal states
`DRAFT -> CHECKED -> AWAITING_APPROVAL -> APPLIED -> VERIFIED` or `REJECTED | STALE | FAILED | UNCERTAIN`. One vocabulary everywhere. `UNCERTAIN` (a remote job timed out) is reconciled by ID, never blindly retried.

## Tables
`project`, `revision(sha256, parent)`, `proposal(base_revision, operations, digest, state, author, run_id, read_set, write_set)`, `approval(digest, user)`, `receipt`, `event(sequence, actor, hash_prev)`, `token(scope)`. Later: `task`, `claim(scope, owner, epoch)`, `member`.

## Launch mode
The sidecar starts the user's installed CLI with only Axiom's MCP server (`--tools ""`, `--strict-mcp-config` for Claude), normalises events, and reports `unknown` where a provider exposes nothing. Curated child environment (no inherited secrets).

## Multi-agent (stage 5)
Full design: [ORCHESTRATION.md](ORCHESTRATION.md). Several workers feed one combined proposal.

Planner creates tasks with a scope (storey, discipline). A claim is taken before writing; overlapping claims queue. Workers run in parallel only on separate scopes. A different agent reviews. Durable steps and "wait for approval" use DBOS. At most two negotiation rounds, then a human decides.

## Backends
| Backend | Notes |
|---|---|
| ifc | Interactive, source of truth for stages 1-7 |
| revit-cloud | APS Automation: headless batch, `Document` API only, no UI. Shared C# library over `Document` in an `IExternalDBApplication` |
| revit-live | Same library, desktop host; bimwright/rvt-mcp bridge ideas; needs its own change counter (`DocumentChanged`) as revision |
| autocad-live | puran-water/autocad-mcp; `dwg`/code tools removed |
