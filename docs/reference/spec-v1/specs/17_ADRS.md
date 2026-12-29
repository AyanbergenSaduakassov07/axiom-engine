# 17 — Architecture Decision Records (ADRs)

Each decision status: **Accepted for design**. Revisit only with a measured reason and linked test.

## ADR-001 — Connect to existing CAD/BIM hosts, do not clone them

**Decision:** Native Revit and AutoCAD add-ins + standalone control center.  
**Rationale:** Native authoring, family and proprietary file semantics remain with Autodesk; reduced scope and faster proof.  
**Rejected:** entire Revit/AutoCAD embedded in Tauri; independent full authoring clone.  
**Consequences:** Windows native test environment, proprietary software dependency, incomplete viewer fidelity.

## ADR-002 — Hybrid interfaces on one backend

**Decision:** Desktop, native palettes and MCP call a single EOP and project service.  
**Rejected:** three tool implementations with diverging policies.  
**Consequences:** shared contract generation and independent UI permissions.

## ADR-003 — Team-first, no single-user-only architecture

**Decision:** Project/team identities, server-backed coordination/approvals, multiple human editors, per-principal audit, isolated tenant storage.  
**Rejected:** local SQLite room as sole source of truth.  
**Consequences:** additional setup, but prevents rewriting the product later to support firms.

## ADR-004 — Rust lean core with polyglot adapters

**Decision:** Rust/Tokio for orchestration; C# for Autodesk; Python/IfcOpenShell for IFC; React/Tauri for UI.  
**Rejected:** pure Rust CAD kernel, large third-party coding-IDE fork.  
**Consequences:** multiple language toolchains, need versioned cross-language contracts.

## ADR-005 — Dynamic workers, not fixed swarms

**Decision:** Planner chooses bounded worker DAG; verifier independent, strict budget and scope.  
**Rejected:** always-on 12-agent architecture.  
**Consequences:** task complexity estimator and baseline evaluation necessary.

## ADR-006 — Typed EOP, no default arbitrary host code

**Decision:** native writes via typed operations with document binding, revision, approval, lease epoch and readback.  
**Rejected:** unrestricted `send_code_to_revit`/`dwg_send_code` exposed to LLM.  
**Consequences:** slower addition of exotic operations, but reliable policy and testability.

## ADR-007 — Read-many, write-lane per authoritative document

**Decision:** concurrent reasoning and read-only preparation; guarded native writes serialized per document/session; proposal branches allowed.  
**Rejected:** multi-agent free writes to same Revit/DWG model.  
**Consequences:** throughput bound by native application; safe scale via independent model partitions.

## ADR-008 — External engineering verification

**Decision:** Axiom BIM and deterministic checks, plus four-state verdicts.  
**Rejected:** LLM self-grading of compliance.  
**Consequences:** source rules, model mappings, check coverage and human review must be maintained.

## ADR-009 — Server PostgreSQL, local SQLite

**Decision:** PostgreSQL for multi-team projects/event sequences/approvals, object store for artifacts; SQLite local cache/offline drafts.  
**Rejected:** Git-only model history, universal SQLite team source, early Kafka/Redis.  
**Consequences:** self-host support needed, operational DB backups/restore.

## ADR-010 — Controlled cloud usage

**Decision:** local native operations, external inference only under project/provider policy with minimal context; on-prem deployment path.  
**Rejected:** mandatory vendor-hosted raw model synchronization.  
**Consequences:** some hosted AI convenience deferred; enterprise viability improves.

## ADR-011 — Proprietary Axiom commercial code, permissive dependencies

**Decision:** own core proprietary; use MIT/Apache deps and reviewed LGPL-compatible linking; keep source attribution.  
**Rejected:** incorporation of uncertain-license drawing recognition and AGPL viewers without agreement.  
**Consequences:** SBOM, license reviews and source obligations before release.

## ADR-012 — V1 Revit and AutoCAD narrow parity

**Decision:** both connectors from beginning with common operation contract, not identical feature breadth.  
**Rejected:** full Revit support first then indefinitely defer AutoCAD, or promise every host operation.  
**Consequences:** two separate licensed native test tracks; explicit capability matrix.
