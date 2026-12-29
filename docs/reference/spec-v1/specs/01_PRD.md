# 01 — Product Requirements Document (PRD)

**Product:** Axiom Agents within Axiom Studio  
**Version:** 1.0 design freeze  
**Scope:** Team-native Windows-first Release 1; cloud-managed service not required  
**Owners:** Founding product/engineering team (assign names in issue tracker)

## 1. Problem

AEC teams use CAD/BIM editors, PDFs, documents, IFC audits and AI coding assistants in disconnected workflows. Individual AI-to-Revit tools provide isolated automation, but teams struggle to assign ownership, maintain model context, prevent overlapping changes, verify results, track versions and retain defensible project evidence. Agent outputs often use insufficient project information and lack rigorous verification. Native drawings and models are not equivalent to screenshots or valid schemas.

## 2. Positioning / target personas

**Primary:** BIM coordinator in a 5–50-person design or engineering firm managing multi-discipline model changes and quality.  
**Secondary:** structural / architectural engineer doing repetitive native model edits; BIM automation engineer administering skills; CAD drafter producing or normalizing drawings; engineering lead approving risk-bearing actions; IT/security administrator controlling model data.  
**Tertiary:** enterprise engineering departments with private deployment needs and rigorous policy requirements.

## 3. North star

**Verified engineering tasks completed per engineer-hour**, with zero unauthorized model writes. Track the agent work that actually survives readback, independent validation and human acceptance, rather than the number of generated objects or conversations.

## 4. Core jobs-to-be-done

- Inspect selected Revit/AutoCAD models safely in natural language.
- Create new levels/grids/simple model entities and common 2D drafting objects from approved structured instructions.
- Identify and fix eligible information-quality issues flagged by Axiom BIM.
- Work with teammates, delegate bounded AI subtasks, see who owns what, review before changes are committed and resolve competing proposals.
- Convert a simple dimensioned drawing/sketch through a structured intermediate floor-plan representation into native CAD entities and preliminary BIM objects, preserving uncertainty disclosures.
- Export IFC/model findings/evidence/diffs; query why and when model objects changed.
- Use the same tool capabilities from Axiom desktop and external approved MCP clients.

## 5. User journeys

### J1 — First connection (P0)

User installs Axiom Control Center, registers or joins a team space, connects project, opens a valid licensed Revit session, installs Axiom add-in and explicitly binds to selected process + document. They can inspect model summary, capture a view, see real model properties and run read-only checks. Same experience for AutoCAD, with separate capability table.

**Acceptance:** Wrong/no document fails closed; no automatic cross-document target switch; version compatibility visible.

### J2 — Safe model modification (P0)

Engineer requests moving/reclassifying a permitted object. Axiom previews affected IDs and dimensions, records project baseline revision, checks edit permissions, native ownership and engineering dependencies; asks for approval according to risk policy; executes typed native transaction; rereads affected entities; invokes independent checks; stores audit receipt.

**Acceptance:** Wrong revision, missing lease, failed source input or wrong active document must block write. Rejected review leaves project unchanged.

### J3 — Team collaboration (P0)

Two engineers on separate Windows hosts join same project. Engineer A launches architecture tasks while Engineer B uses Axiom for drawing normalization; team activity feed shows live work. A task conflicting with another worker's spatial/object scope is blocked or offered as competing proposal. Reviewer approves eligible commits.

**Acceptance:** Server restart/reconnect does not duplicate commits. Unavailable team server halts centrally governed native writes; uncommitted local proposals survive.

### J4 — Dynamic agent delegation (P1)

Engineer requests a multi-step building task. Planner creates a DAG, launches only independent specialist workers, and records source context, model revision, quotas and outputs. Workers cannot bypass centralized execution. Coordinator merges proposals after cross-discipline checks.

**Acceptance:** Task dependencies and ownership enforced; budget stop; deterministic replay of proposal decisions without rerunning LLMs where possible.

### J5 — Axiom BIM auto-repair (P1)

User imports audit findings; Axiom maps findings to model entities; suggest safe fixes for missing properties/classifications only where valid authoritative values exist. User reviews geometry-impacting changes separately. Repeat audit and show delta.

**Acceptance:** No fabricated property values; unresolved items stay unknown; no modification solely based on a vague rule narrative.

### J6 — Sketch/drawing to model (beta, P2)

Upload a scanned floor plan with one or more verified dimensions; receive vector preview, scale/units confirmation, uncertain detected openings, editable DXF/DWG geometry via AutoCAD host, then preliminary BIM components through Revit. Axiom runs topology/readback checks and warns about unsupported design details.

**Acceptance:** User must validate scale and uncertain symbol classifications before publish. If unsupported input quality, reject or require review; do not hallucinate geometry.

## 6. Functional requirements (testable)

| ID | Priority | Requirement | Acceptance reference |
|---|---|---|---|
| F-001 | P0 | Workspaces, organizations, teams, projects, user roles | RBAC tests, project isolation |
| F-002 | P0 | Bind native host instance and document explicitly | Target identity / PID/document token checks |
| F-003 | P0 | Read model metadata and scoped entities | 100% mapped result identity in fixture |
| F-004 | P0 | Typed Revit + AutoCAD basic create/change operations | Fixture suite and native readback |
| F-005 | P0 | Approval-gated operation proposals and preview/diff | No unauthorized changes |
| F-006 | P0 | Per-document write lane + ownership and conflict checks | Concurrent write test |
| F-007 | P0 | Event log, operation receipts, audit provenance | Every committed mutation traceable |
| F-008 | P0 | In-app chat/terminal task stream and active agent status | UI functional e2e |
| F-009 | P0 | Local daemon and self-hosted team service | Two-workstation demo |
| F-010 | P0 | Axiom BIM check invocation and audit status | Report with rule version/source |
| F-011 | P0 | MCP with restricted tools and per-principal auth | Tool capability tests |
| F-012 | P1 | Dynamic delegation with typed task graph | DAG execution/budget suite |
| F-013 | P1 | Shared structured project graph and memory | Revision-aware retrieval tests |
| F-014 | P1 | IFC/BCF evidence, element mapping, readback verification | Round-trip smoke tests |
| F-015 | P1 | Auto-fix eligible data-quality errors | Audited safe-repair test set |
| F-016 | P1 | Team comments, compare proposals, notifications | Multi-user e2e |
| F-017 | P2 | Sketch/PDF → vector plan → CAD/BIM beta | Real sample set + confidence gates |
| F-018 | P2 | Offline proposal drafting (no offline governed commits) | Resync/conflict test |
| F-019 | P2 | Expert rule pack administration and publication | Signed pack/approval tests |

## 7. Nonfunctional requirements

- **Correctness:** No false-positive success receipts; separate `proposed/queued/applied/verified/failed/unknown` states.
- **Reliability:** Durable deduplication and operation status reconciliation; interrupted host operations must not be blindly retried.
- **Security:** Least privilege; process and document pinning; tenant isolation; no unreviewed arbitrary in-host code; secrets never in prompts/logs.
- **Performance initial budget (engineering targets, to validate):** startup dashboard under 5 s on reference workstation; local read-only scoped query p95 < 2 s for reference fixture excluding model load; project room event visible p95 < 2 s on LAN; preview under 10 s for small changes; graceful large-model degradation and pagination.
- **Scalability initial target:** 10 concurrent human engineers/project, 20 total workers/team, model fixtures up to 1 GB; no assertion these figures have been achieved until benchmarked.
- **Accessibility:** Keyboard navigation, contrast and screen-reader labels for task/approval UI; consistent Windows engineering controls.
- **Recoverability:** No irreversible automation without explicit high-risk approval, checkpoints/backup before risky writes and native undo where supported.

## 8. Release boundaries

**R0 technical slice:** both native host connectors query and one safe typed edit each; orchestrator loop, basic UI, local project.  
**R1 team MVP:** two real human users, two host apps, shared project, dynamic worker planning (limited), approvals, audit, model revision receipts.  
**R2:** sketch-to-model beta, richer issue repair, engineering rule packs, enterprise integrations.

## 9. Metrics

- Task verified completion %, single-agent vs multi-agent delta; acceptance of proposed fixes; false-success = 0; unintended edits per 100 operations; user recovery time; model readback mismatches; audit findings introduced/removed; number of native app context switches; review duration; model/provider cost per verified task.
- Privacy/control: unauthorized tool calls blocked; PII/secrets leakage tests; provider context bytes by project policy; skipped checks explicitly counted.

## 10. Product constraints / dependencies

Valid Autodesk installations and seats are owned by customers/testers; Windows host OS; native add-in compatibility; project access rights; authorized standards source texts; trustworthy Axiom BIM interfaces; provider authentication/terms. No standards pack can declare total legal compliance without comprehensive evidence.

## 11. Launch demo acceptance

A two-person team creates a project, connects Revit and AutoCAD, launches a bounded dynamic-agent task, previews two independent proposed changes, detects a simulated conflict, approves one, writes in native host safely, observes a completed independent audit, retrieves evidence through desktop and MCP, and can revert or restore affected snapshot according to supported host mechanisms.
