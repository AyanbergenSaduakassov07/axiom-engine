# Consistency report: decisions 29-34 (2026-12-30)

Scope: `README.md` and top-level `docs/*.md` (not `docs/reference/`), checked against decisions 29-34 in `docs/DECISIONS.md`.

## Decision 30: Orca is the orchestration engine; Cezar and AgentMash are set aside
- `docs/ARCHITECTURE.md:21` says later `runner/ (Cezar runners), coordinator (ORCHESTRATION.md)`. Cezar is set aside and decision 34 forbids an own orchestrator.
- `docs/ORCHESTRATION.md:8` says "one coordinator of ours". This contradicts decisions 30 and 34.
- `docs/ORCHESTRATION.md:96` sources runners from "Cezar `core/` for more agents".
- `docs/ORCHESTRATION.md:97` sources the event log from "Cezar events, AgentMash room".
- `docs/ORCHESTRATION.md:98` sources claims from "AgentMash idea".
- `docs/ORCHESTRATION.md:99` sources the scheduler from "Cezar workflow ideas on DBOS".
- `docs/ORCHESTRATION.md:136` row CZ-04 says "Vendor `core/` only" for Cezar.
- `docs/ORCHESTRATION.md:208` says "Cezar `core/` runners ... vendor or depend, stage 5".
- `docs/ORCHESTRATION.md:209` says "AgentMash idea | rebuilt, stage 5".
- `docs/PROMPTS.md:38` tells the reader to vendor Cezar's runner into `runner/`. The header at line 3 marks it historical and dropped.
- `docs/PROMPTS.md:46` asks for claims and a DBOS workflow. The header marks it historical.
- `docs/REPOS.md:13` still says "vendor a part into `runner/`" for Cezar. Line 32 says the row is set aside.
- `docs/REPOS.md:18` still says AgentMash "ideas only" for stage 5. Line 32 says the row is set aside.

## Decision 34: fork Orca's source and build on it; write no orchestrator of our own
- `docs/ORCHESTRATION.md:3` says the composer, claims and trust rules "still apply to our server". Composer and claims are orchestration, which belongs to the Orca fork.
- `docs/ORCHESTRATION.md:11` says "the runners are our own (`server/app/`)". This describes current code, but it is stated as a rule in the target design section.
- `docs/ORCHESTRATION.md:100` assigns the composer to "ours".
- `docs/ORCHESTRATION.md:207` lists running agents as our own code. Other rows at lines 208-209 also add own runners.
- `docs/ARCHITECTURE.md:48` describes the sidecar starting the user's CLI and normalising events, which is orchestration kept in our server.
- `docs/ARCHITECTURE.md:51-53` describes an own multi-agent planner, claims and DBOS workflow, which is an own orchestrator.

## Decision 31 (superseded by 34): plugin on installed Orca, not a fork
- `docs/BLUEPRINT.md:3` says "how much of it moves into an Orca plugin is decided by the stage 1 spike". Decision 34 replaces the plugin path with a fork of the source.
- `docs/RISKS.md:5` says "its plugin API is young | Spike first". This assumes the plugin approach, not the fork.
- `docs/SECURITY.md:5` gives the control "Store and token outside the agent sandbox" but tests it with "stage 1 spike". The fork is stage 1 in `docs/PLAN.md`, so this is ambiguous, not a clear conflict.

## Decision 29: beside Revit and AutoCAD, not a replacement
No contradicting claims found. `README.md:3`, `docs/VISION.md:12-22` and `docs/PRD.md:45` all say "not a replacement".
