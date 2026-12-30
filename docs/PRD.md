# PRD: Axiom Agents (v3, 2026-12-30)

Positioning and ambition: [VISION.md](VISION.md). Order of work: [PLAN.md](PLAN.md).

## Problem
Modelling and drawing by hand is repetitive and slow. Current AI assistants work one request at a time, often inside one vendor's tool and model, and give little control over what changed.

## Product
An agentic modelling layer for building engineers. A person describes what to build; their own agents, run by Orca, prepare the changes in a sandbox; the person sees them in 2D or 3D and approves. The project starts as **2D CAD, 3D BIM or both**, over one model. Results go to Revit and AutoCAD: IFC and DXF now, DWG and RVT later.

## Users
| User | Wants |
|---|---|
| Civil/architecture student or solo designer (no Revit needed) | A building model from a description |
| BIM technician / coordinator (primary paying user) | Repetitive modelling and data work done, with control |
| Engineering lead | See and approve what changed, by whom |

Pilot market: Kazakhstan and CIS design firms. These are assumptions until tested (`DISCOVERY.md`).

## Competitors
See [VISION.md](VISION.md).

## Features
Stage numbers below are from the first plan and are kept as history; current order is in `PLAN.md`. F1-F5 and F6 are built, plus DXF/CSV export and IFC/DXF import. New: 2D drafting (lines, layers, text, dimensions) and the 2D/3D choice at project start.

| ID | Feature | Early stage number |
|---|---|---|
| F1 | Projects with revision history and IFC download (IFC and DXF import come in as a proposal) | 1 |
| F2 | MCP tools: inspect, query, create/edit walls, slabs, openings, spaces, levels, properties | 1 |
| F3 | Proposals with diff, approve, reject, undo, stale detection, receipt | 1 |
| F4 | Browser 3D view with before/after highlighting; download IFC | 1-2 |
| F5 | Attach your own agent (MCP) | 1 |
| F6 | Launch your agent: chat, live events, cancel, usage (built in-app; moves to Orca) | 3 |
| F7 | Cloud Revit export (`.rvt`) | 4 |
| F8 | Parallel agents with private drafts, one combined proposal, reviewer agent (on Orca) | 3 |
| F9 | Project knowledge (standards, preferences) and attachments | 6 |
| F10 | PDF/DXF plan to model with human review | 6 |
| F11 | Team: members, roles, comments, review queue, audit log | 7 |
| F12 | Live Revit add-in, then AutoCAD | 8 |
| F13 | Installer / desktop app, Axiom BIM check integration | 9 |

Also required (owner, 2026-12-29): project norm packs with cited checks (`NORMS.md`), a team server with roles and review (later), and controls familiar to Revit, AutoCAD and Blender users.

## Not doing
A Revit or CAD replacement; copying Autodesk family content; engineering sign-off or code-compliance claims; reselling model usage; scanned or hand-sketch recognition as a promise.

## Success
- Stage 1: from your own Claude Code, "build a two-room house" gives a valid IFC after approval, in under 10 minutes from install.
- Eval pass rate and unintended-change count per `EVALS.md`; zero unapproved writes.
- Pilot: an engineer repeats a real task weekly and says it saves time (measured, not guessed).

## Open questions
Pricing; written vendor answers on subscription use in a paid product; Windows test machine; product name clearance.
