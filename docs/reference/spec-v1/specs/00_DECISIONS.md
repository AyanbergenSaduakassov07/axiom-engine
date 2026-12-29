# 00 — Founder decisions / technical freeze

**ADR-style baseline. Changes require a short decision note and explicit impact assessment.**

## Product framing

- Name: **Axiom Studio** (trademark/domain clearance required before public launch).
- Suite: Axiom BIM (auditor), Axiom Agents (orchestrator), Axiom CAD-to-BIM (drawing reconstruction service).
- Primary wedge: **engineering teams using real AutoCAD/Revit who need coordinated AI automation and verifiable changes**. Avoid calling this a Revit replacement, a professional engineering sign-off engine, or an unrestricted agent swarm.
- Pricing: developer/solo evaluation tier, per-seat Team tier and self-hosted Enterprise tier; actual prices only after pilot usage and compliance assessment.
- Distribution: one Windows installer with Control Center + selectable Revit/AutoCAD adapters; self-hostable team server; standalone Axiom MCP installation for external AI clients.

## Technical freeze

1. Rust/Tokio orchestration daemon and server; Tauri/React interface.
2. C# native Revit and AutoCAD plug-ins; one supported version initially per host for CI, with version adapters afterward. Evaluate 2026/2027 customer installed base before selecting exact test matrix. Existing open-source adapters are prototypes/references, not trusted binaries.
3. Private worker environment per agent with task-scoped model context. Human and agent users have independent identities; every operation attributed to both actor and initiating principal.
4. PostgreSQL for team state, a transactionally generated outbox, event streaming (WebSocket/SSE), and S3-compatible artifact storage. Do not introduce Kafka or Redis before measurements show they are needed. SQLite for local cache and offline queued proposals.
5. Each authoritative native document has one executing write lane per host instance/document. Engineering domain conflicts are independently resolved through revision and resource scopes; global coordination does not defeat native Revit worksharing locks.
6. Axiom EOP typed commands, capability-scoped adapter manifest, revision preconditions, idempotency keys and human approval gates. Raw code execution **off** in production by default.
7. Engineering rules: IDS + geometric checks + optional verified calculations + sourced national project packs; states `PASS | FAIL | UNKNOWN | NOT_APPLICABLE`. Axiom BIM is independent from producer agent.
8. Team features ship in V1: invite, role/permission, assignment, live activities, review queue, comment threads, approval, conflict/lease service, signed/auditable revision receipts.
9. Cloud-optional: customer controls what reaches LLM provider; no customer CAD files sent to Axiom vendor cloud by default. Self-hosted/team-server mode supported. No claim of zero data leaving device if external providers are used.
10. UI: native app remains primary editor; Control Center offers agent terminal, event timeline, preview/mirror, standalone model viewer, issues, team rooms. Do not embed Revit/AutoCAD as app widgets.
11. Dynamic agents: single-agent default; parallel subagents only for independent tasks where expected benefit exceeds coordination overhead; cost/latency budget enforced.
12. Scope: basic native authoring + auditing + repair + narrow cross-app demo. Sketch-to-CAD-to-BIM is beta with uncertainty review; advanced structural/MEP design deferred.

## Explicitly not part of launch

- Build a complete CAD or BIM authoring kernel; reproduce Autodesk UI/brand; native RVT generation without running Revit; DWG-compatible editing without licensed host; legal structural certification; self-validating LLM assertions; unfenced arbitrary shell/C# run on production projects.
- Guaranteed parallel edits to a single AutoCAD DWG, guaranteed automatic multi-user Revit sync, or complete lossless RVT↔IFC↔DWG equivalence.
- Universal jurisdiction coverage or unlicensed redistribution of national standard texts.

## Operating hypotheses to test (not facts)

- Two independent specialists can improve multi-discipline throughput over one model only when edit scopes/dependencies allow concurrency.
- Project intelligence + verified safe edits will command stronger willingness to pay than a generic Revit chatbot.
- Existing BIMwright adapters can save time if security gates, error handling and target pinning pass independent audit.
- Full mirror UI is less important than reliable native changes and actionable before/after diffs.

## Engineering launch gate

The first **usable team product** must support: 2 users/2 workstations, shared project/task rooms, a Revit and an AutoCAD session, complete audit receipt, permission-denied behavior, conflict detection, and host-app reconnection without phantom success.
