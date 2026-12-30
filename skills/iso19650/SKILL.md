---
name: iso19650
description: Procedure for open BIM information management aligned with ISO 19650 concepts. Covers project information requirements, naming and revision discipline, Common Data Environment states, base revision and digest tracking, proposal vs approved states, and pairing with buildingSMART IDS and IFC validation.
---

# ISO 19650 Information Management Procedure

## Scope
- Guides information management workflow for Axiom Agents projects aligned with ISO 19650 concepts and open BIM standards (IFC and buildingSMART IDS).
- Covers defining project information requirements, naming and revision discipline, conceptual Common Data Environment (CDE) state transitions, base revision and digest binding, and separating agent proposals from human-approved records.
- Applies to project briefs, design bases, private drafts, merged proposals, and IFC/IDS exchange checks.
- **No compliance certification:** Agents do not certify ISO 19650 compliance, contractual conformance, or information delivery sign-off.
- **No copied standard text or clause numbers:** Do not reproduce ISO text, quote clause numbers, or assert project-specific naming templates or revision codes as standard law.
- **Human approval only:** Agents propose information updates and state transitions; only a human approves and applies them. Never execute arbitrary code (`ifc_execute`, `send_code`, LISP) or rely on GPL/AGPL tools.
- Never include secrets, personal data, emails, or Autodesk proprietary content in information containers or metadata.

## Inputs
- Project brief, written design basis, and any client-provided Exchange Information Requirements (EIR) or BIM Execution Plan (BEP).
- Project-specific container naming and revision convention agreed by the human team (if defined).
- Current base revision ID and content digest for the project model or document set.
- Draft/proposal metadata including server-recorded author, risk level, and approval state.
- Available buildingSMART IDS specifications and IFC export files (when open BIM validation is in scope).
- Project check outputs (IDS, IFC schema, or norm checks) recorded with exact status labels.

## Procedure
1. **Confirm information requirements.** Identify which project information requirements apply to the current task: purpose of the exchange, responsible role, required deliverables, file formats (such as IFC, DXF, or PDF), and human approval milestones. Record missing requirements as open questions instead of inventing contractual rules.
2. **Adopt the project naming and revision convention.** Use only the naming, metadata, and revision scheme explicitly agreed for this project. Do not invent a numbering pattern and present it as an ISO requirement. Flag unnamed or inconsistently named containers for human confirmation.
3. **Track conceptual CDE states.** Keep each information container clearly separated by lifecycle state:
   - **Work in Progress (WIP):** Private agent drafts and uncoordinated discipline work.
   - **Shared:** Coordinated drafts or merged proposals ready for multi-discipline review or human inspection.
   - **Published:** Information explicitly approved and released by a human for downstream use.
   - **Archive:** Superseded revisions retained for audit history and traceability.
   Never represent an agent draft or proposal as Shared, Published, or approved unless the human or server state confirms that transition.
4. **Bind every proposal to base revision and digest.** Before proposing changes, record the target base revision ID and content digest. When a draft is updated or merged, carry forward the server-recorded author, risk level, and approval state. If the base revision is stale or the digest does not match, stop and refuse to proceed.
5. **Separate proposal from approved state.** Label every agent output as a **proposal** awaiting human review. Only a human can approve a proposal, apply it to the baseline, or promote a container to a published state. Do not trust client-supplied author, risk, or approval fields.
6. **Pair with open BIM validation (IFC and IDS).** Where an IFC model and buildingSMART IDS specification are available:
   - Run automated schema and IDS checks against the exported container.
   - Record every check outcome verbatim using only these statuses: `pass`, `fail`, `needs input`, or `UNKNOWN`.
   - Treat any unrun, skipped, or unsupported check as `UNKNOWN`, never `pass`.
   - Link each `fail` or `needs input` result to the affected element or information container and owning role.
7. **Maintain traceability and change log.** Record what changed, why it changed, which base revision it started from, which digest it carries, and which open questions remain before human release.

## When to Stop and Ask
- Project information requirements, exchange purpose, or responsible approval roles are missing or contradictory.
- No project naming or revision convention has been confirmed by the human team.
- A proposal references a stale base revision, a mismatched digest, or unverified server metadata.
- The user asks an agent to certify ISO 19650 compliance, approve/publish a container, or quote ISO standard text or clause numbers.
- An IDS specification or IFC schema check cannot run or is unsupported, and a stakeholder requests a `pass` status anyway.
- Proprietary content, personal data, emails, or secrets are found in container metadata or exchange packages.

## Hand-off
- **To `lead`, `bim-coordinator`, and the human approver:** Structured information management summary containing:
  - Conceptual CDE state of each container (WIP, Shared, Published, Archive) and confirmation that agent outputs remain proposals.
  - Base revision ID, digest, and server-recorded author/risk/approval metadata status.
  - Naming and revision convention check notes (flagging any missing project convention).
  - Open BIM check summary (IFC/IDS) with exact statuses (`pass`, `fail`, `needs input`, `UNKNOWN`) and affected container/element references.
  - Open questions and missing requirements requiring human decision.
  - Explicit note that this summary is not an ISO 19650 compliance certificate or approval.
