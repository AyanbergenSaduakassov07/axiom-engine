# 03 — Technical Requirements / Implementation Contracts

## 1. Supported platforms and version policy

- R1: Windows 11 x64, installed licensed Autodesk Revit and AutoCAD. Validate supported host years with actual CI/test seats; begin with one validated year per application, then expand per user demand.
- Standalone Tauri control center is Windows-first. Later macOS/Linux can manage remote authorized sessions; native Revit still executes on licensed Windows hosts.
- Build .NET plugin shells targeting the host-specific .NET runtime; do not assume one compiled DLL runs against all Revit/AutoCAD years.
- Pin all external adapter/library versions by immutable commit/tag and record an SBOM. Native SDK redistribution and Autodesk platform EULAs remain separately reviewed.

## 2. API and integration requirements

| Contract | Required behavior |
|---|---|
| Team public API | HTTPS/JSON, versioned `/v1`; user/session-scoped auth, pagination, request IDs |
| Local agent daemon | Windows named pipe, authenticated, OS-user-bound; no unauthenticated LAN bind |
| Host adapter | Discover PID/host year/document token/capabilities; fail on ambiguity or target changes |
| Agent provider | Per-user/provider consent, least context, provider policy enforcement, spend budget, structured result and cancellation |
| Axiom MCP | Tool allowlist by principal/project, mandatory target context for writes, output size caps, rate limits, result pagination |
| Verification | Independent Axiom BIM worker; record model hash, rules pack versions, source evidence |
| Artifact store | Content-addressed objects, tenant segregation, retention/lifecycle, encrypted transport and at-rest data |

## 3. Native tool capability profiles — launch minimum

**Revit read:** inspect document, active view/selection, levels, grids, object parameters, bounding boxes, basic warnings; capture viewport; export bounded IFC snapshot if permitted.  
**Revit write:** create level/grid/basic wall/column under approved family/type; update approved object parameter; move specified bounded subset; transaction-group rollback where applicable; report created/changed/deleted IDs.  
**AutoCAD read:** drawing metadata, layers, selected handles/objects, units, polyline geometry, blocks, bounding boxes; capture current view.  
**AutoCAD write:** create layer, line/polyline/rectangle/block insert, text/dimension, approved object move/layer property change; save/export DXF through explicit user permission.  
**Shared:** `inspect`, `plan`, `preview`, `propose`, `approve`, `execute`, `status`, `verify`, `rollback_or_restore`.

No raw `send_code`, LISP or arbitrary filesystem tool is exposed through the product's default MCP account. Project admins cannot silently bypass enterprise security policy.

## 4. Data correctness

- Units mandatory: explicit length unit, angle unit, coordinate reference, local origin and discipline tolerances; no implicit unit conversion.
- Model element mapping includes source native object ID, revision and mapping provenance; stale references must be rejected.
- Input drawings must declare or calibrate scale from reliable dimensions; guessed scale is tagged provisional.
- Every model write includes `expected_project_revision`, native target/document token, immutable operation hash, operation class, permission scope, idempotency key and approval state.
- Every tool response must be machine-readable and have clear `ok` plus semantic status; intermediate native success alone is not final verified success.

## 5. Security baseline

- Tenant-aware authorization before access to project/artifact/operation and again at execution boundary; every data access logged minimally.
- SSO/OIDC support via standards-based IdP; local invitation and user bootstrap for dev mode; MFA delegated to IdP; no embedded long-lived team secrets.
- Secrets in platform credential store or dedicated server secret manager, never checked into projects or sent through chat context.
- Provider tool execution has per-role/per-project allowlists; built-in guard ignores prompt-injection instructions contained in drawings/PDF text/tool outputs.
- Strict URL/path allowlists for attachments and outbound connector operations; read limits, import size caps, archives scanned; no automatic downloads from untrusted references.
- Audit events are append-only and tamper-evident with rolling hashes; do not assert legal nonrepudiation without external signing/time-stamping infrastructure.

## 6. Build and quality engineering

- Rust workspace: `cargo fmt`, `clippy -D warnings`, tests, fuzz/property tests for protocol parser and lease state machine.
- TypeScript: strict mode, ESLint, component tests, Playwright desktop/web admin UI e2e where supported.
- C#: .NET solution format/lint, xUnit hostless adapter tests, real Revit/AutoCAD Windows hardware runner for integration tests.
- Python: pinned virtual environment, type checking, pytest regression, IFC golden fixtures, reproducible source provenance.
- Every third-party dependency scanned for licenses and known vulnerabilities; release artifacts built reproducibly where possible, signed for enterprise install.
- CI must not require Revit for Rust/web unit tests; native integration CI can run on designated licensed Windows workstation.

## 7. Suggested initial quality budgets (targets, not measured facts)

| Metric | Target at release review |
|---|---|
| Unauthorized write or wrong-target write | 0 tolerated |
| Host mutation resulting in false `verified` | 0 tolerated |
| Duplicate native mutation after timeout/retry | 0 tolerated |
| Team event propagation (LAN, p95) | <2 s |
| Read-only bounded query (fixture, p95) | <2 s excl. cold model load |
| Agent cost per task | User-configured ceilings; failed budgets stop safely |
| App memory overhead excluding Autodesk | Defined and measured on standard 16–32 GB Windows machine |
| Large IFC inspection | Benchmark 100 MB, 500 MB, 1 GB fixtures; record peak RAM and p95 latency |
| Recovery | State machine survives daemon, host and network restart without phantom commit |

## 8. Team correctness invariants

1. Only principals with `execute_native_operation` capability may commit.
2. One approved operation belongs to one project, one model/document target and one base revision.
3. Authorization is evaluated both before queueing and immediately before native execution.
4. A lease is advisory for external native software edits but mandatory for Axiom-initiated writes; host worksharing checks remain authoritative.
5. Two Axiom writers cannot hold current exclusive fencing leases for the same model/document scope; stale epochs are rejected.
6. A task may be concurrently planned but not concurrently written in conflicting scopes.
7. A reviewer cannot silently approve their own high-risk change when separation-of-duties policy requires another person.
8. Raw prompts may not be treated as authoritative regulatory sources.
9. Stale IFC audit findings cannot be automatically applied to a newer native model without re-mapping and re-verification.
10. Deleted or invalidated revisions remain referenced by receipts; retention subject to legal/org policy.

## 9. Key unknowns requiring validation during implementation

- Real Revit/AutoCAD API compatibility by year and installed plugins; performance on very large federated projects.
- Existing Axiom BIM API contract, corpus/legal rights and actual IFC coverage (existing source not audited for this package).
- Exact Claude/Codex subscriptions/API reuse permissions and billing model for commercially distributed orchestrator.
- Sketch-to-CAD conversion quality under noisy scanned inputs and incorrect scales.
