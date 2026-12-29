# 19 — Risks, Counterarguments, Failure Modes and Kill Criteria

## 1. Product risks

| Risk | Severity | Mitigation |
|---|---|---|
| Autodesk ships equivalent multi-agent workflow | High | Differentiate on cross-app team coordination + verified engineering rule packs; integrate first-party MCP if advantageous |
| Multi-agent overhead destroys value | High | Single-agent baseline, dynamic scheduler, measurable task classes, hard budget stop |
| Sketch generation oversells accuracy | High | Beta-only, measured unit/scale confidence, human review and unsupported-input refusal |
| BIM audit incorrectly described as total regulatory compliance | Critical | Four-state check verdicts, coverage indicators, human engineering review and source provenance |
| Native Revit/DWG corruption due to automation | Critical | Disposable fixture testing, exact-target guard, backups, native transactions, limited write set, readback |
| Simultaneous human/model edits cause conflicts | Critical | Axiom lease+revision, native worksharing respect, one writer per DWG, no fail-open writes |
| Third-party native bridge exposes C# scripting | Critical | Host-level code path disabled, independent code audit, typed allowlist only |
| Company becomes dependent on unofficial provider subscription hacks | High | Provider-compliant auth; BYO API fallback; multi-provider abstraction |
| Team server adds operational complexity | Medium | Simple Axum/Postgres stack, self-host compose, no early Kafka |
| Standards pack becomes legal/maintenance burden | High | Narrow scope, verified sources, versioning, qualified rule reviewers and license rights |
| Licensing conflict in OSS dependencies | High | SBOM, legal review, permit only approved components in proprietary distribution |
| Viewer doesn't match native Revit | Medium | Clearly label independent preview; native app authoritative; selection sync and stable model revision |

## 2. Strategic stress test

Axiom loses differentiation if it is merely an MCP router with prompt templates. Proprietary durable advantage requires reliable engineering identity mapping, model-change audit receipts, independently executable and sourced rule logic, per-team collaboration state, and benchmarked orchestration quality. If those fail in pilot, reduce scope to focused Axiom BIM auto-repair plus native bridge rather than continuing a broad harness.

## 3. Kill/pivot criteria (proposed)

- **Native adapter reliability:** if guarded Revit/AutoCAD changes cannot be implemented reproducibly and safely on licensed pilot host versions after structured feasibility testing, pivot to read-only and audit-assistance features pending reliable execution path.
- **Economic benefit:** if dynamic multi-agent execution fails to outperform controlled single-agent alternatives by customer-valued measures, disable default swarm and position as optional.
- **Customer demand:** if fewer than a meaningful fraction of pilot teams repeat verified tasks weekly and reviewers see more work than saved, narrow use cases to high-volume, low-risk automations.
- **Compliance credibility:** if a proposed national rules pack lacks verified source/edition and reviewer signoff, do not ship compliance claims; provide only transparent model-data checks.
- **Privacy:** if a supported cloud provider/model flow cannot meet customer data controls, do not enable it for sensitive projects.

## 4. Counterarguments to founder assumptions

**'Swarms are always faster.'** False: more agents can increase coordination cost and introduce conflicts. Use independent read/analysis subtasks and bounded conflict resolution.  
**'Rust means large models will be fast.'** Language alone does not solve geometry, host API latency, model indexing and rendering. Benchmark high-level operations and cache intelligently.  
**'We can run Revit as a sandbox plugin.'** Revit is a licensed native application; we can run a native add-in and mirror/model viewer, not freely embed it like a UI library.  
**'One knowledge base knows all codes.'** Standards are jurisdiction/version/project-specific and often require inputs/professional judgment; use source-backed executable checks.  
**'IFC can recreate a fully editable Revit model losslessly.'** No guaranteed semantic/parametric equivalence; use native Revit adapter for native RVT authorship.

## 5. Unresolved external validations (not product indecision)

Licenses and submodules for each exact upstream commit; Autodesk host-version test matrix; existing Axiom BIM source integration; provider commercial usage; authentic currently applicable Kazakhstan standards pack. These are implementation/legal verifications, not a request for further founder decisions.
