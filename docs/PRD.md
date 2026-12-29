# PRD: Axiom Agents (v2, 2026-12-29)

## Problem
Modelling and drawing work is repetitive and slow. Current AI assistants work one request at a time, use the vendor's model and billing, and give little control over what changed.

## Product
A workspace where a person describes what to build, their own agents (Claude Code, Codex, others) prepare the changes, the person sees them in 3D and approves. Later the same loop drives real Revit and AutoCAD.

## Users
| User | Wants |
|---|---|
| Civil/architecture student or solo designer (no Revit needed) | A building model from a description |
| BIM technician / coordinator (primary paying user) | Repetitive modelling and data work done, with control |
| Engineering lead | See and approve what changed, by whom |

Pilot market: Kazakhstan and CIS design firms. These are assumptions until tested (`DISCOVERY.md`).

## Competitor
[ArchiLabs](https://archilabs.ai/): Desktop agent in Revit 2023-2027 and AutoCAD (from $19/month plus credits) and a browser design Studio. PDF to model, PDF to family, screen-recording briefs, markups, layered team knowledge, many integrations. Publishes no open source.

Our intended edge (not advertised on their pages; verify before claiming): bring your own agent; parallel agents with review; preview, approval and receipt for every change; works without Revit, on a Mac; Russian and Kazakh; independent checking with Axiom BIM later.

## Features
| ID | Feature | Stage |
|---|---|---|
| F1 | Projects with revision history and IFC download (importing existing IFC is not yet supported) | 1 |
| F2 | MCP tools: inspect, query, create/edit walls, slabs, openings, spaces, levels, properties | 1 |
| F3 | Proposals with diff, approve, reject, undo, stale detection, receipt | 1 |
| F4 | Browser 3D view with before/after highlighting; download IFC | 1-2 |
| F5 | Attach your own agent (MCP) | 1 |
| F6 | Launch your agent inside the app: chat, live events, cancel, usage | 3 |
| F7 | Cloud Revit export (`.rvt`) | 4 |
| F8 | Task board, parallel agents, claims, reviewer agent | 5 |
| F9 | Project knowledge (standards, preferences) and attachments | 6 |
| F10 | PDF/DXF plan to model with human review | 6 |
| F11 | Team: members, roles, comments, review queue, audit log | 7 |
| F12 | Live Revit add-in, then AutoCAD | 8 |
| F13 | Installer / desktop app, Axiom BIM check integration | 9 |

Also required (owner, 2026-12-29): project norm packs with cited checks (`NORMS.md`), a team server with roles and review (`ORCHESTRATION.md`), and controls familiar to Revit, AutoCAD and Blender users.

## Not doing
A Revit or CAD replacement; copying Autodesk family content; engineering sign-off or code-compliance claims; reselling model usage; scanned or hand-sketch recognition as a promise.

## Success
- Stage 1: from your own Claude Code, "build a two-room house" gives a valid IFC after approval, in under 10 minutes from install.
- Eval pass rate and unintended-change count per `EVALS.md`; zero unapproved writes.
- Pilot: an engineer repeats a real task weekly and says it saves time (measured, not guessed).

## Open questions
Pricing; written vendor answers on subscription use in a paid product; Windows test machine; product name clearance.
