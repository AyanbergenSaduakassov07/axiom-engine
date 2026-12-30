# Axiom Agents

**Agentic modelling for building engineers.** Your own AI agents model in 2D and 3D, you approve every change, and the result goes to the tools your office delivers in. An addition to Revit and AutoCAD, not a replacement. See [docs/VISION.md](docs/VISION.md).

Part of **Axiom Studio**: Axiom BIM (IFC auditing, separate repo), **Axiom Agents** (this repo), Axiom CAD-to-BIM (later).

## What works today
Early prototype on one computer. Not a design tool to rely on yet ([docs/AUDIT.md](docs/AUDIT.md)).
- Ask an agent (Claude Code, Codex, an OpenAI-compatible API, or your own MCP client) or draw by hand.
- Review the change in 2D or 3D, approve or reject, undo, history.
- Walls with layers, doors, windows, rooms, slabs, roofs, stairs, columns, beams, openings, axis grid.
- Export IFC, DXF (plan, elevations, section) and CSV quantities; import IFC and DXF as a proposal.
- Draft Kazakh norm checks through the separate Axiom BIM checkout (`AXIOM_BIM_DIR`). Never a compliance result.

## Where it is going

The app is [axiom-agents](https://github.com/AyanbergenSaduakassov07/axiom-agents), a fork of [Orca](https://github.com/stablyai/orca) (MIT). This repo is its construction engine; a copy lives there in `axiom/engine`. Wiring the two together, the sandbox and the AutoCAD and Revit connectors come next (`docs/PLAN.md`).

## Run
```sh
cd web && pnpm install && pnpm build
cd ../server && uv sync && uv run python -m app.main   # open the printed link
```
Type a request in the agent panel, or connect your own tool with the settings it shows. Data lives in `~/.axiom-agents` (`AXIOM_DATA_DIR`).

| Read | For |
|---|---|
| [docs/VISION.md](docs/VISION.md) | Why, and how we position it |
| [docs/PRODUCT_DESIGN.md](docs/PRODUCT_DESIGN.md) | Team flow, knowledge layers, Revit/AutoCAD environment, architecture, untested assumptions |
| [docs/PRD.md](docs/PRD.md) | What and for whom |
| [docs/PLAN.md](docs/PLAN.md) | Stages and exit tests |
| [skills/](skills/) | Engineering role skills (`SKILL.md` for all 8 roles) |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How it fits together |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Why, including the tech stack |
| [docs/AUDIT.md](docs/AUDIT.md) | What is missing, honestly |
| [docs/NORMS.md](docs/NORMS.md) | Engineering knowledge and norms |
| [docs/SECURITY.md](docs/SECURITY.md), [docs/RISKS.md](docs/RISKS.md), [docs/EVALS.md](docs/EVALS.md) | Safety and quality |
| [docs/REPOS.md](docs/REPOS.md), [docs/ALTERNATIVES.md](docs/ALTERNATIVES.md) | Reuse, licences, open-source CAD/BIM |
| [docs/ORCHESTRATION.md](docs/ORCHESTRATION.md) | Current in-app agent code and the trust rules |
| [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md), [docs/GLOSSARY.md](docs/GLOSSARY.md) | Requirements and terms |
| [docs/DISCOVERY.md](docs/DISCOVERY.md), [docs/DEMO.md](docs/DEMO.md), [docs/PROMPTS.md](docs/PROMPTS.md), [docs/BLUEPRINT.md](docs/BLUEPRINT.md) | Pilots, demo, build prompts, screen design |

`docs/reference/` is background only; `docs/` wins.

## Licence
All rights reserved for now (see `LICENSE`). Third-party parts: `THIRD_PARTY.md`.
