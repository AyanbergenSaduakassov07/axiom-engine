# Product audit, 2026-12-29

Written by the AI that built the app, reading it as a civil engineer and as an AI engineer would, plus two AI code reviews. No human engineer has used it yet, so treat this as a checklist, not a verdict.

## Civil engineer
| Finding | Severity | State |
|---|---|---|
| Could not type a wall length while drawing | High | Fixed: type millimetres, press Enter |
| Dimensions and sizes were in metres, drawings use millimetres | High | Fixed on the plan, properties, tool options and DXF |
| Properties were read-only | High | Fixed: thickness, height, width, offset, sill, name |
| No sizes for the active tool | High | Fixed: options bar |
| Could not add a level | High | Fixed (stacked in creation order) |
| No midpoint snap | Medium | Fixed |
| No axis grid (A, B, 1, 2), which every construction drawing starts from | High | Fixed on the plan, DXF and IFC (IfcGrid, needs at least two axes) |
| No columns | High | Fixed, in plan, 3D, IFC and DXF |
| No beams, stairs, openings in slabs | High | Fixed, in plan, 3D, IFC and DXF; a slab opening is exported as IfcOpeningElement. By hand it is a rectangle; agents can give any polygon |
| No move or copy | High | Fixed |
| No rotate, mirror, offset, trim | Medium | Fixed: rotate, mirror, offset (walls, beams, axes) and trim or extend two walls to a corner. A mirrored door swings to the mirrored side but hinges on the other jamb; an offset wall gets no doors or windows; trim moves the end nearer the corner |
| No rooms, slabs or roofs drawn by hand (agents only) | Medium | Open |
| No measure tool | Medium | Fixed |
| No sections, elevations with dimensions, or title block | Medium | Fixed in the DXF export: four elevations, one section (`cut=x1,y1,x2,y2` on the DXF route, default across the middle; no picker in the UI), level marks, mm dimensions, sheet frames and title block after the common GOST 21.101 layout, not verified against the standard. North is +y. Skewed walls can be hidden wrongly; roofs are flat; no axis marks on elevations |
| Walls have no layers or materials; no quantities schedule | Medium | Fixed: CSV quantities schedule from the model; three layered wall types (by hand in Properties or by agents), exported as IfcMaterialLayerSet, with material volumes for typed walls. The layer values are illustrative, nothing is checked against a KZ norm and there are no thermal claims; no custom types, no layered slabs or roofs |
| No redo | Medium | Fixed |
| Cannot import IFC or DXF | High for real projects | Fixed, as a proposal to review (title bar, Import). Limits: straight walls, extruded IFC bodies only (no BRep or mapped geometry); DXF goes on one new level and needs named layers; 500 changes per file |
| Norm checks are draft rules and mostly "not evaluated" on small models | High | Open: needs model data and an engineer to verify rules |

## Found in a live run, 2026-12-30
| Finding | Severity | State |
|---|---|---|
| An agent put a stair on the upper storey; validation accepted it and the draft norm check did not flag it | High | Open (plan stage 2) |

## AI engineer
| Finding | Severity | State |
|---|---|---|
| Model list was hardcoded | High | Fixed: asked from Codex and Antigravity live; Claude by latest-model alias |
| No view of the plan limit left | High | Fixed for Claude and Codex, read from the tools themselves; Antigravity and other APIs do not report it |
| No effort level | High | Fixed |
| No model, context or plan-limit display | High | Fixed where the tool reports it (Codex does not report context fill) |
| Note text written by an agent could steer Undo | High | Fixed, with a test |
| Undo could bring back undone work | High | Fixed, with a test |
| Agent loaded the owner's personal instructions | High | Fixed for Claude; Codex still loads its global instructions |
| A rejected swarm task was skipped | Medium | Fixed: it is queued again |
| Antigravity cannot run inside the app | Medium | Open: it has no per-run tool limits, so it connects from its own side |
| Swarm plan cannot be edited | Medium | Fixed: edit, reorder or delete queued tasks and set their model and effort; checked by the server |
| Swarm runs one task at a time | Medium | Open |
| Chat is lost on restart | Medium | Fixed: kept in `chat.sqlite` in the data folder; the agent itself does not remember the old conversation |
| Usage totals and the swarm plan are lost on restart | Medium | Fixed: plan, totals and last caps are kept in `chat.sqlite`; a task that had not finished comes back queued |
| No streaming of partial text | Medium | Fixed for Claude Code and the API agent; Codex's JSON stream has no text deltas, so its reply appears when complete |
| No spending cap per swarm | Medium | Fixed: max tasks and max tokens; no further task starts past either (a running task is not cut off) |
| No evaluation set measuring whether agents model correctly | High | Started: ten building evals (docs/EVALS.md, first Haiku run 9/10); needs more runs and IFC-file grading |

## Next, in order
1. An evaluation set of building tasks with automatic checks.
2. Wider IFC and DXF import (BRep, mapped geometry, curved walls).
3. Norm data the rules need, verified by an engineer.
