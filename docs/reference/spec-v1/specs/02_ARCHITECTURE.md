# 02 — System Architecture

## 1. Architectural principles

1. **Control plane ≠ model plane:** Axiom coordinates work; installed Revit and AutoCAD remain authoritative editors.
2. **MCP is an external interface, not the internal business logic.** Desktop UI, native plug-ins and MCP use the same typed command API.
3. **One authoritative model/document, many proposals.** Never treat native drawings like Git text files.
4. **Local model data by default; server holds minimal authorized metadata.** Customer controls optional artifact sync and provider context disclosure.
5. **Engineer-controlled scope; independent verification; explicit incomplete/unknown status.**
6. **Team-first:** all operations carry workspace, project, revision, user, agent/task and native-host target identity.

## 2. Logical topology

```mermaid
flowchart TD
  H[Human engineers / project leads] --> D[Desktop Control Center · Tauri]
  H --> RP[Revit dock panel]
  H --> AP[AutoCAD palette]
  EXT[Claude Code / Codex / other MCP clients] --> MCP[Axiom MCP gateway]
  D --> LD[Local Axiom daemon · Rust]
  MCP --> LD
  RP --> RV[Revit native C# adapter]
  AP --> AC[AutoCAD native C# adapter]
  LD <-->|auth events policies| TS[Team coordinator · Rust/Axum]
  TS --> PG[(PostgreSQL)]
  TS --> OBJ[(S3-compatible artifacts)]
  LD --> ORCH[Task DAG / dynamic agent scheduler]
  ORCH --> MODEL[Approved model/provider adapters]
  ORCH --> SK[Engineering skills & NormGraph]
  ORCH --> EOP[Engineering Operation Gateway]
  EOP --> RV
  EOP --> AC
  EOP --> IF[IFC service · Python/IfcOpenShell]
  RV --> VAL[Axiom BIM independent verifier]
  AC --> VAL
  IF --> VAL
  VAL --> TS
  LD --> VIEW[Local model/view preview]
```

## 3. Deployment topology

**Workstation:** `axiom-desktop.exe`, `axiomd.exe` (local service), optional `axiom-mcp.exe`, Revit/AutoCAD add-in processes. Only required adapter processes load into native host. Local SQLite cache and encrypted OS credential storage. Add-ins connect to local daemon via named pipe with per-session challenge/ACL; host-side write requests must revalidate target IDs and user authorization.

**Team deployment:** `axiom-team-server` (Axum), PostgreSQL (row-level tenant enforcement plus application authorization), object store (self-host MinIO or S3 API), optional HTTPS reverse proxy/IdP. A worker authenticates as a named human or machine principal, never as a general shared token. Team server pushes events to clients and issues short-lived resource leases/approval grants.

**Offline:** A disconnected workstation may inspect local models and create draft proposals when policy permits. It may **not** commit team-governed writes to shared authoritative documents without a valid server authorization/lease. Reconnect detects revision mismatches and re-plans, never silently replays stale edits.

## 4. Service/module boundaries

| Service | Owns | Does not own |
|---|---|---|
| `axiomd` | Local project cache, CLI adapters, worker lifecycle, native session discovery | Team identity authority or engineering certification |
| `team-server` | Auth, RBAC, project membership, leases, approvals, append-only events, task/operation status | Running Revit on its own headless Linux host |
| `orchestrator` | DAG scheduling, cost/concurrency quotas, agents' inputs/outputs, conflict proposals | Unrestricted direct native app mutation |
| `engineering-kernel` | Capability catalog, standards pack indexing, rule applicability, deterministic checks | Unverified legal conclusions |
| `eop-gateway` | Schema checks, preconditions, policy evaluation, idempotency, receipt creation | Any editing bypass of native host constraints |
| `revit-adapter` | Query and mutate selected Revit process/document on authorized API thread | Generic OS shell access |
| `autocad-adapter` | Query and mutate selected AutoCAD drawing in authorized context | Multi-user same-DWG concurrent edit magic |
| `ifc-worker` | IFC authoring, normalization, import/export, selected rule execution | Native RVT fidelity guarantees |
| `axiom-bim` | Independent IFC checks, findings, cited evidence | Approval of structural safety or permit-ready design |
| `model-viewer` | Preview, annotate, select, compare, federate derived geometries | Native family/constraint authoring |

## 5. Data model (core relational entities)

`organization(id, policy_version)`; `user(id, identity_subject)`; `membership(org_id, user_id, role)`; `project(id, org_id, standards_pack_set, current_revision)`; `model(id, project_id, format, app, host_external_id)`; `model_revision(id, model_id, parent_id, source_hash, created_at)`; `application_session(id, user_id, host, pid, version, document_token, capabilities, expires_at)`; `task(id, project_id, created_by, state, budget, base_revision)`; `task_dependency(parent, child)`; `agent_run(id, task_id, provider, principal_id, context_hash)`; `resource_claim(id, project_id, model_id, scope, owner, fencing_epoch, expiry)`; `operation(id, project_id, target_id, idempotency_key, status, proposed_payload, precondition_rev, approval_id)`; `approval(id, operation_id, reviewer_id, decision, policy_version)`; `check_run(id, model_revision, rules_pack_versions)`; `finding(id, check_run_id, severity, source, status)`; `artifact(id, project_id, sha256, uri, visibility)`; `event(id, project_id, sequence, actor, event_type, hash_prev, payload_ref, timestamp)`.

Primary entity identifiers are stable UUIDs; adapters maintain mapping tables for native IDs per revision; indexes on project, model revision, spatial/object scope, event sequence, and idempotency keys.

## 6. Transaction/commit protocol

**Prepare**: agent drafts EOP with base revision, scoped identities and expected native document token.  
**Preflight**: server authorizes actor+role, resolves capabilities, checks Axiom project/engineering policy, leases, native model ownership, side effects and approval requirement.  
**Preview**: read-only simulation or derived geometry compare; clearly label confidence and unsupported impacts.  
**Approve**: human decision binds exact operation hash and document revision, expires on change.  
**Execute**: local host receives one signed/short-lived capability request with fencing epoch, applies via native API transaction/lock, returns typed host receipt.  
**Reconcile**: read back native objects; long-running/timeout may be `unknown`, requiring status query, never automatic blind repeat.  
**Verify**: Axiom BIM and targeted checks run independently.  
**Commit record**: append final receipt + source/version hashes, not a false cross-system distributed transaction.  
**Repair or rollback**: supported atomic group rollback before native commit, otherwise compensating action/backup restore if safe. Every failure surfaces to user.

No global atomicity exists across different Autodesk documents and the PostgreSQL server. We adopt a **saga**, explicit partial states and compensating actions, not pretend to have a distributed ACID transaction.

## 7. Cross-application semantics

`AxiomModelGraph` represents building element semantics, spatial hierarchies and mapped native object identities. Each map records source application, source revision, confidence and mapping method. One AutoCAD line may correspond to a boundary of a wall; a wall may require multiple drawing primitives. There is no presumed one-to-one mapping or lossless RVT/IFC/DWG round-trip.

Design IR (`DesignIntentGraph`) contains floors, spaces, walls, grids, components, constraints, units, coordinates and uncertainty. Adapters compile IR to EOP commands. Changes in one host create **proposals** to update linked documents; not silently synchronized live changes.

## 8. Failure scenarios

- Host closed mid-call: operation becomes `unknown` or `failed`, inspect durable native receipts on reconnect.
- Team server lost: stop shared writes; keep local drafts; restore leases only after reconnect.
- Agent crashed: no auto-resubmission of uncertain mutating command; resume from task event ledger.
- Wrong document active: reject at host execution time even after preflight.
- Two reviewers approve competing proposals: first approved commit advances revision; second becomes stale and needs rebase/reapproval.
- Partial cross-app success: capture Revit and AutoCAD separate states; publish clear incomplete workflow and compensating guidance.

## 9. Observability

Trace from user prompt → task → agent subtask → operation → host session → revision → audit run. Capture tool latency, operation size, result state, retries, token budgets and correlation IDs. Do not log raw model content, secrets, user prompts or screenshots by default. Define redacted opt-in diagnostic bundles.
