---
name: eurocode
description: Procedure for working with Eurocode packs and national annexes in a jurisdiction-aware Axiom Agents workflow. Enforces national-annex selection, register verification, licensed sources, engineer-owned structural calculations, and UNKNOWN honesty.
---

# Eurocode & National Annex Procedure

## Scope
- Guides agents when a project uses Eurocodes and their applicable national annex within Axiom Agents' jurisdiction-aware workflow.
- Applies solely to process, source verification, scoping, and reporting.
- Works strictly inside the propose-only workflow: agents propose; only a human approves and applies. No arbitrary code execution (`ifc_execute`, `send_code`, LISP).
- Does **not** list Eurocode part numbers, numeric factors, limits, dimensions, loads, clause numbers, or copied standard text.
- Does **not** perform structural calculations—structural analysis and calculations are out of scope for agents and owned by a licensed engineer.
- Does **not** authorize claiming compliance, engineering sign-off, or structural calculation guarantees.
- Does **not** copy or ship Autodesk content or use GPL/AGPL tools.

## Inputs
- Written design basis specifying the project country/jurisdiction and whether a national annex applies.
- Project norm pack register listing document designations, editions, amendments, national annex reference, legal status, licensing status, and human verifier status.
- Confirmation that licensed/approved sources are available for reading, display, and AI-provider processing.
- Raw check-engine outputs (when executed on a proposal bound to a base revision and digest).

## Procedure
1. **Confirm the applicable country and national annex.** Never assume a default country or a generic national annex. Check the design basis and project register for the exact jurisdiction and corresponding national annex; if unstated, record it as missing input and stop before applying jurisdiction-dependent rules.
2. **Verify edition and legal status in the project register.** Inspect the project register for the stated edition, amendment status, legal adoption status, and human verification status. Label any document that is `draft`, unverified, or awaiting catalogue confirmation as **unverified**.
3. **Use only licensed and approved project sources.** Confirm that the project holds permission to store, display, and send any referenced text to an AI provider. Do not quote, reconstruct, or supply Eurocode text, part numbers, factors, or values from model memory.
4. **Separate modelling from structural calculation.** Keep all structural analysis, load combinations, member sizing, reinforcement design, and resistance/stability calculations explicitly out of scope for agents and assigned to a licensed structural engineer.
5. **Run available checks within revision binding.** Execute only supported project checks on proposals bound to a base revision and digest. Report every outcome with the exact statuses: `pass`, `fail`, `needs input`, or `UNKNOWN`.
6. **Report `UNKNOWN` when rules or annexes are absent.** If an applicable rule, national annex, edition confirmation, or licensed source is missing or unsupported by the check engine, mark the item `UNKNOWN`—never substitute a value from memory or treat the item as `pass`.
7. **Flag missing data and cross-jurisdiction conflicts.** Where a project mixes international packs with national editions or national annexes, record any conflict or ambiguity as an open question for the human and licensed engineer to resolve.

## When to Stop and Ask
- The project country/jurisdiction or applicable national annex is not confirmed in the design basis.
- The edition, amendment, or legal status is absent or unverified in the project register.
- No licensed or approved source is confirmed, or permission to send text to an AI provider is unclear.
- The task asks an agent to supply Eurocode part numbers, numeric factors, limits, or clause numbers from memory.
- The task asks an agent to perform structural calculations, certify capacity, claim compliance, or issue engineering sign-off.
- A required national annex or rule is absent from the project pack and cannot be evaluated.

## Hand-off
- **Jurisdiction & annex confirmation:** Country/jurisdiction and national annex recorded from the design basis (or flagged as missing).
- **Register & licence status:** Edition, legal status, verification status (`verified` vs **unverified**), and confirmation of licensed/approved project sources.
- **Check summary:** Engine check results using only `pass`, `fail`, `needs input`, and `UNKNOWN` (with absent rules or national annexes explicitly reported as `UNKNOWN`), tied to the proposal's base revision ID and digest.
- **Engineer ownership note:** Explicit list of structural calculations and verification decisions reserved for a licensed engineer.
- **Open questions & disclaimer:** Missing inputs requiring human resolution, plus a reminder that agents only propose and never issue compliance claims, engineering sign-off, or structural calculation guarantees.
