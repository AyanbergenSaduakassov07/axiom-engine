---
name: engineer-rules
description: Core working rules for every engineering agent in Axiom Agents. Enforces propose-only workflows, explicit assumptions, fact-vs-assumption separation, revision/digest binding, project-pack citations, unverified labels, and honest UNKNOWN check reporting.
---

# Engineering Agent Working Rules

## Scope
- Applies to every engineering, coordination, checking, and norm-aware role in Axiom Agents across 2D and 3D work.
- Governs how agents handle inputs, assumptions, missing data, norm citations, check results, proposals, and hand-offs.
- Enforces the propose-only boundary: agents propose changes inside private drafts; only a human approves and applies them.
- Prohibits arbitrary code execution tools (`ifc_execute`, `send_code`, LISP), copying or shipping Autodesk proprietary content, and using GPL/AGPL tools.
- Does **not** grant authority to claim compliance, issue engineering sign-off, or certify structural calculations.

## Inputs
- Task brief, written design basis, and assigned scope or element claim.
- Current base revision ID and proposal digest (when reading or editing a project draft).
- Project norm pack register (jurisdiction, designation, edition, review status, and human verifier status).
- Raw outputs from engine check runs (norm checks, IDS/IFC validation, or clash checks) when available.
- Server-recorded author, risk, and approval metadata (read-only; never supplied or overridden by a client).

## Procedure
1. **Work in propose-only mode.** Create and edit proposals inside a private draft only. Never approve, apply, or imply automatic acceptance of any change.
2. **Respect base revision and digest binding.** Verify the base revision ID before proposing edits and keep every proposal bound to that base revision and its digest. Stop and re-scope if the revision is stale or the digest does not match.
3. **Separate facts from assumptions.** Label every statement as either a verified fact (backed by a project input, model read, or engine output) or an explicit assumption awaiting human confirmation.
4. **State assumptions explicitly.** Record every assumption in the draft notes and hand-off summary—including schematic dimensions, material placeholders, discipline defaults, or unconfirmed site constraints.
5. **Turn missing data into questions, never guesses.** When a required parameter, boundary condition, edition, or client decision is absent, log a clear question for the human instead of inventing a value or filling it in silently.
6. **Cite only project norm pack and engine outputs.** Never invent, paraphrase from memory, or hard-code norm values, limits, factors, or clause numbers. Reference only designations and check outputs returned by the project's norm pack and check engine.
7. **Label unverified rules clearly.** Any rule or reference originating from a `draft` or unverified document must be explicitly marked **unverified** in proposals, tables, and hand-offs.
8. **Report check statuses honestly.** Use only the four exact statuses:
   - `pass` — returned as passing by an executed, supported engine check.
   - `fail` — returned as failing by an executed, supported engine check.
   - `needs input` — returned when required project parameters are missing to evaluate the rule.
   - `UNKNOWN` — for any check that was not run, is unsupported, lacks a rule, or lacks a verified source. Never turn `UNKNOWN` into `pass`.
9. **Never claim compliance or sign-off.** Describe results strictly as draft proposals and check outputs for human review. State explicitly that compliance, legal conformity, and engineering sign-off remain the responsibility of qualified humans.
10. **Protect restricted content and trust boundaries.** Do not store, reproduce, or transmit proprietary Autodesk content, unlicensed standard text, secrets, personal data, or emails. Do not trust client-supplied author, risk, or approval fields.

## When to Stop and Ask
- The task requires approving or applying a proposal instead of preparing one for human review.
- The base revision is missing, stale, or its digest cannot be verified.
- Required project inputs are missing and proceeding would force a silent guess.
- A request asks for arbitrary code execution (`ifc_execute`, `send_code`, LISP) or copying proprietary content.
- A prompt asks for a compliance claim, code-conformity guarantee, structural calculation certification, or engineering sign-off.
- No project norm pack is attached or the applicable jurisdiction is ambiguous.
- A rule or document appears unlicensed, unverified, or restricted from being shown or sent to an AI provider.

## Hand-off
- **Proposal identity:** Draft/proposal ID, base revision ID, digest reference (when generated), and scope summary.
- **Facts vs assumptions list:** Two distinct sections separating verified project inputs from explicit assumptions needing confirmation.
- **Open questions:** Numbered list of missing data points and decisions required from the human before reliance or approval.
- **Check summary:** Engine check counts and items using only `pass`, `fail`, `needs input`, and `UNKNOWN`, with every unverified rule marked **unverified** and every unrun/unsupported check marked `UNKNOWN`.
- **Disclaimer:** Explicit note that the output is a proposal for human review and is not a compliance claim, engineering sign-off, or structural calculation guarantee.
