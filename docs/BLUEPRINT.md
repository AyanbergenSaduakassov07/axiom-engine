# Axiom Agents: screen design

Product and positioning: [VISION.md](VISION.md). Stages: [PLAN.md](PLAN.md). Architecture: [ARCHITECTURE.md](ARCHITECTURE.md). The layout below describes the current web app; stage 1 forks Orca's source and stage 3 brings the CAD/BIM view inside the fork.

## Screen design (owner approved the layout 2026-12-29)
```text
+ Axiom Agents   House 01 · revision 3                        (o) Claude Code connected +
| History      | 3D | Plan | Before/After              | Your request                  |
| > Rev 3      |                                        | "Move the east wall 0.5 m"    |
|   Rev 2      |        model with changes marked       | +- Proposal: not applied ---+ |
|   Rev 1      |        + added  ~ changed  - removed   | | what changes, checks run  | |
|              |                                        | | [Approve]     [Reject]    | |
| Undo         |                                        | +---------------------------+ |
| Download IFC |                                        | Describe a change... (stage 3)|
```
- Screens: Projects, Connect agent, Workspace, History (stages 1-2); Agent chat (3); Revit export (4); Task board (5); Knowledge and plan import (6); Team (7).
- Panel states: no agent, empty model, waiting, out of date, failed, not confirmed.
- Rules: model is the main surface; approval is its own card; symbols and line styles, not only colour; keyboard approval; EN, RU, KK; no Autodesk ribbon copy.
