# Plan

Order matters; no dates until stage 1 shows real speed.

## Where it stands (2026-12-29)
Works on one machine: type a request in the app (your own Claude Code or Codex) or in your terminal, review the change in 3D/2D, approve, export IFC/DXF/CSV quantities, or import IFC/DXF as a proposal. 196 server tests pass; web lint and build pass. Pushed from `agent/p0-scaffold` to `origin/main` (`AyanbergenSaduakassov07/axiom-agents`); CI status pending.

| Stage | Result | State |
|---|---|---|
| 0 | Repo, CI | Done, CI not run |
| 1 | Propose, approve, view, export | Done |
| 2 | 3D, before/after, undo | Done. Stairs, columns, 10-task eval set open |
| 3 | Agent inside the app | Done for Claude Code. Codex open |

## Next, in order
| Stage | Result | Exit test | Needs |
|---|---|---|---|
| 2b | Eval set, stairs, columns, plan dimensions | 10 tasks pass | |
| 4 (norms) | Axiom BIM checks on proposals (built); add the IFC data the rules need, norm pack, `norm_search` | A proposal shows pass, fail or UNKNOWN with the clause | Licence answer, a verifying engineer |
| 5 (team) | Server, login, roles, review queue | Two people, competing changes: one wins | Hosting |
| 6 (swarm) | Composer, claims, parallel and reviewer agents, Codex | Beats one agent on the eval set, or stays off | |
| 7 (import) | IFC underlay, DXF export, PDF/DXF to model | A real plan becomes walls after review | Sample files |
| 8 (Revit) | Cloud `.rvt` export, then live add-in, then AutoCAD | Model opens in Revit | Autodesk account, Windows |
| 9 | Release | Security review, installer, pilot fixes | Vendor terms in writing |

Engine spike P0.5 (BIMCraft) stays deferred; check the reported file-overwrite problem first. Bonsai and FreeCAD: users open our IFC in them; a connector only if pilots ask (`research/free-modelling-tools.md`).

Five pilot interviews come before stage 6. Without a repeated task people would pay for, change course.

## Production-ready means
All exit tests in CI; security checklist in `SECURITY.md` done; `THIRD_PARTY.md` complete; vendor terms confirmed in writing; errors logged without model content; upgrade and backup tested; one pilot team used it on real work.

## Before stage 3 ships to others
Ask Anthropic and OpenAI in writing about subscription use in a paid product. Keep API-key mode as fallback.
