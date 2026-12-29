# 09 — Engineering Operation Protocol (EOP) and Public API

## 1. Why EOP exists

LLMs must describe engineering intent through **typed, versioned operation requests** rather than directly owning arbitrary Revit/AutoCAD API access. EOP enables permission evaluation, simulation, change diffing, deterministic integration and auditability. It cannot eliminate all domain-specific native side effects, so readback and independent validation remain mandatory.

## 2. Operation envelope

See [`../contracts/engineering-operation.schema.json`](../contracts/engineering-operation.schema.json). A proposed operation includes `schema_version`, `operation_id`, `project_id`, `model_id`, `target`, `base_revision`, `idempotency_key`, `author_principal`, `initiating_user`, `task_id`, `scope`, `operation_type`, `parameters`, `preconditions`, `risk`, `constraints`, `requested_effects`, `approval`, and `context_provenance`.

Example:

```json
{
  "schema_version": "1.0.0",
  "operation_id": "op-000014",
  "project_id": "prj-demo",
  "model_id": "mdl-building-a",
  "target": {"application": "revit", "host_session_id": "host-7", "document_token": "doc-hash-9"},
  "base_revision": "R42",
  "idempotency_key": "task-17-step-4",
  "task_id": "task-17",
  "author_principal": "agent-structural-2",
  "initiating_user": "user-27",
  "scope": {"element_ids": ["AX-ELEM-0241"], "discipline": "structural"},
  "operation_type": "element.translate",
  "parameters": {"delta_mm": [300, 0, 0]},
  "preconditions": [{"kind": "expected_revision", "value": "R42"}],
  "risk": "high",
  "constraints": [{"kind": "preserve_dependent_geometry"}],
  "requested_effects": ["edit-native-model", "readback"],
  "approval": {"required": true, "approval_id": null},
  "context_provenance": ["model-query:005", "decision:011"]
}
```

This sample is illustrative and intentionally blocked before approval.

## 3. Operation types — first set

- `project.inspect`, `drawing.inspect`, `element.query`, `geometry.preview` (non-mutating)
- `element.set_property`, `element.translate`, `element.create_wall`, `element.create_level`, `element.create_grid`, `element.create_column` (Revit)
- `cad.layer.create`, `cad.line.create`, `cad.polyline.create`, `cad.block.insert`, `cad.annotation.create`, `cad.object.translate` (AutoCAD)
- `artifact.export_ifc`, `artifact.export_dxf`, `document.save` (separate guarded permissions)
- `audit.run`, `audit.findings`, `operation.status`, `operation.rollback_request` (meta)

Adapters advertise support by software version and capability. Unsupported operations fail **before** dispatch; never approximate them with arbitrary API code without an explicit new reviewed integration.

## 4. Status model

`DRAFT`, `PREFLIGHT_PASSED`, `PREVIEWED`, `AWAITING_APPROVAL`, `APPROVED`, `QUEUED`, `EXECUTING`, `APPLIED_UNVERIFIED`, `VERIFIED`, `FAILED`, `UNCERTAIN`, `REJECTED`, `STALE`, `COMPENSATED`.

Result must include `op_id`, `target_session`, `document_token`, `before_revision`, `after_revision`, `native_receipt`, `readback_evidence`, `verification_run_id`, `warnings`, `unresolved_items`, `compensation_ref` and `event_sequence`. Status moves monotonic except explicit reconciliation `UNCERTAIN→APPLIED_UNVERIFIED/FAILED`.

## 5. HTTP API

```text
POST   /v1/projects                 create project (authorized)
GET    /v1/projects/:id             summary and current revisions
GET    /v1/projects/:id/events      paged event stream / SSE upgrade
POST   /v1/projects/:id/tasks       submit planned task
GET    /v1/tasks/:id                DAG/state/budget
POST   /v1/tasks/:id/cancel         cancellation request
GET    /v1/host-sessions            authenticated sessions
POST   /v1/operations/propose       schema+policy+scope preflight
POST   /v1/operations/:id/preview   compute read-only impacts
POST   /v1/operations/:id/approve   role/policy-bound approval
POST   /v1/operations/:id/commit    enqueue authorized native write
GET    /v1/operations/:id/status    reconciliation, no blind retry
GET    /v1/projects/:id/audits      check history, findings
POST   /v1/projects/:id/audits      schedule independent check
GET    /v1/projects/:id/artifacts   authorized artifact metadata
```

**All** mutations use idempotency keys; request authorization scopes are bound to exact project/user/model/document. `409 CONFLICT` for stale base revision, `403 FORBIDDEN` for missing permission, `423 LOCKED` for unavailable model lease, `422 UNPROCESSABLE` for schema/business preconditions, `202 ACCEPTED` for queued work, and `200`/`201` only for their documented state. Native host writes are never implied by HTTP acceptance.

## 6. MCP tools

Use a narrow `axiom.*` namespace: `axiom_project_inspect`, `axiom_model_query`, `axiom_agent_plan`, `axiom_change_preview`, `axiom_change_propose`, `axiom_change_commit`, `axiom_audit_run`, `axiom_operation_status`, `axiom_report_export`. Tool descriptions state required scopes and data disclosures. Read-only tokens cannot even list mutating tools. Do not expose secrets or internal service control endpoints as MCP tools.

## 7. Event schema

```json
{
  "event_id": "evt-1289",
  "project_id": "prj-demo",
  "sequence": 1289,
  "actor": {"user_id": "u-2", "agent_id": "a-5"},
  "kind": "operation.applied_unverified",
  "operation_id": "op-000014",
  "payload_hash": "sha256:...",
  "prev_event_hash": "sha256:...",
  "created_at": "2026-12-28T12:00:00Z"
}
```

Ordering by project sequence, uniqueness in DB, redaction before broadcast, and deduplication by event ID. Payload hash is tamper-evidence, not proof of legal authorship.
