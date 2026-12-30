# Plan

Connecting live AutoCAD and Revit (stage 6) needs a Windows machine with licences; we have none yet.

Order matters; no dates until a stage shows real speed. Direction: [VISION.md](VISION.md), decisions 29-34.

## Where it stands (2026-12-30)

- Published: the app (`axiom-agents`, forked from Orca, rebranded, upstream services and default full access being turned off) and the engine (this repo, `axiom-engine`).
- Engine: 210 tests and 25 norm pack tests pass. The norm pack is unverified, and the real Axiom BIM checker was not run after the last fixes.
- App: builds. Not launched since the rebrand, icons are placeholders, no installers.
- The Claude Agent SDK is removed from the app; Claude runs as a terminal agent. Left: a few tests still expect "Orca" wording, bots default to Claude which cannot chat, and the Star button and skill install command point at Orca.
- The engine is not yet wired into the app; that is the next stage.

## Next, in order
| Stage | Result | Exit test |
|---|---|---|
| 1. Fork Orca | Our own repo from a pinned Orca release, renamed, MIT notice kept; bundled LGPL HEIC parts removed; structured Claude chats (Agent SDK) and full-access defaults off | It builds and runs on this Mac and runs a worker; a sandboxed agent can propose but cannot approve or edit the model store |
| 2. Correctness | Storey, stair, slab and roof checks; eval set; private drafts submitted as one proposal | The stair error above is rejected; no unintended changes in the eval set |
| 3. Agents on the fork | CAD/BIM view, MCP server, skills inside the app; our own runner, providers, quota and swarm UI removed | A whole task runs in the app to one approved proposal |
| 4. Engineering knowledge | Norm pack, `norm_search`, engineer-rule and discipline skills | A proposal shows pass, fail or UNKNOWN with the clause |
| 5. 2D and 3D | Choice at project start; drafting tools exported to DXF | An engineer finishes a real weekly task and hands it to their CAD tool |
| 6. Native files | DWG (converter tested in real AutoCAD), RVT through Autodesk's cloud, then live add-ins | Files open in AutoCAD and Revit without repair |
| 7. Teams and release | Team server, roles, installer, security review | Two people, competing changes: one wins; pilot uses it on real work |

Five pilot interviews (`DISCOVERY.md`) come before stage 5. Without a repeated task people would pay for, change course.

## Open owner choices (defaults in use until changed)
| Choice | Default |
|---|---|
| Real `.dwg`/`.rvt` in the first release | No: DXF and IFC |
| Agents may have a shell inside a sandbox (changes invariant 3) | Proposed yes; invariant unchanged until confirmed |
| First target | One local user |
| Norm text to AI providers, and who verifies rules | Unknown; rules stay labelled draft |

## Production-ready means
All exit tests in CI; security checklist in `SECURITY.md` done; `THIRD_PARTY.md` complete; vendor terms confirmed in writing; upgrade and backup tested; one pilot team used it on real work.
