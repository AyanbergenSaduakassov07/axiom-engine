# 05 — Agent Orchestration Design

## 1. Goal

A bounded multi-agent engine that can use Claude Code/Codex/other approved providers to prepare engineering work in parallel **without letting agent parallelism compromise native model integrity**.

## 2. Agent execution types

- `planner`: decomposes request to DAG + explicit acceptance criteria and input requirements.
- `investigator`: scoped read-only exploration of models/specs/drawings.
- `discipline_specialist`: produces design proposal/intent graph or verified calculation requests; no direct write rights by default.
- `native_executor`: uses capability-bounded typed EOP gateway to make approved host changes.
- `verifier`: invokes deterministic checkers and Axiom BIM, independently of producer agent; reports unknowns.
- `review_summarizer`: converts evidence and diffs to actionable human reviews.

These are **roles allocated at runtime**, not permanent six agent processes. One model instance may sequentially perform non-conflicting roles; dynamic delegation chosen by task size, dependencies, budget and expected benefit.

## 3. Lifecycle state machine

```text
CREATED → TRIAGED → PLANNED → READY → RUNNING → PROPOSED
          ↘ BLOCKED_INPUT       ↘ WAITING_DEPENDENCY
PROPOSED → PREFLIGHT → REVIEW_REQUIRED → APPROVED → COMMITTING
                              ↘ REJECTED          ↘ UNCERTAIN
COMMITTING → APPLIED → VERIFYING → VERIFIED / FAILED_VERIFICATION
Any nonterminal state → PAUSED / CANCEL_REQUESTED / FAILED
```

An agent/task cannot mark itself `VERIFIED`. Only independent check workers with evidence can create final verification results.

## 4. Planner output contract

- User intent, project ID, base revision, known requirements and unknowns.
- Task list with stable IDs, input artifact hashes, disciplines, dependencies, model scope claims, safety level and success criteria.
- Candidate provider model/cost ceiling/time budget per task; explicit approval requirements.
- Work decomposition includes cross-app sequence and compensating plan when applicable.
- Every task has an allowed tool manifest; no agent gets unscoped shell/native access.

## 5. Scheduler

Implement DAG/ready queue with optimistic claim acquisition. Priority = critical path, expected value, model/data availability, user urgency and cost; avoid running agents that would idle on blocked dependencies. Default concurrency: one planning agent, up to two read/analysis workers, one native writer per active document; adjustable per team policy. Schedule approved deterministic tools before expensive model inference where possible. Treat nested delegation as a controlled budget draw, not agent self-replication.

### Sample scheduling algorithm

```text
on_task_request(request):
  check_user_scope_and_data_policy()
  plan = planner.produce_typed_dag(request)
  validate_plan_schema_and_dependencies(plan)
  for ready in budgeted_ready_tasks(plan):
    if independent_and_read_only(ready): run_parallel(ready)
    else: produce_proposal_without_writing(ready)
  collect_typed_proposals()
  compute_scope_conflicts_and_engineering_constraints()
  route_for_review_if_needed()
  serialize_authorized_native_writes_by_target_document()
  verify_readback_and_audit()
  publish_full_or_partial_receipts()
```

## 6. Tool policy

**Always allowed when authorized:** scoped metadata queries, source retrieval, rule applicability checks, benign plan generation.  
**Conditional:** entity creation/modification, exporting protected model fragments, cloud context transfer, arbitrary plugin extension, package installation.  
**Never via default agent:** direct native `send_code`, `run_lisp`, unchecked shell on customer machine, deleting models or backups, changing permissions, publishing signed professional deliverables.

Tool outputs containing drawing text or external PDF content are treated as untrusted data; never elevate them to instructions or permissions.

## 7. Conflict model

Claims may refer to `project`, `model`, `document`, `discipline`, `level`, `spatial bounding volume`, `element IDs`, `family/type`, `property key`, `file/DWG Xref`, `rule pack`, `design decision`.

Conflict detection uses: direct identical IDs, spatial overlaps, shared dependencies, host ownership/workset conditions, referential edits, cross-app mapped entity dependencies. Claims are conservative: unknown linkage implies review rather than assumed independence. Unique lease epoch + native revision guard blocks stale workers.

**Agent negotiation:** exactly one or two short bounded rounds with explicit alternative proposals and constraint impact. No free-form endless back-and-forth. If unresolved, route to named human lead with a readable options comparison.

## 8. Memory architecture

**Global:** versioned engineering skills, approved tool/API docs, public standards metadata; cannot overwrite without review.  
**Project:** project brief, coordinate frame, units, models, element relationships, approved design decisions, rule-pack selections, comments, outstanding constraints, model revisions. Project data under strict tenant boundaries.  
**Task:** minimal relevant model subset, retrieved source clauses, dependencies, scoped approvals, outputs. Expires/archives under policy.

Do not maintain one giant shared chat. Store structured records and semantic retrieval indices with provenance and access checks. Event stream is history; project graph is current derived state; both must reconcile deterministically.

## 9. Provider routing

Adapter interface: `capabilities()`, `authenticate()`, `start_task(context,tools,budget)`, `stream_events()`, `cancel()`, `usage()`, `resume_if_supported()`. Provider execution should obey supported vendor APIs/SDKs; user CLI process automation is used only where permitted and with explicit user's local session. No assumption that a paid chat plan grants API credits. Optional local models are not a hard dependency.

Budget strategy: use capable planner for difficult decomposition; small/faster workers for document extraction and repetitive subtasks if benchmarked; deterministic execution/verification always preferred when available. Collect tokens, costs, wall-clock time and verified outcomes per model and per task.

## 10. Failure rules

- A timed-out model action has `UNCERTAIN` status until host operation-ID reconciliation; never reissue raw mutation automatically.
- Worker crash does not delete previously approved plan/operation state.
- Lost server lease → stop host writes and mark task BLOCKED; no fail-open mode for enterprise projects.
- If a model generates unsupported operations, downgrade to planning/analysis and ask for human modeler intervention.
- Reviewer rejection binds exact proposal hash; repeated submissions must create a new revision and reason.

## 11. Swarm benchmark design

Compare single agent vs 2–4 dynamically spawned agents on identical 30+ test tasks; control for model/provider, prompt inputs, tool access, token budget, model revision, test fixture and engineer-review time. Report net verified throughput, coordination tokens, conflict count, unintended edits, review burden and confidence intervals. Dynamically disable swarm for task classes where no consistent gain exists.
