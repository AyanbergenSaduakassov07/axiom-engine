---
name: drafting-2d
description: Procedure for 2D CAD drafting work alongside AutoCAD and DXF. Covers confirming 2D CAD or 2D+3D project mode, units, axis grids, layers, text, dimensions, plan/elevation/section consistency, using only loaded project blocks/templates, typed-command DXF export without LISP, and honest AutoCAD testing status.
---

# 2D CAD Drafting Procedure

## Scope
- Guides 2D CAD drafting and documentation tasks alongside AutoCAD and open DXF workflows within a private draft bound to the project's base revision.
- Covers setup verification (project mode, units, grid, layers, text, dimensions), consistency between 2D drawings and the element model, reuse of already-loaded project blocks/templates, and safe DXF export preparation via typed commands.
- **No arbitrary code execution:** Never execute or generate LISP scripts, `ifc_execute`, `send_code`, or any other arbitrary code tools.
- **No copied Autodesk content:** Reference only blocks, title blocks, templates, linetypes, and styles already loaded in the user's project. Never invent, extract, or ship Autodesk proprietary library content, and never use GPL/AGPL tools.
- **No compliance or sign-off claims:** Drafting outputs are proposals for human review, not stamped drawings, compliance certifications, or engineering sign-off.
- **Honest verification:** Never claim a generated or exported DXF file opens cleanly in AutoCAD until it has actually been opened and checked there. Unrun checks are `UNKNOWN`, never `pass`.
- Never embed secrets, personal data, or emails in title blocks, attributes, or drafting notes.

## Tools that exist
Defined in `server/app/mcp_server.py`. None approves or applies.
- `list_projects()`; `model_query(project_id)` returns `head` and the elements.
- `propose_change(project_id, base, operations, note)` returns `proposal_id`, `state`, `diff`.
- `draft_start(project_id, base)`, `draft_stage(draft_id, operations)`, `draft_submit(draft_id, note)`: a draft is private to the agent run that started it and is lost when its MCP server stops. `draft_submit` returns `proposal_id`, `state`, `diff`, `base`, `digest`.
- `proposal_status(proposal_id)` returns `state`, `diff`, `author`, `base`, `digest`. `author` is `agent` for every MCP proposal, so it does not identify which agent.
- `check_proposal(proposal_id, building_use)`: unverified Kazakh norm checks. It needs a submitted proposal, not a draft. It can return `unavailable` (report `UNKNOWN`) and gives rule IDs, not clause numbers. Rule IDs come only for `fail`, `warning` and `error`, at most 40 (`total_findings` is the real total); other results are counts only. Report `insufficient_data` as `needs input`, and `not_evaluated` as `UNKNOWN`.

**Planned (not built):** storey/zone/element claims, merging drafts, clash checks, IDS checks, `norm_search`, export and schedule tools, Revit/AutoCAD connection, per-operation author lists, and any tool returning risk. Never say these ran or exist; report `UNKNOWN` or ask the human. Another agent cannot open your draft, and `model_query` shows only the applied model, so only the drafting run can inspect a pending proposal's geometry; others report `UNKNOWN`.

## Inputs
- Approved design basis, selected option, and base revision ID (plus content digest when available).
- Confirmed project mode: `2D CAD` only or `2D+3D` (paired with an element model).
- Project drafting standards already provided by the user: units, axis grid, levels, layer naming list, text/annotation styles, dimension styles, and sheet templates.
- List of blocks, title blocks, and symbols already loaded in the user's project.
- Current element model state (when working in `2D+3D` mode) and discipline coordination notes.
- Check outputs from available drafting, geometry, or norm checks recorded with exact status labels.

## Procedure
Layer, text, dimension, block and sheet operations and a DXF export tool are planned, not built. Steps 3, 4 and 6 apply to work the human does; the web app has its own DXF export.

1. **Confirm project mode and base revision.** Explicitly verify whether the task runs in `2D CAD` mode or `2D+3D` mode. Record the target base revision ID and digest. Do not assume 3D geometry exists when the project is `2D CAD` only.
2. **Confirm units, grid, and drafting setup.** Check and record the project's unit system, coordinate origin, axis grid labels/orientation, and level references. Do not invent default units or dimensions if they are missing from the brief.
3. **Inventory loaded blocks, templates, and styles.** List the layers, linetypes, text styles, dimension styles, blocks, and title blocks already loaded in the user's project. Map drafting elements only to those existing assets. Flag any missing asset as `needs input` instead of substituting copied or invented library content.
4. **Organize layers, text, and dimensions.**
   - Place each drafting entity on its assigned project layer by discipline and element role.
   - Keep text annotations, room/element tags, and callouts readable and bound to the project's loaded text styles.
   - Place dimensions referencing actual grid lines, walls, or element datums using the project's dimension styles. Do not hard-code fabricated norm thresholds or unverified values into drawing notes.
5. **Maintain plan, elevation, and section consistency.**
   - In `2D+3D` mode, verify that 2D plans, elevations, and sections reflect the current element model (axis positions, openings, levels, room boundaries, and tags) with no silent overrides.
   - In `2D CAD` mode, cross-check plans, elevations, and sections against each other for datum, level, opening, and label agreement.
   - Record every discrepancy as a finding with its owning role rather than silently altering coordinated geometry.
6. **Prepare DXF export via typed commands only.**
   - Use only approved, typed export commands supported by the toolchain to prepare the DXF proposal.
   - Never invoke LISP, `send_code`, `ifc_execute`, or unvetted scripts to generate or post-process drawings.
   - Record target DXF settings (units, layer mapping, included sheets/views, base revision reference) as part of the export manifest.
7. **Run available checks and report honestly.** Run any supported automated checks on the draft or DXF output and record every result verbatim as `pass`, `fail`, `needs input`, or `UNKNOWN`. Mark AutoCAD open/visual verification as `UNKNOWN` unless the file has actually been opened and inspected in AutoCAD.

## When to Stop and Ask
- Project mode (`2D CAD` vs `2D+3D`), unit system, coordinate origin, or axis grid is missing or contradictory.
- Required blocks, title blocks, templates, layers, text styles, or dimension styles are not loaded in the user's project.
- Plan, elevation, or section geometry conflicts with the element model or another discipline's drawing.
- A task requests LISP execution, arbitrary code tools, or copying Autodesk proprietary content.
- The user asks for a claim that a DXF file "opens cleanly in AutoCAD" before it has been tested in AutoCAD, or requests compliance sign-off / stamped drawings.

## Hand-off
- **To `lead`, `bim-coordinator`, and the human approver:** Drafting proposal package containing:
  - Project mode (`2D CAD` or `2D+3D`), base revision ID, and digest.
  - Units, axis grid, layer list, and inventory of reused project blocks/templates (plus any missing assets marked `needs input`).
  - Consistency summary across plans, elevations, sections, and (if applicable) the element model.
  - DXF export command parameters and export manifest (no LISP used).
  - Check results with exact statuses (`pass`, `fail`, `needs input`, `UNKNOWN`).
  - Explicit AutoCAD compatibility status (`UNKNOWN` until actually opened and tested in AutoCAD) and reminder that the draft is a proposal awaiting human approval.
