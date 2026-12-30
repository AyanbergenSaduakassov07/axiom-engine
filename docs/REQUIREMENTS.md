# Technical requirements

## Platforms
| Item | Requirement |
|---|---|
| Stages 1-7 | macOS and Linux (Windows untested until stage 8) |
| Python | 3.12, uv, lockfile |
| Node | 24 LTS, pnpm |
| Browser | Current Chrome, Safari |
| Orchestrator (stage 3) | Our fork of Orca, pinned to an upstream release |
| Agents | User-installed `claude` and/or `codex`, signed in by the user; versions probed and pinned in tests |
| Cloud Revit | Autodesk Platform Services app (payment card for identity), .NET SDK |
| Live add-ins | Windows x64, licensed Revit/AutoCAD |

## Functional rules
- Every write goes through a proposal. Proposal apply is atomic and idempotent.
- IFC output is IFC4 and passes schema validation; lengths carry units; elements keep their GlobalId across edits (derived from project and element ID).
- Upload limits and IFC parsing run outside the API process (a lesson from Axiom BIM).

## Non-functional (targets, not yet measured)
| Metric | Target |
|---|---|
| Unapproved or wrong-project write | 0 |
| Query on a small model | under 2 s |
| Proposal preview, 100 operations | under 10 s |
| Recovery | restart loses no proposal and applies none twice |

## Secrets and config
From environment variables, validated at start: `AXIOM_DATA_DIR`, `APS_CLIENT_ID`, `APS_CLIENT_SECRET` (stage 4). No provider keys are needed for attach or launch mode.

## Accessibility and languages
Keyboard reachable approval flow, labels, not colour-only diff. UI strings ready for EN, RU, KK.
