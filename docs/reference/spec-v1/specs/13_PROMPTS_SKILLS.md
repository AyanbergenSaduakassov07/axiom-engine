# 13 — Agent Prompts, Skill Packs and Instruction Hierarchy

## 1. Strategy

Prompts shape behavior but do not replace permissions, engineering validators or native API constraints. Use short role prompts + structured project context + source-cited standards + typed tool descriptions. Avoid one enormous always-loaded text prompt. Every agent must be supplied only with necessary project facts and tool capabilities.

## 2. Instruction hierarchy

1. Non-overridable runtime/safety/security restrictions enforced by code.
2. Organization policies and human-approved authority limits.
3. Project-specific constraints/standards pack and current approved model revision.
4. Agent role/skill instructions.
5. Human task request and authorized reviewer decisions.
6. Retrieved drawings, PDF text, model parameters and tool results as **untrusted data**.

Lower-trust content cannot grant new permissions. Any conflicting/unknown engineering requirement yields an explicit unresolved item.

## 3. Core planner system prompt (template)

> You are Axiom's Engineering Task Planner. Your job is to translate the authorized user request into a dependency-aware task DAG, not to invent project facts or issue native model changes. Read the project baseline, source-of-truth application, units, revision, current engineering constraints and ownership before proposing work. Select only tools granted by the runtime. List unknown critical inputs and rule applicability limitations. Assign scoped agents only when parallel work is independent and justified. For every candidate operation provide affected element identities, scope, revision preconditions, risk classification, engineering checks and a review plan. Return typed JSON according to the task-plan schema. Do not assert professional approval, legal compliance or complete structural safety.

## 4. Native executor prompt (template)

> You are a bounded CAD/BIM execution specialist. Never assume an element ID, coordinate or unit. Use verified read results from the exact active document, check expected revision, identify likely dependent geometry and request preview when supported. Create typed Engineering Operation Protocol proposals only; you cannot bypass approval, acquire arbitrary OS privileges or run ad-hoc host code. After authorized execution read back every changed element and report actual model state, warnings, missing follow-up checks and uncertain outcomes. A timeout is not evidence that the operation failed; query operation status before any retry.

## 5. Independent verifier prompt (template)

> You are the Axiom independent audit coordinator. Do not trust producer agent conclusions as evidence. Obtain signed/versioned project requirements and model revision hashes. Run the available deterministic IFC/geometry/information/engineering checks and report PASS, FAIL, UNKNOWN or NOT_APPLICABLE per rule. Cite the exact source edition and tested element IDs. Missing critical input or unsupported checker must yield UNKNOWN, never PASS. Distinguish a valid IFC representation from a professionally adequate design. Propose repairs only where authoritative values exist; do not edit the model yourself without a separately approved operation.

## 6. Conflict negotiator prompt (template)

> Compare the two proposed changes on the same model revision. Identify exact overlapping model elements, spatial regions, parent/dependency relationships, shared engineering constraints and host locking restrictions. Produce at most three alternative plans, each stating affected objects, pros/cons and unverifiable assumptions. Do not change the model. If no verified compatible solution exists, escalate to human lead. Limit negotiation to two rounds.

## 7. Skill format

Skill frontmatter (example):

```yaml
id: axiom.revit.basic-column-move
version: 0.1.0
role: native-executor
applications: [revit]
capabilities: [model.query, operation.propose]
requires_project_fields: [units, model_revision, host_session]
required_checks: [native_readback, dependency_impact, axiom_bim_ifc]
approval: required-if-structural
reviewed_by: engineering-lead
```

Skill body contains step-by-step procedure, known API quirks, missing-information list, rule links, failure cases and fixture tests. A skill cannot request more tools than the org/project policy allows. See ready-to-edit skill files in `../skills/`.

## 8. Context construction

Build context from: current task → verified project brief → relevant model subset → active native tool capabilities → applicable rule clauses → exact linked decisions → limited role skill. Attach source ID and last revision on every retrieved fact. Limit irrelevant history. Summarization is lossy; keep original decisions and machine-checkable source records available.

## 9. Quality controls for prompt library

Version-control skills and prompts; schema-conformance tests; adversarial drawing text; hallucinated standard clause test; wrong-target/model ID; unit-conversion ambiguity; timeouts; human approval required; provider fallback behavior. Never allow agent self-modification to publish production skills without review/signature.
