# Plan

Order matters; no dates until stage 1 shows real speed.

Progress 2026-12-29: stage 0 done (CI not yet run: no remote). Stage 0.5 deferred. Stage 1 works locally with a 2D plan view. Stage 2 has before/after and undo; 3D, stairs and the eval set are open.

| Stage | Result | Exit test | Needs |
|---|---|---|---|
| 0 | Repo, CI, licence file | `uv run pytest` and web build green on a clean clone | |
| 0.5 | Engine spike: BIMCraft against IfcOpenShell | Recommendation recorded in DECISIONS.md | |
| 1 | Attach your agent; propose, approve, view, download | Claude Code builds a two-room house; agent cannot approve; stale proposal refused | |
| 2 | Before/after diff, undo, roof and stair | 10 eval tasks pass | |
| 3 | Agent inside the app | Same house from the web prompt box; cancel works | |
| 4 | Cloud Revit export (can start after 1) | `.rvt` with walls and slab downloaded from a run started on the Mac | Autodesk account |
| 5 | Several agents, claims, reviewer | Two agents, no overwrite; beats one agent on the eval set or stays off | |
| 6 | Knowledge, PDF/DXF plan to model | A vector plan becomes walls and doors after review | real sample plans |
| 7 | Team | Two users, competing changes: one wins; audit log | |
| 8 | Live Revit, then AutoCAD | Disposable model edit with readback; wrong document refused | Windows, licences |
| 9 | Production release | Security review, installer, backup/restore, pilot feedback fixed | |

## Production-ready means
All exit tests in CI; security checklist in `SECURITY.md` done; `THIRD_PARTY.md` complete; vendor terms confirmed in writing; errors logged without model content; upgrade and backup tested; one pilot team used it on real work.

## Before stage 3 ships to others
Ask Anthropic and OpenAI in writing about subscription use in a paid product. Keep API-key mode as fallback.
