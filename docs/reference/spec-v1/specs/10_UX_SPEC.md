# 10 — UX/UI Specification (Engineering IDE, not Autodesk clone)

## 1. UX principle

The model/drawing is the primary workspace; AI is a visible collaborator with explainable actions. Never bury engineering approvals in chat messages or force engineers to inspect raw tool logs to know what changed. Familiar drafting/navigation patterns are allowed; avoid copying protected Autodesk branding/ribbon pixel-for-pixel.

## 2. Four surfaces

### A. Axiom Control Center (standalone)

Desktop shell: (1) project/team sidebar, (2) center model/drawing *inspection* viewport, (3) right contextual Inspector (selected object, applicable constraints, audit findings), (4) collapsible lower Agent Console with Tasks/Terminal/Run Logs/Conflicts, (5) top command bar with active model/document, host connection status, revision and selected project rules pack. Panels resizable/dockable; save personal layout, shared named team views.

### B. Revit add-in

Dockable lightweight Axiom pane with prompt input, task list, approvals, selected-element context, real native viewport focus. Do not redraw all Revit controls. Add-in shows operations currently waiting on host lock/transaction.

### C. AutoCAD add-in

Native palette with layer/drawing context, command suggestions, dimension/annotation workflows, native selected entity list and live agent runs. Resist trying to replicate AutoCAD command-line syntax inside Axiom as the only input mode.

### D. External MCP clients

No required UI; tools give concise machine-readable data, summary links/receipts and explicit approval responses. Unsupported human approval must show actionable next step in Axiom rather than accidentally auto-proceed.

## 3. Key screens / hierarchy

1. **Home:** recent teams/projects, workspace status, host readiness, active tasks, approvals.
2. **New project:** choose CAD-first / BIM-first / linked CAD+BIM; import or bind existing files; choose jurisdiction/standards pack; invite members; configure provider policy.
3. **Project room:** team roster, documents, models, active agents, task DAG, review queue and activity timeline.
4. **Model workspace:** layered drawing/3D viewer, object inspector, geometry overlay, selection handoff into host app, project context.
5. **Agent Console:** one prompt input, plan before execution, per-worker logs/cost, pause/cancel/retry policy.
6. **Review:** before/after overlay, exact affected IDs, source rule clauses, unresolved assumptions, native ownership warnings, `Approve`, `Request changes`, `Reject`.
7. **Standards/Skills:** organization-approved packs, version history, who approved, applicable model types, published checker coverage.
8. **Security:** model/provider disclosure settings, connection roles, data retention and redacted diagnostic exports.

## 4. Interaction patterns

- Always reveal which native host/document is targeted before edit; app icon+file name+document identifier+revision.
- Suggested model changes show green/red/ghost geometry overlays, but visual design must remain accessible without color alone.
- Agent runs have status taxonomy: Planning, Reading, Proposing, Awaiting review, Executing, Verifying, Complete with warnings, Failed, Unknown.
- Action logs should be engineering-first: `Moved columns C-12 and C-13 by +300 mm X; revised level 02; 2 linked walls may require review` rather than only programming/API traces.
- Model viewer captures time/revision; visibly mark stale snapshots.
- Show `Engineering checks incomplete` rather than a sweeping compliance badge when source coverage limited.
- Users can switch CAD/BIM project views; CAD and BIM are not independent silos in linked projects.

## 5. Team collaboration UI

Presence indicators, active scoped resource claims, selected human+AI actors, project comments, decision ledger, review assignments, concurrent proposals side-by-side, activity filters by discipline and object. Do not simulate live co-editing of same native DWG if not actually supported.

## 6. Keyboard/power-user design

`Ctrl+K` project command palette, `/` in agent console for skills, `Ctrl+Shift+P` task planner, `Alt+1` project explorer, `Alt+2` model viewer, `Alt+3` agents, `Alt+4` reviews; shortcuts are proposed and may be altered to avoid host key collisions. Quick actions: Inspect selection, Explain warning, Preview change, Generate audit, Jump to native element, Compare revisions.

## 7. Visual style

Professional enterprise, dense yet legible; neutral grayscale backgrounds with one restrained Axiom accent, strong hierarchy, modern sans-serif, compact data tables, precise spacing, engineering unit typography, optional dark mode. No gradient-heavy dashboard tiles, mascot chat UI or decorative faux terminal. Tauri + React + headless accessible controls; 3D viewer runs in a separate lazy-loaded workspace tab or worker where feasible.

## 8. Screen acceptance scenarios

- A reviewer understands the exact affected elements and risk without opening code logs.
- A team member can identify who is changing the same level or region.
- An agent cannot hide an `UNKNOWN` check behind a green success summary.
- A host disconnect is visible within seconds and disables native execution controls.
- Switching active Revit document updates/invalidates the target binding; UI never continues showing misleading old target.

## 9. Accessibility and safety

All agent actions are keyboard reachable, have accessible labels, provide progress/cancel states and explicit focus after errors; high-risk approval requires typed confirmation or second review per organizational policy, not a dangerous single-click button.
