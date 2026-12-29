# 14 — Verification, Evaluation and Benchmarks

## 1. Test philosophy

Engineering model agents must be evaluated on **native model state and verified constraint satisfaction**, not generated screenshots or self-reported tool success. Synthetic fixtures test edge cases; real anonymized engineer-approved fixtures test usefulness. Source-provided competitor benchmarks are not directly comparable without consistent tasks.

## 2. Test pyramid

**Unit:** typed EOP parsing, lease epoch, revision checks, identity mapping, geometry/topology algorithms, rule applicability and pack versioning.  
**Contract:** Rust daemon ↔ team server ↔ MCP ↔ C# adapters ↔ Python IFC service; timeouts, retry semantics, malformed responses, pagination.  
**Host integration:** disposable Revit/AutoCAD fixtures on licensed Windows machines; real API transactions, viewport capture, worksharing lock errors, save/rollback.  
**Team end-to-end:** two or more human accounts, multiple workstations, independent agents, stale approvals, host shutdown and network partitions.  
**Engineering benchmark:** human-review-rated quality of bounded tasks and source-evidence completeness.

## 3. Benchmark dataset blueprint (minimum 60 tasks at launch)

| Group | Count | Examples |
|---|---:|---|
| Revit read/query | 10 | filtering elements, levels/grids, native identity, properties, warning extraction |
| Revit edits | 10 | create grid/level/wall, parameter updates, safe translation with dependent elements |
| AutoCAD operations | 10 | layer normalization, dimension insertion, block placement, aligned geometry, DXF export |
| Axiom BIM repair | 10 | missing property/classification, type mismatch, stale finding, contradictory mapping |
| Multi-human coordination | 10 | same-model collision, lease expiry, reviewer approval invalidation, cross-machine updates |
| Multi-app / drawing understanding | 10 | CAD to BIM alignment, scale ambiguity, IFC comparison, failure recovery |

Use additional adversarial fixtures with wrong unit scale, corrupt IFC, invalid DWG drawings, malformed long text, malicious PDF instructions and stale native document binding.

## 4. Evaluation rubric per task

- Ground truth model snapshot/revision and expected affected object IDs.
- Correct native operation applied? (boolean and object-level difference)
- Unintended affected objects count and side effects.
- Expected engineering constraints checked? PASS/FAIL/UNKNOWN correctness.
- Evidence includes required source and native readback?
- Final output classification: `verified success`, `safe refusal`, `partial with disclosed unknowns`, `incorrect`, `unsafe`.
- Human review minutes, number of interventions, agent count/tokens/cost, wall-clock time.

**Launch zero tolerance** for unauthorized writes, silent destructive changes and false-verified model mutations. Other metric targets must be calibrated to dataset and human baseline.

## 5. Compare agent configurations

Identical model inputs and tool privileges for: (A) one leading model, (B) one planner + one executor + verifier, (C) dynamic independent workers + verifier. Repeated randomized runs and blinded engineer review; report median/P95 cost and latency, confidence range on verified completion and conflict resolution. If multi-agent gives worse quality/cost, schedule should revert to fewer agents.

## 6. Native failure matrix

- Revit host closed after command enqueue, before native transaction.
- AutoCAD active drawing switched during preflight.
- Wrong Revit project/workset ownership, read-only family, linked file element.
- Host shows modal dialog or rejects API call.
- Team server loses network during write request and reconnects later.
- Duplicate MCP invocation with same idempotency key.
- Two model version revisions change at once.
- User revokes approval after queueing but before native execution.
- Raw code execution attempted through old upstream handler.
- Audit service fails: result must remain APPLIED_UNVERIFIED, not VERIFIED.

## 7. Performance and model sizes

Reference machine: publish exact OS, CPU, GPU, RAM, disk, Revit/AutoCAD builds and network conditions. Test 10 MB, 100 MB, 500 MB, 1 GB IFC-derived workspaces where feasible, large drawing layer counts, Xrefs and federated models. Measure viewer conversion, load, selection, query latency, incremental updates, RAM, disk cache and model-context bytes. Do not promise a 1 GB model runs smoothly until measured.

## 8. Human engineering sign-off

Engineering reviewers judge whether the generated proposal is sensible, context-aware and not overconfident; approval of a software demo is not professional certification. Explicitly separate BIM model validity, engineering design sufficiency and regulatory/contractual approval.

## 9. Release gate

All P0 tests green, independent security review on host execution, two-user cross-machine demo, at least 60 benchmark tasks with published raw result manifest, no false-success, no write bypass, documented unsupported software years, administrator install/uninstall tests and incident rollback playbook.
