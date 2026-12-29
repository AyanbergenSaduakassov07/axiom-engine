# Spec validation (2026-12-29)

**Verdict: the direction is sound; it cannot be executed as written.** Fix the points below, then build.

## Checked and correct
- All 12 GitHub repos checked exist and are not archived. Licences match the spec's claims. `floorplan2ifc` has no licence.
- The 6 cited file SHAs checked (rvt-mcp, dwg-mcp, AgentMash, floorplan2ifc) match the current files.
- The core safety rules (typed operations, approval bound to revision, no raw host code, UNKNOWN is never PASS) are right.

## Problems
1. **No native test environment.** This machine is an Apple M5 Mac with no .NET and no Windows VM. Sprint Zero and the launch gate need licensed Windows Revit and AutoCAD. An Autodesk education licence forbids commercial use ([terms](https://www.autodesk.com/company/terms-of-use/en/offering-types-and-benefits)). Routes: a pilot firm's workstation, ADN membership, or APS Automation API.
2. **Scope is a five-person plan.** Rust daemon and server, two C# add-ins, Tauri UI, Python worker, viewer, MCP.
3. **It ignores what Axiom BIM already has:** login, project roles, typed IFC edits, propose/approve/apply/undo, stale detection, re-audit (`src/axiom/services/edits.py`, `src/axiom/edit/`).
4. **The operation schema is unsafe.** Run against `contracts/engineering-operation.schema.json`: a write that declares `risk: read-only`, `approval.required: false` and a text value for a distance validates. Also:
   - `parameters` is an untyped object, so operations are not typed.
   - `risk`, `approval.required`, `author_principal`, `initiating_user` come from the client; the server must set them.
   - No operation hash or lease epoch, although spec 02/03 require them.
   - `audit.findings`, `drawing.inspect`, `operation.rollback_request`, `operation.status` are in spec 09 but not in the enum.
5. **Three different status vocabularies** (PRD NFR, spec 05, spec 09). Keep spec 09's.
6. **Live revision is undefined.** Revit's document version moves on save, not on each edit (from API knowledge, not tested). The add-in needs its own change counter from `DocumentChanged`.
7. **Grant signing is unspecified.** The add-in must verify approval grants; no key scheme is given.
8. **Provider auth shapes the harness.** Offering claude.ai login or using the Agent SDK with a subscription is not allowed. Running the user's own unmodified Claude Code, which they sign into, is allowed with conditions ([terms](https://code.claude.com/docs/en/legal-and-compliance)). Codex has tighter limits for paid products. See PLAN.md.
9. **Chat-to-Revit is no longer a differentiator.** Autodesk ships [Revit MCP servers](https://help.autodesk.com/view/ADSKMCP/ENU/?guid=ADSKMCP_RevitMcp_revit_mcp_server_html) with write tools (technical preview, 2027.2+) and an in-product Assistant. The edge has to be team approval, independent audit and receipts.

## Not checked
Upstream adapter source code and dependencies, Windows behaviour, whether OpenAI allows a paid product to start a user's own Codex CLI, Kazakhstan standards sources, market claims.
