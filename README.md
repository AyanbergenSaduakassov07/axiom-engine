# Axiom Agents

Build building models by prompt, using your own AI agent. Nothing changes without your approval.

Part of **Axiom Studio**: Axiom BIM (IFC auditing, separate repo), **Axiom Agents** (this repo), Axiom CAD-to-BIM (later).

Status: works locally. Ask your own Claude Code (inside the app or in your terminal), review the change in 3D, approve, export IFC.

## Run
```sh
cd web && pnpm install && pnpm build
cd ../server && uv sync && uv run python -m app.main   # open the printed link
```
Type a request in the agent console, or use the terminal command it shows. Data lives in `~/.axiom-agents` (`AXIOM_DATA_DIR`).

| Read | For |
|---|---|
| [docs/NORMS.md](docs/NORMS.md) | Engineering knowledge and Kazakh and international norms |
| [docs/PRD.md](docs/PRD.md) | What and for whom |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How it fits together |
| [docs/ORCHESTRATION.md](docs/ORCHESTRATION.md) | Multi-agent coordinator, shared environment, tools |
| [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) | Technical requirements |
| [docs/REPOS.md](docs/REPOS.md) | Open source we reuse, licences |
| [docs/PLAN.md](docs/PLAN.md) | Stages and exit tests |
| [docs/PROMPTS.md](docs/PROMPTS.md) | Build prompts for coding agents |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Why, including the tech stack |
| [docs/ALTERNATIVES.md](docs/ALTERNATIVES.md) | Open-source Revit and AutoCAD alternatives |
| [docs/EVALS.md](docs/EVALS.md), [docs/SECURITY.md](docs/SECURITY.md), [docs/RISKS.md](docs/RISKS.md) | Quality and safety |
| [docs/DISCOVERY.md](docs/DISCOVERY.md), [docs/DEMO.md](docs/DEMO.md) | Pilots and demo |
| [docs/GLOSSARY.md](docs/GLOSSARY.md) | Terms |
| `docs/reference/` | Old spec, orchestration notes, research. Background only; `docs/` above wins |
