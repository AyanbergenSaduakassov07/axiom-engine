# Axiom Studio / Axiom Agents — Founding Specification

**Edition:** 1.0 — Architecture baseline, 28 December 2026  
**Status:** Design-approved direction; repository code integration and runtime testing still pending.  
**Audience:** Founders, engineering leads, CAD/BIM engineers, security reviewers, implementation agents.  
**Product:** Axiom Studio = Axiom BIM + Axiom Agents + Axiom CAD-to-BIM.

## What we are building

**Axiom Agents is a team-native AI engineering workspace and orchestration platform that connects Claude/Codex/other approved agent providers to real CAD/BIM applications, coordinates concurrent human and AI engineering work, and independently validates model changes.**

It is **not** a new Revit or AutoCAD; it controls properly licensed copies via native adapters, supplies a standalone engineering control center with previews, and exports a controlled MCP surface. It does not automatically certify engineering designs or replace qualified engineers.

### Definitive product choices

| Domain | Decision |
|---|---|
| Primary audience | Small-to-mid-size engineering teams and BIM consultancies; accessible individual tier |
| Human collaboration | First-class in V1: multiple users, shared projects, roles, approvals, task assignments, conflict visibility |
| Supported host software at launch | Both Revit and AutoCAD on Windows, with a deliberately narrow supported operation set |
| Interfaces | Tauri desktop Control Center + Revit dockable add-in + AutoCAD palette + MCP server |
| Agent pattern | Dynamic task-based delegation, bounded concurrency, single-agent baseline, independent verifier |
| Agents | Supported external CLI/SDK/API backends; BYO credentials and provider-compliant authentication |
| Orchestration runtime | Custom, lean Rust/Tokio core; do not fork a giant coding IDE |
| Team service | Rust/Axum + PostgreSQL + S3-compatible object store; self-hosted/team deployment first, managed cloud later |
| Local client state | SQLite, local content cache; authoritative collaboration state on team server |
| Engineering core | Versioned skills, executable checks, human-approved standards packages, shared Axiom BIM validation |
| Editing contract | Typed Engineering Operation Protocol (EOP); direct arbitrary host-code execution disabled by default |
| Host editing | Revit API ExternalEvent+Transactions; AutoCAD managed API main-thread+DocumentLock+Transactions |
| Model viewer | Independent inspection/mirror viewport, **not** a cloned or embedded Autodesk editor |
| Privacy | Minimize/exclude sensitive context before model calls; opt-in controlled cloud inference; offline/private-network mode |
| Automation | Risk-tiered policy: approved low-risk edits, review gates for geometry affecting design, no unreviewed sign-off |
| Initial disciplines | Architectural coordination, basic structural modeling, basic drawing geometry, IFC data-quality correction |
| Jurisdiction | Kazakhstan-first rules pack plus openBIM semantics; project-specific rule sets; no universal-compliance claim |
| Licensing of Axiom | Proprietary commercial product; use permissive dependencies, obey LGPL boundaries and notice obligations |
| Product shape | Shared kernel for three separately usable Axiom Studio products |

## Read in this order

1. [Executive decisions](specs/00_DECISIONS.md)
2. [Product requirements document](specs/01_PRD.md)
3. [Architecture](specs/02_ARCHITECTURE.md)
4. [Technical requirements](specs/03_TECHNICAL_REQUIREMENTS.md)
5. [Open-source repository evaluation](specs/04_REPOSITORY_EVALUATION.md)
6. [Multi-agent runtime](specs/05_AGENT_ORCHESTRATION.md)
7. [Team collaboration](specs/06_TEAM_COLLABORATION.md)
8. [Engineering intelligence](specs/07_ENGINEERING_INTELLIGENCE.md)
9. [Native connectors](specs/08_CONNECTORS.md)
10. [Operation contracts and API](specs/09_OPERATION_PROTOCOL.md)
11. [UX design](specs/10_UX_SPEC.md)
12. [Security and privacy](specs/11_SECURITY.md)
13. [Sketch / CAD / BIM pipelines](specs/12_PIPELINES.md)
14. [Prompt and skills system](specs/13_PROMPTS_SKILLS.md)
15. [Verification and benchmarks](specs/14_TESTING.md)
16. [Roadmap and backlog](specs/15_ROADMAP.md)
17. [Project development guide](specs/16_DEVELOPER_GUIDE.md)
18. [Architecture decision records](specs/17_ADRS.md)
19. [Business model and deployment](specs/18_BUSINESS_DEPLOYMENT.md)
20. [Risks and anti-goals](specs/19_RISKS.md)
21. [Implementation start plan](specs/20_SPRINT_ZERO.md)
22. [Research/source register](specs/21_SOURCES.md)
23. [Implementation prompt pack](specs/22_IMPLEMENTATION_PROMPT_PACK.md)
24. [Coding agent operating contract](AGENTS.md)

## Runnable-design examples (schemas, not production-ready applications)

- [`contracts/engineering-operation.schema.json`](contracts/engineering-operation.schema.json)
- [`contracts/model-target.schema.json`](contracts/model-target.schema.json)
- [`examples/project.axiom.yaml`](examples/project.axiom.yaml)
- [`examples/workflow-model-repair.yaml`](examples/workflow-model-repair.yaml)
- [`skills/engineering-team-constitution.md`](skills/engineering-team-constitution.md)
- [`skills/structural-preliminary.skill.md`](skills/structural-preliminary.skill.md)
- [`skills/revit-executor.skill.md`](skills/revit-executor.skill.md)
- [`skills/autocad-executor.skill.md`](skills/autocad-executor.skill.md)
- [`skills/independent-verifier.skill.md`](skills/independent-verifier.skill.md)

## V1 definition of done

Two Windows machines, two authenticated engineers, one shared project; Revit and AutoCAD add-ins connected to the same team project. An agent reads both application states, coordinates with another human/agent, proposes a guarded change, displays an actionable visual diff, executes in the correct native host only after policy approval, validates readback and Axiom BIM results, and publishes an immutable revision receipt. No silent destructive operations, cross-project writes, or secrets in team logs.

## Engineering reality checks

- Neither this package nor a valid IFC guarantees structural adequacy, legal compliance or construction readiness.
- Autodesk host applications require valid licenses/compatible installations. Revit is Windows-centric; a macOS control-center cannot run native Revit locally.
- Cloud model subscriptions and third-party agent harness authentication must be validated with each provider's current terms. Do not assume consumer subscription reuse in a commercial product.
- No proprietary third-party source was cloned or executed while preparing these documents. Repository research checked published docs and selected source/architecture files; full dependency and Windows-host tests are scheduled in Sprint 0.
- Dates, benchmarks and costs are proposed targets unless explicitly identified as a source's own claims.

## Working principle

**AI suggests. Axiom structures and guards. CAD/BIM hosts execute. Independent tests verify. Humans retain engineering responsibility.**
