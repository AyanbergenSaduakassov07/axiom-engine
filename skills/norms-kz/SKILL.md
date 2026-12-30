---
name: norms-kz
description: Procedure for working with Kazakhstan construction norm packs in Axiom Agents. Tracks the draft register, marks all listed designations unverified, enforces licensing and human-verifier gates, and prohibits values or clause numbers from memory.
---

# Kazakhstan Norm Packs Procedure

## Scope
- Guides agents when consulting, referencing, or running checks against a Kazakhstan construction norm pack inside Axiom Agents.
- Covers only the designations and register status recorded in the project documentation (`docs/NORMS.md`):
  - `СН РК` — **unverified**
  - `СП РК` — **unverified**
  - National Eurocode editions — **unverified**
  - `Construction Code of 9 January 2026 (No. 253-VIII)` — **unverified** (noted as the legal base; the register must be re-verified against it)
  - `СП РК 3.02-101-2012` — **unverified** (residential; status in 2026 unconfirmed; confirm the official edition in the catalogue)
- Works strictly inside the propose-only workflow: agents propose; only a human approves and applies. No arbitrary code execution (`ifc_execute`, `send_code`, LISP).
- Does **not** contain norm values, dimensions, loads, ratings, factors, distances, clause numbers, or copied standard text.
- Does **not** authorize claiming compliance with Kazakhstan regulations, engineering sign-off, or structural calculation guarantees.
- Does **not** copy or ship Autodesk content or use GPL/AGPL tools.

## Inputs
- Project norm pack register: `standards/kz/norm-register.yaml` (`review_status: draft`, snapshot `2024-07`, source: ЕГФНТД catalogue).
- Explicit project confirmation of:
  - applicable jurisdiction and active documents,
  - permission/licence to store, display, and send norm text to an AI provider,
  - name of the human engineer authorized to verify rules against official text.
- Raw outputs from the project's norm check engine (when run against a proposal bound to a base revision and digest).
- Task design basis and open-questions log.

## Procedure
1. **Confirm register state before using any reference.** Check `standards/kz/norm-register.yaml` metadata (`review_status: draft`, snapshot `2024-07`, source: ЕГФНТД catalogue). Treat every entry from this draft snapshot as **unverified** until a named human verifier confirms it against the official text.
2. **Verify legal base and edition currency.** Flag that the `Construction Code of 9 January 2026 (No. 253-VIII)` is noted as the legal base and that the entire register must be re-verified against it. For `СП РК 3.02-101-2012` (residential), state that its status in 2026 is unconfirmed and that its edition must be confirmed in the official catalogue.
3. **Check licensing and AI-provider permission.** Before storing, showing, quoting, or sending any norm text to an AI provider, confirm that written permission or a valid licence exists from the publisher (catalogue source: ЕГФНТД). If permission is absent or unclear, do not reproduce or transmit norm text.
4. **Confirm a named human verifier exists.** Record whether a named qualified engineer has been assigned to verify rules against the official text. Until a rule is human-verified, label it **unverified** everywhere it appears.
5. **Use only project register and check-engine outputs.** Do not add Kazakh norm designations, codes, years, numeric values, or clause numbers from memory. Cite only what the project norm pack and check engine explicitly return.
6. **Run checks and report exact statuses.** When checks are executed on a proposal bound to its base revision and digest, report each result using only: `pass`, `fail`, `needs input`, or `UNKNOWN`. Any unrun check, unsupported rule, or item missing from the pack must be reported as `UNKNOWN`, never `pass`.
7. **Keep structural calculations out of scope.** Treat load, capacity, reinforcement, and structural verification as owned by a licensed engineer, not by agents.
8. **Carry unverified labels into review.** Ensure every result referencing `СН РК`, `СП РК`, national Eurocode editions, `Construction Code of 9 January 2026 (No. 253-VIII)`, or `СП РК 3.02-101-2012` displays its **unverified** status prominently for the human approver.

## When to Stop and Ask
- Permission to store, display, or send norm text to an AI provider is missing or unconfirmed.
- No named human verifier is assigned for the rules being relied upon.
- The user asks to rely on `standards/kz/norm-register.yaml` as final, current, or legally authoritative while it remains `review_status: draft` (snapshot `2024-07`).
- A task asks for the current legal status or edition of `СП РК 3.02-101-2012` or another document without confirmation from the official catalogue and against `Construction Code of 9 January 2026 (No. 253-VIII)`.
- A request asks for norm values, clause numbers, or copied standard text that are not present in an authorized project source.
- The user asks for a compliance claim, regulatory approval, engineering sign-off, or structural calculation guarantee.

## Hand-off
- **Register snapshot cited:** `standards/kz/norm-register.yaml`, `review_status: draft`, snapshot `2024-07`, source: ЕГФНТД catalogue.
- **Verification & licensing gates:** Explicit status of (a) permission to store/show/send norm text to an AI provider, (b) named human verifier assignment, and (c) re-verification against `Construction Code of 9 January 2026 (No. 253-VIII)` and the official catalogue.
- **Referenced designations (all unverified):** Only those drawn from the project pack, each marked **unverified**.
- **Check summary:** Exact statuses (`pass`, `fail`, `needs input`, `UNKNOWN`) bound to the proposal's base revision ID and digest, with no unsupported claims of compliance.
- **Open questions & disclaimer:** Missing confirmations needed from the human, plus an explicit reminder that agents only propose and do not provide compliance claims, engineering sign-off, or structural calculation guarantees.
