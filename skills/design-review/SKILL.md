---
name: design-review
description: Procedure for structured multi-discipline design review of a brief, design basis, options, or merged draft. Checks alignment with brief and design basis, separates assumptions from facts, identifies cross-discipline clashes and interfaces, audits norm check citations and UNKNOWN labels, enforces reviewer independence, and outputs a prioritized findings table for human decision.
---

# Multi-Discipline Design Review Procedure

## Scope
- Guides structured, read-only multi-discipline review of a project brief, design basis, option comparison, or merged draft before it proceeds to the next gate or human approval.
- Evaluates completeness against the brief and design basis, clarity between facts and assumptions, cross-discipline clashes and interface gaps, integrity of norm/IDS check citations and `UNKNOWN` statuses, and reviewer independence.
- **Independence Rule (Hard Requirement):** When acting as the final reviewer for a package or merged draft, **never review your own work**. If this agent instance authored, drafted, coordinated as `lead`, or merged any operation under review, stop immediately and escalate for a different agent instance.
- **Human decision only:** Reviewers produce findings and recommendations; they do not edit geometry, approve proposals, apply changes, or certify compliance or engineering sign-off.
- **No arbitrary code or fabricated norms:** Do not execute arbitrary code (`ifc_execute`, `send_code`, LISP), quote norm values or clause numbers from memory, or turn unrun/unsupported checks into `pass`.
- Check statuses must be one of `pass`, `fail`, `needs input`, `UNKNOWN`, except that a `warning` or `error` the engine returned is kept as is.
- Never copy or ship Autodesk content, GPL/AGPL tools, secrets, personal data, or emails in review records.

## Tools that exist
Defined in `server/app/mcp_server.py`. None approves or applies.
- `list_projects()`; `model_query(project_id)` returns `head` and the elements.
- `propose_change(project_id, base, operations, note)` returns `proposal_id`, `state`, `diff`.
- `draft_start(project_id, base)`, `draft_stage(draft_id, operations)`, `draft_submit(draft_id, note)`: a draft is private to the agent run that started it and is lost when its MCP server stops. `draft_submit` returns `proposal_id`, `state`, `diff`, `base`, `digest`.
- `proposal_status(proposal_id)` returns `state`, `diff`, `author`, `base`, `digest`. `author` is `agent` for every MCP proposal, so it does not identify which agent.
- `check_proposal(proposal_id, building_use)`: unverified Kazakh norm checks. It needs a submitted proposal, not a draft. It can return `unavailable` (report `UNKNOWN`) and gives rule IDs, not clause numbers. Rule IDs come only for `fail`, `warning` and `error`, at most 40 (`total_findings` is the real total); other results are counts only. Report `insufficient_data` as `needs input`, and `not_evaluated` as `UNKNOWN`.

**Planned (not built):** storey/zone/element claims, merging drafts, clash checks, IDS checks, `norm_search`, export and schedule tools, Revit/AutoCAD connection, per-operation author lists, and any tool returning risk. Never say these ran or exist; report `UNKNOWN` or ask the human. Another agent cannot open your draft, and `model_query` shows only the applied model, so only the drafting run can inspect a pending proposal's geometry; others report `UNKNOWN`.

## Inputs
- Review target and stage: project brief, written design basis, design options, or merged draft / proposal package.
- Server-recorded metadata, from `proposal_status` (`author`, `base`, `digest`, `state`; no risk or per-operation authors).
- Original user brief, decision log, and assumptions register.
- Discipline inputs and coordination notes (architectural, structural, MEP, fire/accessibility, quantities, 2D drafting as applicable).
- Clash report (planned, not built) or manual interface notes and raw automated check outputs (`check_proposal`; IDS/IFC and drafting checks: planned, not built).
- Project norm pack register indicating document edition, status, and verification state.

## Procedure
1. **Verify independence and review boundary.** Confirm the review stage (brief, design basis, options, or merged draft). When performing final review on a merged draft or proposal package, compare this reviewer's identity against all server-recorded authors and the merge/lead agent. Stop and report a conflict of interest if any overlap exists.
2. **Verify revision and digest binding (for drafts/proposals).** Confirm the package references the current base revision and carries a valid content digest. Flag stale revisions, altered digests, or missing server metadata as blockers.
3. **Review against the brief and design basis.** Check that every stated objective, constraint, deliverable, and human-selected option is addressed. Flag scope drift, omitted requirements, or decisions made without a recorded human choice.
4. **Separate assumptions from facts.** Audit key parameters, constraints, and inputs across the package. Verify that confirmed facts trace to user input or tool output, while unverified assumptions, placeholders, and missing data are explicitly labeled as assumptions or `needs input` rather than stated as confirmed fact.
5. **Check cross-discipline clashes and interfaces.** Inspect spatial and functional interfaces between disciplines (for example: architectural layout vs structural elements and openings, MEP routing/shafts vs structure and ceilings, egress routes vs partitions and doors, 2D drawings vs 3D element model). Log unresolved overlaps, missing hand-off notes, and uncoordinated assumptions.
6. **Audit norm check citations and `UNKNOWN` labels.**
   - Verify every reported check result originates from an actual tool or engine run.
   - Confirm each status is `pass`, `fail`, `needs input`, `UNKNOWN`, or an engine `warning`/`error`.
   - List every norm `fail` or `error` as a `blocker` finding shown to the human; such a package is not `READY FOR HUMAN APPROVAL`. Keep the engine's `warning`, `error` and `unavailable` as returned, and report `unavailable` as `UNKNOWN`.
   - Confirm every cited check points to a valid project norm pack reference or source document, and flags results from unverified or draft sources honestly.
   - Reject any claim that marks an unrun, skipped, or unsupported check as `pass`, or asserts compliance, structural calculation guarantees, or AutoCAD/Revit open-ability without testing.
7. **Check safety and content boundaries.** Confirm no proprietary Autodesk content, GPL/AGPL code, arbitrary code execution requests, secrets, personal data, or copied standard text appear in the package.
8. **Compile prioritized findings table.** Group and order findings by severity:
   - `blocker` (independence breach, stale revision, altered digest, fabricated `pass`, safety invariant violation, or missing critical evidence),
   - `major` (material mismatch with brief/design basis, unresolved cross-discipline clash, unlabeled assumption affecting design, or missing required check),
   - `minor` (documentation gap, naming inconsistency, or clarity improvement).
   Assign each finding an owning role and concrete required action for human decision.

## When to Stop and Ask
- **Conflict of interest:** This agent instance authored, led, or merged any part of the package during a final review.
- Base revision ID, content digest, or server-recorded author list is missing or unverifiable for a proposal review.
- Raw check outputs are absent, yet the package asserts `pass` or compliance results.
- Resolving a finding requires a policy decision, scope change, norm-text permission, or engineering judgment reserved for a qualified human.
- The reviewer is asked to modify the model directly, execute arbitrary code, approve a proposal, or apply changes.

## Hand-off
- **To `lead` and the human decision-maker:** Structured design review report containing:
  - Review scope, target artifact, base revision ID, and digest (when applicable).
  - Independence confirmation (explicitly stating reviewer identity vs package authors when acting as final reviewer).
  - Summary verdict recommendation: `READY FOR HUMAN APPROVAL` | `CHANGES REQUESTED` | `BLOCKED`.
  - Prioritized findings table with columns: `Priority` (`blocker` / `major` / `minor`), `Area / Discipline`, `Finding`, `Evidence / Citation`, `Status` (`pass` / `fail` / `needs input` / `UNKNOWN`), `Owning Role`, and `Required Action`.
  - Consolidated list of open assumptions, `needs input` items, and `UNKNOWN` checks requiring human attention.
  - Explicit reminder that this review does not constitute approval, compliance certification, or engineering sign-off.
