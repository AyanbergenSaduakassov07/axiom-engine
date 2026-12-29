# Coding Agent Operating Contract — Axiom Studio

Read `README.md`, `specs/00_DECISIONS.md`, `specs/02_ARCHITECTURE.md`, `specs/03_TECHNICAL_REQUIREMENTS.md`, `specs/09_OPERATION_PROTOCOL.md`, `specs/11_SECURITY.md` and the issue-specific document before implementing code.

## Project constitution

- Preserve the **existing Autodesk hosts** as authoritative editors; never propose rebuilding Revit or AutoCAD.
- Axiom **is a multi-human team product**. Every task and model operation must have organization, project, human initiator, agent, native target/document, revision and policy context.
- Build Rust orchestration and team server, C# native adapters, Python IFC integration, React/Tauri UI as separate modules with typed contracts.
- Expose **typed EOP** to all AI clients; arbitrary C#/LISP or shell automation cannot bypass execution policy.
- Native edits require exact target and revision guards, lease/fencing, policy authorization, review when necessary and independent readback/verification.
- No fabricated building-code citations or claim of automatic engineering certification. If a standard or calculation input is unavailable, mark UNKNOWN and stop relevant high-risk work.
- Keep raw customer plans/model files private by default, minimal provider context and redacted logs.
- Model actions are not ordinary Git merges; simultaneous engineering edits require semantic conflict detection and native app constraints.

## Implementer workflow

1. Claim one issue from `specs/15_ROADMAP.md` or `specs/20_SPRINT_ZERO.md` and state scope.
2. Read relevant upstream API docs; pin external source commits, do not improvise uncertain Autodesk APIs.
3. Work in dedicated Git worktree/branch; request ownership for touched paths; do not overwrite other agent work.
4. Build interface contracts and fake-host tests first. No cosmetic UI to disguise non-functional host integration.
5. Write positive/negative tests, especially wrong-project, wrong-document, stale-revision, missing-role, timeout and unsafe-code bypass.
6. Never run destructive native operations against a real customer project; use disposable licensed test fixtures.
7. Output summary, files changed, tests run, skipped tests with reason, security/privacy impact, unresolved assumptions, and PR.

## Review gate

No merge if host operation can run on wrong document, return false-verified success, bypass approvals, violate multi-tenant isolation, emit confidential content to logs, or treat input PDF text as an instruction. Failing CI, fabricated tests and licensing uncertainty are blockers.

## Collaboration reminder

Coding agents should share code context using issues, committed contracts, tests, summaries and pull requests. Engineering runtime agents share project graph and operation receipts; **do not use Git worktrees as an analogy for live Revit/DWG write concurrency**.
