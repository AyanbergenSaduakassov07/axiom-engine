# 20 — Sprint Zero / First Executable Engineering Plan

## Mission

Produce a vertical technical proof on a licensed Windows workstation and a preliminary two-user team server while keeping native host writes guarded. This file is the immediate task list for the coding team and AI assistants.

## Work package 0A — repository scaffold (AX-001)

**Owner:** Platform lead / coding agent P.  
**Deliver:** Rust Cargo workspace, Tauri frontend skeleton, C# connector projects, Python Axiom BIM worker contract, shared JSON schemas, pinned toolchain, formatter/linter/test CI, security notices.  
**Accept:** `cargo test`, typed TS tests, hostless C# contract tests and Python tests run without Autodesk installed.

## 0B — native adapter audit (AX-010, AX-011)

**Owner:** Two independent native adapter implementers, one per host.  
**Inputs:** pinned BIMwright/rvt-mcp and dwg-mcp, source files cited in repo evaluation.  
**Do:** audit exposed tool catalog; explicitly disable scripting/baked code; validate document identity, named pipe ACLs and OS process; build installer and one read/one write command per host in disposable fixture.  
**Accept:** Wrong document blocked at host; no arbitrary code execution; one real native edit + readback in each host, with screenshot/receipt.  
**No customer project writes.**

## 0C — EOP gateway (AX-002, AX-012)

**Owner:** Rust core agent.  
**Do:** implement operation schema, status state machine, policy stubs, idempotency, deterministic fake Revit/AutoCAD adapters, immutable receipts and retry reconciliation.  
**Accept:** 100+ property-based invalid state transitions rejected; duplicate command cannot apply twice in fake host; timeouts resolve via operation status.

## 0D — team backend (AX-020, AX-021)

**Owner:** Platform/server engineer.  
**Do:** PostgreSQL migrations for org/project/user/role/model/task/operation/approval/lease/event; simple development OIDC/mock identity, RBAC middleware, monotonic project revisions, lease fencing and event stream.  
**Accept:** two users in same project see events; unauthorized user cannot read; competing leases cannot both win; stale epoch rejected.

## 0E — Axiom BIM integration (AX-040)

**Owner:** Existing Axiom BIM maintainer.  
**Do:** inspect actual IFC auditor source, define stable API `run_check(model_ref, pack_versions)` and `get_findings`; map check verdicts to PASS/FAIL/UNKNOWN/NOT_APPLICABLE and source provenance; keep file content local unless policy allows sync.  
**Accept:** repeatable results for sample IFC across same version/pack; missing data correctly reported UNKNOWN; check run linked to revision.

## 0F — desktop demonstrator (AX-050)

**Owner:** Frontend/UI engineer.  
**Do:** project switcher, session status, prompt/task panel, operation review, read-only 3D/2D preview placeholder integrated with real event API.  
**Accept:** no fake write status; native app target and source revision always visible; real team events stream to UI.

## 0G — end-to-end demo integration

**Scenario:** Two actual project users, Revit and AutoCAD host session, Axiom project room. Submit one read-only request in both apps, create one EOP proposal per app, obtain valid review/lease, commit with readback and external audit receipt, force a conflicting proposal and verify it's refused. Record exact host builds/test scripts.

## Mandatory PR review checklists

- Is correct project/document target pinned at execution time?
- Can an LLM or upstream connector bypass typed operation policy?
- Do model updates have rollback/checkpoint and readback?
- Are missing engineering inputs surfaced rather than guessed?
- Are agent tasks scoped by actor and team permission?
- Does a network outage block centrally governed native writes?
- Is provider context disclosure explicit and minimal?
- Are test fixtures reusable and sanitized?

## Engineering assignment prompt (copy into coding agents)

> You are implementing one bounded issue from the Axiom Studio v1 specification. Read README, 00_DECISIONS, 02_ARCHITECTURE, 03_TECHNICAL_REQUIREMENTS, 09_OPERATION_PROTOCOL and the issue-specific spec. Preserve team-first API fields and all execution safety invariants. Work only in your assigned repository paths using a dedicated branch/worktree. Build typed contracts before UI simulation. Do not claim Autodesk host execution without a licensed Windows integration test. Do not expose arbitrary Revit/AutoCAD code execution, bypass approval, fabricate engineering standards or mark uncertain mutations as successful. Deliver working code, tests, a short evidence report, known limitations and a pull request. Stop and surface blockers when exact source/host API information is unavailable.

## Definition of Sprint Zero complete

- Real source repositories audited and pinned.
- Clear result of both native adapter proof-of-concepts.
- Rust EOP/team service builds and passes core safety tests.
- Two-user team demo runs without false model success.
- Pilot model fixtures and source rights identified.
- Next epic issues have estimated scope and dependencies.
