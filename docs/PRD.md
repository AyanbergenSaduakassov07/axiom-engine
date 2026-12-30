# PRD: Axiom Agents (v4, 2026-12-30)

Positioning and ambition: [VISION.md](VISION.md). Product design: [PRODUCT_DESIGN.md](PRODUCT_DESIGN.md). Order of work: [PLAN.md](PLAN.md).

## Problem
Modelling and drawing by hand is repetitive and slow. Current AI assistants work one request at a time, often inside one vendor's tool and model, and give little control over what changed.

## Product
An agentic modelling layer for building engineers, built as an Orca fork (**Axiom Agents**) paired with our engine outside the agents' sandbox. A person briefs a team of agents (`lead`, `architect`, `structural`, `mep`, `fire-accessibility`, `bim-coordinator`, `quantity-surveyor`, and an independent `checker`); the team writes a design basis, offers options, works in private drafts by storey or zone, merges, runs clash and norm checks, and submits one checked proposal for human approval. Results go to Revit and AutoCAD: IFC and DXF today, typed-command add-ins on Windows (and/or cloud `.rvt`) later.

## Users
| User | Wants |
|---|---|
| BIM technicians and small design firms in Kazakhstan (primary hypothesis — **untested**) | Repetitive modelling, checking, and quantity work done with control |
| Civil/architecture student or solo designer (no Revit needed) | A building model from a description (IFC/DXF) |
| Engineering lead | Written design basis, decision log, exact before/after diff, and one approval gate |

First job to validate in five interviews (**untested**): a plan or brief to a checked model with quantities. Business model hypothesis (**untested**): subscription per seat while users bring their own AI plan (requires vendors' written terms first). See [PRODUCT_DESIGN.md](PRODUCT_DESIGN.md) and `DISCOVERY.md`.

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
| F12 | Live Revit add-in (adapted from `bimwright/rvt-mcp`, Apache-2.0, no code exec), then AutoCAD add-in (`puran-water/autocad-mcp`, MIT, no LISP), reached only through the engine on Windows | 8 |
| F13 | Installer / desktop app, Axiom BIM check integration | 9 |

Also required (owner, 2026-12-29 / 2026-12-30):
- Role skills under [`../skills/`](../skills/) for `lead`, `architect`, `structural`, `mep`, `fire-accessibility`, `bim-coordinator`, `quantity-surveyor`, and an independent `checker` that never reviews its own work.
- Project norm packs per jurisdiction (register with edition/status/verifier, rules as code, IDS files, tests) with cited checks (`pass`, `fail`, `needs input`, `UNKNOWN`) per [NORMS.md](NORMS.md).
- Team flow: brief → design basis → options → human picks → private drafts by storey/zone → merge → clash & norm checks → checker → one approval.
- Keep Orca's design language with added Axiom panes; keep Lovecast's MIT copyright notice when forking Orca.

## Not doing
A Revit or AutoCAD replacement; copying or shipping Autodesk family/block/template content; GPL/AGPL tools or dependencies; arbitrary code execution (`ifc_execute`, `send_code`, LISP); engineering sign-off, structural calculations, or code-compliance claims; reselling model usage; scanned or hand-sketch recognition as a promise.

## Success
- Rebrand and safety gate: Orca fork builds, runs, shows no visible "Orca", and removes LGPL HEIC and Agent SDK chats.
- Engine isolation: an agent can propose but cannot approve or apply; zero unapproved writes.
- Team flow: one brief produces one checked proposal with design basis, decision log, independent checker report, and cited norm results (`UNKNOWN` where unrun/unsupported).
- Pilot: an engineer repeats a real task weekly and says it saves time (measured, not guessed).

## Open questions
- Subscription pricing and written vendor answers on using users' own AI plans in a paid product (**untested**).
- Product name "Axiom Agents" trademark clearance (**untested**).
- Written permission to store, show, and send norm texts to AI providers (**untested**).
- Who provides a Windows test machine for Revit/AutoCAD add-ins, and who verifies norm rules.
- Repository stays private until the rebrand is complete; internal Orca identifiers stay unchanged (defaults in [PRODUCT_DESIGN.md](PRODUCT_DESIGN.md)).
