# Rules for coding agents

Read first: `docs/VISION.md`, `docs/GLOSSARY.md`, `docs/ARCHITECTURE.md`, then your stage in `docs/PLAN.md`. `docs/reference/` is background and never overrides `docs/`.

## Invariants (a change that breaks one is rejected)
1. Agents propose; only a human applies. No MCP tool approves or applies.
2. A proposal is bound to a base revision and a digest. Stale or altered means refused.
3. No arbitrary code tools exposed to agents (`ifc_execute`, `send_code`, LISP).
4. The server sets author, risk and approval state. Never trust them from a client.
5. Never read, store or forward a provider's login tokens. Never use the Claude Agent SDK with a user's subscription.
6. An unrun or unsupported check is `UNKNOWN`, never pass.
7. No GPL, AGPL, non-commercial or unlicensed code, weights or data. Record every third-party part in `THIRD_PARTY.md`.

## Working
- Reuse before writing: check `docs/REPOS.md`, then the standard library. Check current library docs before coding against them.
- One task, one worktree, one branch. Test first for proposal, permission and revision logic.
- Python: uv, ruff, pytest, parameterized SQL, `logging`. TypeScript: strict, pnpm. C#: xUnit.
- Route handlers call services, not the database.
- Done means the task's "Done when" was run and its output reported. Say what you skipped.
- Record a decision that changes direction in `docs/DECISIONS.md`.
