# 15 — Roadmap, Epics and Priority Backlog

**Planning horizon:** 5–7 implementation phases. These are sequential engineering milestones, **not schedule promises**. Small team capacity and Autodesk test access will determine calendar duration.

## Phase 0 — Baseline and proof of feasibility

- Acquire licensed Windows test workstation or available licensed customer pilot hardware.
- Audit actual Axiom BIM code/services and expose a stable read-only check API.
- Build/rebuild pinned BIMwright Revit and AutoCAD candidates, benchmark selected typed ops in disposable fixtures; fork minimally or replace unsafe portions.
- Confirm third-party source licenses, Autodesk permissions and provider-supported commercial invocation methods.
- Decide one tested Revit and AutoCAD year for first compatibility target. Prove target binding, native create/readback, preview.

**Exit:** both hosts, reproducible signed local test, no exposed arbitrary code tool.

## Phase 1 — Core daemon + minimal plugins

- Rust workspace, agent provider interface, local JSON-RPC/gRPC-or-equivalent contract, typed EOP schemas.
- Native session registry and host-specific plugins with explicit PID/document token.
- P0 read/query and one safe native edit per app.
- Tool policy and operation lifecycle; local Tauri UI with terminal/host status.

**Exit:** standalone and MCP can inspect and propose one safe change to each host; wrong document refuses.

## Phase 2 — Team control plane (MUST NOT BE DEFERRED)

- Project memberships/roles, OIDC, self-hosted Axum/Postgres server, shared events/tasks.
- Resource claims/fencing, approvals and review queue; comment threads and users/agents presence.
- Native write authorization linked to current team lease and exact approved operation hash.
- Two human workstations, independent application sessions and concurrency failure matrix.

**Exit:** two-person Axiom room, revocation, conflicting edits, audit history pass.

## Phase 3 — Engineering verification

- Connect existing Axiom BIM checks to native snapshots/readback.
- NormGraph metadata, source/edition, executable project rules and check provenance.
- Result taxonomy PASS/FAIL/UNKNOWN/NOT_APPLICABLE; report downloadable.
- Safe information-quality fixes, classification/property mappings, re-auditing.

**Exit:** model change never marked verified without required check receipts; eligible repair demonstrated.

## Phase 4 — Dynamic agent harness

- Bounded planner/worker DAG, scope partition, model-context extraction and provider budgets.
- Reviewer/verifier independence, conflict negotiation and isolated proposals.
- Multi-agent A/B evaluations and automatic downgrade to single agent when inefficient.
- Live task console, per-agent status, cost and attributable decisions.

**Exit:** measured improvement on selected task groups without safety degradation.

## Phase 5 — Linked CAD/BIM workflows and preview

- Structured cross-app DesignIntentGraph/element mapping.
- Large-model derived viewer, 2D/3D diff, selection sync, stale snapshot warnings.
- CAD drawing changes → corresponding Revit proposal/IFC audit; separate application receipts.

**Exit:** one engineer-approved multi-app workflow produces native CAD and BIM artifacts and independent quality evidence.

## Phase 6 — Drawing interpretation beta / enterprise hardening

- Sketch/PDF recognition pipeline with scale and uncertainty gates.
- 2D plan reconstruction, dimensioned CAD operations, preliminary native BIM generation.
- SSO/DLP/retention administration, deployment hardening, signed updates, pilot benchmark package.

**Exit:** real drawings evaluated by independent engineers; beta limitations documented.

## Epics and P0/P1 issue IDs

| Epic | ID | Priority | Task | Success |
|---|---|---|---|---|
| Foundation | AX-001 | P0 | Monorepo setup + CI | Build/test pass without Autodesk |
| Foundation | AX-002 | P0 | EOP schema + state machine | Parser/fuzz/idempotency tests |
| Host | AX-010 | P0 | Revit typed bridge | Native disposable edit/readback |
| Host | AX-011 | P0 | AutoCAD typed bridge | Native disposable edit/readback |
| Host | AX-012 | P0 | Target identity/authorization | Wrong-target test denied |
| Team | AX-020 | P0 | Team server + project RBAC | Cross-tenant test denied |
| Team | AX-021 | P0 | Lease fencing + approval binding | Stale write refused |
| Team | AX-022 | P0 | Task room events | Two-workstation stream |
| Harness | AX-030 | P0 | Provider adapter + minimal planner | Typed DAG produced |
| Harness | AX-031 | P1 | Dynamic scheduler | Parallel/read-only proof |
| Engineering | AX-040 | P0 | Axiom BIM verifier adapter | IFC audit receipt |
| Engineering | AX-041 | P1 | NormGraph proof | Four-state source-backed rule |
| UX | AX-050 | P0 | Tauri project/task console | Host/doc visible |
| UX | AX-051 | P1 | Before/after diff | Model IDs and impacts displayed |
| Pipeline | AX-060 | P1 | CAD↔BIM mapping proof | Cross-app proposal not silently applied |
| Pipeline | AX-061 | P2 | Sketch reconstruction beta | Scale/uncertainty test set |
| Release | AX-070 | P0 | Threat-model/adapter hardening | No raw code bypass |
| Release | AX-071 | P0 | End-to-end engineering benchmark | 60 tasks + reports |

## Suggested parallel development ownership

- Workstream A: Rust platform/runtime, EOP API, auth.
- Workstream B: Revit connector C# and disposable fixtures.
- Workstream C: AutoCAD connector C# and disposable fixtures.
- Workstream D: Existing Axiom BIM and NormGraph integration.
- Workstream E: Tauri React user workspace and team review UX.

Five workstreams can be run by human engineers + AI coding agents, but merge only through assigned repository ownership, code review and integration fixtures. This development orchestration itself should use Git worktrees; runtime BIM work should not.
