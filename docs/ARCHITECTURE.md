# Architecture

## Target (decisions 29-34, not built)
```
Our fork of Orca (agents, tasks, sandboxes, CAD/BIM view, skills)
        | MCP: read and propose only
Axiom server, outside the agents' sandbox: model, checks, norms, approval, revisions, export
        | human approval only
IFC, DXF today -> DWG, RVT, live AutoCAD and Revit later
```
The diagram below is what is built today. `runner.py`, `providers.py`, `quota.py` and the agent panel are replaced by Orca at stage 3.

```
web/ (React, TypeScript, three.js): project browser, 3D and plan views, properties, approval, agent console
        | HTTP + human token
server/app (Python): main.py (API), store.py (revisions, proposals, events, SQLite),
        model.py (typed elements and operations), ifc.py (IFC generation),
        runner.py (in-app `claude -p`, only Axiom's tools)
        ^
server/app/mcp_server.py (stdio) <---- user's own agent
Later: runner/ (Cezar runners), coordinator (ORCHESTRATION.md), revit-cloud, revit-live, autocad-live
```

## Core loop
1. Agent calls `propose_change` with a base revision and typed operations.
2. Server applies them to a copy of the element document, checks the whole document, generates IFC and validates its schema.
3. Proposal stores operations, result, diff and digest.
4. Human reviews and approves that digest in the browser. The agent has no tool for this.
5. One transaction creates the next revision if the base is still current.

The element document is the source of truth. IFC is an output (decision 17).

## Operations (typed, one schema each)
Built: `level.create`, `wall.create|move`, `door.create`, `window.create`, `space.create`, `slab.create`, `roof.create`, `property.set`, `element.delete`. Also built since: columns, beams, stairs, axis grid, openings, wall types, move, copy, rotate, mirror, offset and trim operations (`model.py`). Lengths in metres, explicit. Unknown operation or field is rejected. A new element carries a client `ref` that later operations may use.

The same JSON drives every backend. Revit gets it through our C# command library; we do not rely on IFC import into Revit.

## MCP tools
Built: `list_projects`, `model_query`, `propose_change`, `proposal_status`. Export is done by the human in the app. Read-only agent roles come with stage 5.

## Proposal states
Built: `AWAITING_APPROVAL -> APPLIED` or `REJECTED | STALE`. Remote backends add `VERIFIED | FAILED | UNCERTAIN`. One vocabulary everywhere. `UNCERTAIN` (a remote job timed out) is reconciled by ID, never blindly retried.

## Tables
`project`, `revision(sha256, parent)`, `proposal(base_revision, operations, digest, state, author, run_id, read_set, write_set)`, `approval(digest, user)`, `receipt`, `event(sequence, actor, hash_prev)`, `token(scope)`. Later: `task`, `claim(scope, owner, epoch)`, `member`.

## Launch mode
The sidecar starts the user's installed CLI with only Axiom's MCP server (`--tools ""`, `--strict-mcp-config` for Claude), normalises events, and reports `unknown` where a provider exposes nothing. Curated child environment (no inherited secrets).

## Multi-agent (stage 2-3)
Full design: [ORCHESTRATION.md](ORCHESTRATION.md). Several workers feed one combined proposal.

Planner creates tasks with a scope (storey, discipline). A claim is taken before writing; overlapping claims queue. Workers run in parallel only on separate scopes. A different agent reviews. Durable steps and "wait for approval" use DBOS. At most two negotiation rounds, then a human decides.

## Backends
| Backend | Notes |
|---|---|
| ifc | Interactive, source of truth for stages 1-7 |
| revit-cloud | APS Automation: headless batch, `Document` API only, no UI. Shared C# library over `Document` in an `IExternalDBApplication` |
| revit-live | Same library, desktop host; bimwright/rvt-mcp bridge ideas; needs its own change counter (`DocumentChanged`) as revision |
| autocad-live | puran-water/autocad-mcp; `dwg`/code tools removed |
