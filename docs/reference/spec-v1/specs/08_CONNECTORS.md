# 08 — Native Revit and AutoCAD Connector Design

## 1. Connector interface

`HostAdapter` supports `discover`, `bind`, `health`, `get_capabilities`, `read_project`, `query_objects`, `capture_view`, `preflight`, `preview`, `execute_typed`, `operation_status`, `export_snapshot`, `checkpoint`, `shutdown`. All requests include actor, project, host-session, document token, expected native revision/checksum and short-lived authorization.

**Important:** Passing credentials from an external MCP frontend is insufficient. The local daemon AND native add-in must validate execution token, scope, target and operation class.

## 2. Revit adapter

- C# add-in implements `IExternalApplication` and a dockable pane; a local authenticated transport receives queued requests; `ExternalEvent` dispatches Revit API calls to the supported callback/main thread.
- Wrap grouped mutations with appropriate `Transaction` / `TransactionGroup` and failure handling. Revit's own worksharing ownership must be checked; Axiom's logical locks do not replace it.
- Explicit binding to Revit year, process identity, model document token and project; detect changes to active document, invalidated native IDs and units.
- Fetch object type, parameters, Element UniqueId, level, workset, phases, family, geometry bounds and relationship graph within bounded pagination.
- Native edit receipts include created/deleted/modified IDs, before/after values, warnings, native transaction outcome and readback status. Never treat transaction success as engineering approval.
- No arbitrary C# API tool in production profile. If admin-enabled in specialized engineering sandbox, use separate vetted extension packages with signed code + security review, not ad-hoc Roslyn execution inside live host.
- Use disposable test models and pre-save checkpoints; beware that Revit undo is not equivalent to durable rollback after save/sync.

## 3. AutoCAD adapter

- C# `IExtensionApplication` with native palette; dispatch through supported AutoCAD application context (e.g. Idle) and acquire `Document.LockDocument()` before appropriate drawing mutations; database transactions own native object changes.
- Explicit document/host selection and handle lookup. Handles may not be stable across arbitrary transformations/exports; carry drawing identity and revision too.
- Supported V1 operation set: layers, line/polyline/block/text/dimension, parameter change, selected geometry translation, readback and snapshots; Xrefs as separate documents.
- Avoid implicitly running `LISP` or `dwg_send_code` via inherited upstream default MCP toolset; reject at host plugin boundary.
- Native save/export is a separate high-risk permission. Editing an open drawing and saving the file are separate operations with separate receipts.
- Encourage team file partition through Xrefs, one native writer per physical DWG and explicit sync of references.

## 4. Existing bridges vs Axiom-owned gateway

BIMwright's `rvt-mcp` and `dwg-mcp` are strong prototype seeds. Build an Axiom adapter whose business contract does not expose every upstream tool. Critical path:

1. Pin vetted source commit/tag; record LICENSE, SBOM, code-signing/installer proof.
2. Rebuild from source on licensed test workstation; disable all code-generation/scripting surfaces.
3. Add Axiom session-target handshake and signed operation capability checks directly in native host.
4. Implement only 8–15 typed tasks per host needed by V1 and document exact supported years.
5. Test native callback/locks, model readback, host crash/timeout, save behavior, and same-document concurrency.
6. Measure performance and minimize duplicated scanning of large models.

If upstream cannot be made policy-safe, implement a small clean-room typed connector using its documented pattern as reference; do not block the product on an unsafe fork.

## 5. Real-time display inside Axiom harness

**Modes:** (1) native Autodesk window + Axiom docked add-in, (2) mirrored image/selection stream from running host, (3) independent 2D/IFC/Fragments viewer. The mirror is a read-only representation, with occasional stale frames; editable interactions must be translated to typed native operations with correct target binding. No promise to host full Revit/AutoCAD controls inside Tauri.

## 6. MCP facade

Expose purposeful tools (`project.inspect`, `model.query`, `operation.plan`, `operation.preview`, `operation.propose`, `operation.commit`, `audit.run`, `operation.status`, `report.export`) with schemas and policy-driven visibility. For external clients, **write tools require server auth** and a scoped approval grant. MCP read-only mode shows no write tools. Output is paged and compacted to prevent huge prompts.

## 7. Cross-app workflow

AutoCAD and Revit represent different native models; one cannot atomically update both. Axiom coordinates staged proposals/commits: CAD approval + native readback → structured design graph mapping → Revit proposal + approval + execution → IFC audit → documentation update. On failure, mark partial state with independent rollback/repair actions.

## 8. Connector smoke test

For both hosts: enumerate instances; refuse ambiguity; bind correct active model; query object count; capture view; propose write to disposable model; simulate wrong doc and stale revision (must reject); execute approved action; read back; restart host; reconcile operation status and demonstrate no duplicate write. Test two workstations against shared project policies.
