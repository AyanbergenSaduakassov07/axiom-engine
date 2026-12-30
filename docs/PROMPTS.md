# Build prompts

> Historical (first build). New work follows the stages in `PLAN.md`; Cezar-related prompts are dropped (decision 30).

One prompt per session. Paste it after opening this repo. Each assumes `AGENTS.md` is loaded. Layout: `server/`, `web/`, `runner/`, `connectors/revit/`, `evals/`, `tests/`.

Status 2026-12-29 (see PLAN.md for the current order): P6 done in Python for Claude Code. P0, P1, P2, P3 done; P4 partly (plan view, no ThatOpen, no Playwright test); P0.5 deferred. Code lives in `server/app/`, not `server/engine`.

## P0 Scaffold
Read ARCHITECTURE.md and REQUIREMENTS.md. Create a uv Python 3.12 project in `server/` (FastAPI, ruff, pytest), a Vite React TS app in `web/`, CI running both, `THIRD_PARTY.md`, `LICENSE` (proprietary notice; ask the owner for wording). No features.
Done when: clean clone installs, tests and build pass.

## P0.5 Engine spike (before P1)
Read ALTERNATIVES.md. In a scratch directory outside the repo, build BIMCraft at a pinned release (review its build scripts first; it is third-party code) and drive it headless or over MCP. Do evals 1-4, 6 and 7 with it and with a minimal `ifcopenshell.api` script. Compare: valid IFC, stable element IDs, apply-to-a-copy and diff support, stability, licences of dependencies, effort to wrap behind our operations.
Done when: a table and a recommendation are recorded in DECISIONS.md (decision 11). Keep our operation schema independent of the winner.

## P1 Model store and operations
Build `server/engine`: project, revision (file + sha256 + parent), typed operations (Pydantic, `extra="forbid"`, strict) for level, wall, slab, opening, door, window, space, property. New elements take a client `ref` usable by later operations. Apply to a copy with `ifcopenshell.api`. Start from `../axiom-bim-dev/src/axiom/authoring.py` (read and copy; do not modify that repo). Check library docs first.
Done when: tests build a two-room house that passes IFC schema validation; unknown fields and negative sizes are rejected.

## P2 Proposals
Build the core loop in ARCHITECTURE.md (proposals store author, run_id, read set, write set; the approval secret follows "Trust" in ORCHESTRATION.md): digest, states, approve, reject, stale, idempotent apply, receipt, hash-chained events. Write failing tests first: self-approval by agent token, altered digest, stale base, double apply, crash between apply and receipt.
Done when: all five refuse or recover correctly.

## P3 MCP server
Expose `project_info`, `model_query`, `propose_change`, `proposal_status`, `export` with FastMCP. Scoped local token; bind loopback only. No approve tool. Give tool descriptions an agent can follow without other docs.
Done when: `claude mcp add` works and a real Claude Code session proposes a house (show the transcript).

## P4 Review and viewer
Web: project list, proposal list, ThatOpen viewer, added/changed/removed highlighting from `ifcdiff`, approve/reject, download. Not colour-only.
Done when: Playwright test approves a proposal and the revision changes; keyboard-only approval works.

## P5 Evals
Implement `EVALS.md` tasks 1-10 with inspect_ai; graders read the IFC, not the agent's words.
Done when: one command prints pass rate, unintended changes and time per task.

## P6 Runner sidecar (superseded — dropped)
**Superseded / dropped** (decisions 30 & 34): replaced by the Orca fork (`PLAN.md` stages 1 and 3); do not vendor Cezar's runner into `runner/`. (Historically: vendor Cezar's Claude runner, event mapper, env and redaction code into `runner/`, keep MIT notice and record commit, JSON lines to the server, start `claude` with only our MCP server and no built-in tools, never touch credentials, copy fixtures as contract tests.)
Done when: N/A (superseded by `PLAN.md` stages 1 and 3).

## P7 Cloud Revit spike
Read the APS samples in REPOS.md and `reference/research/research-bim.md` section 6. Build an `IExternalDBApplication` that reads our operations JSON and creates level, wall, slab; compile on macOS; submit a workitem with local files uploaded to OSS (no cloud-model login). Log processing minutes. Secrets from env.
Done when: a downloaded `.rvt` exists and the run report lists created element IDs. If blocked, write exactly where.

## P8 Multi-agent (superseded — dropped)
**Superseded / dropped** (decisions 30 & 34): orchestration belongs to the Orca fork (`PLAN.md` stages 1 and 3); do not build our own orchestrator, claims layer or DBOS workflow. (Historically: read ORCHESTRATION.md; composer first, then tasks, claims with fencing epoch, DBOS workflow, Codex runner; compare with single agent on the eval set.)
Done when: N/A (superseded by `PLAN.md` stages 1 and 3).

## P9 Review (run after each stage, different agent from the author)
You did not write this code. Try to: apply without approval, apply stale or altered proposals, reach another project, run code through any tool, leak a token into logs, get a false `VERIFIED`. Write a failing test for each success. Also flag any new dependency missing from `THIRD_PARTY.md`.
