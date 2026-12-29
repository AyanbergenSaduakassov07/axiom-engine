# 22 — Coding Prompt Pack for Claude Code, Codex and Other Engineering Agents

**Purpose:** Copy these complete prompts into coding worktree tasks. They are instructions to software implementers, not prompts for permissionless live CAD modification. Modify issue/branch/paths only after consulting repository reality.

## Prompt A — Platform bootstrap lead

You are the Axiom Studio platform lead. Read `README.md`, `AGENTS.md`, architecture, technical requirements, EOP spec, security spec and Sprint Zero. Implement AX-001 and AX-002 only. Set up a Rust Cargo workspace for typed EOP models, operation state machine, fake host adapter and team-safe trace IDs, and a minimal Tauri/React shell that shows **real** task state through a fake adapter API. Include JSON Schema validation, unit tests for wrong-target/revision/idempotency, CI formatting/lint, pinned toolchains, `.gitignore` and SBOM generation outline. Do NOT invent Autodesk API integration or claim native host execution. Submit a PR with architecture notes, tests and next dependencies.

## Prompt B — Revit adapter specialist

You are a Windows-native Revit/.NET integration engineer. Only work on the `adapters/revit` module and approved contract files. Review the source-pinned BIMwright rvt-mcp architecture and Autodesk ExternalEvent/Transaction API docs. Determine target Revit host year available in licensed test environment. Implement `discover/bind/health/query/typed-propose/execute/status` with authenticated local transport, exact process+document lifetime token and host-side EOP policy gates. Absolutely no arbitrary Roslyn code or ToolBaker. Write fixture tests for wrong document, plugin restart and transaction failure; produce actual readback and receipt from a disposable model. If no Revit license/host, build only hostless fakes and clearly mark integration unverified. No false-success reporting.

## Prompt C — AutoCAD adapter specialist

You are an AutoCAD managed-API engineer. Only work on `adapters/autocad`. Review BIMwright dwg-mcp architecture and relevant Autodesk host API docs. Use supported main-thread scheduling plus `Document.LockDocument` and transactions; implement typed read, layer creation, polyline/text creation and bounded transformations in a disposable drawing. Disable `dwg_send_code`, any C# scripting, LISP and unrestricted file operations at the plugin boundary, not just MCP tool hiding. Bind exact process/document token and revision; test a document switch during a queued command; verify created native entities by readback. No customer files.

## Prompt D — Team collaboration and security

You are the backend/security engineer. Implement multi-organization project auth and team control plane, not a single-user local room. Create PostgreSQL migrations and Axum APIs for memberships, models, revisions, tasks, resource leases with fencing epochs, approvals bound to exact operation SHA, events and permissions. Test cross-tenant ID enumeration, stale writes, simultaneous claims, revoked tokens and network partition behavior. `approve` must not bypass host-side ACL checks; no raw document content in default events. Use mock IdP locally and document actual production OIDC plan.

## Prompt E — Multi-agent scheduler

You are the orchestration engineer. Implement a DAG scheduler supporting dynamic but bounded read-only subagent execution and one native write queue per document. Define agent provider adapter trait, per-task budget, cancellation and status reconciliation. Planner returns schema-constrained task graph with scope/dependencies; no agent may directly call host plugin outside EOP. Add single-agent baseline tests, synthetic overlapping object claims and failure recovery. Do not force a 10-agent swarm on simple tasks.

## Prompt F — Independent IFC/engineering verification

You are the Axiom BIM integration engineer. Inspect the actual existing private Axiom BIM codebase before changing interfaces. Define a stable worker API for IFC checks/results and rule-pack citations, with PASS/FAIL/UNKNOWN/NOT_APPLICABLE and source revision. Produce stable model-hash-linked audit receipts, no proprietary standard-text redistribution. Add tests for stale findings, missing required project data, unknown exceptions and source provenance. Do not infer existing function names or claim full construction-code compliance.

## Prompt G — Engineering UI lead

You are the Axiom Control Center design engineer. Implement a serious information-dense Tauri/React project room with team sidebar, real host session status, task DAG, live agent console, approvals and read-only model preview. Follow `specs/10_UX_SPEC.md`. Never reproduce Revit/AutoCAD's distinctive branding or claim the native app is embedded. When an operation is queued, show its actual lifecycle status; when host disconnects, disable execution. Accessible keyboard support and genuine user review before high-risk writes.

## Prompt H — Security review adversary

You are an independent reviewer with no edit privileges. Read the security model, all new adapter/API changes and issue acceptance criteria. Attempt to demonstrate unauthorized cross-tenant read, wrong-model target write, stale lease, old approval replay, raw native code execution, prompt injection from PDF text, host timeout duplicate execution and secrets in logs. Write reproducible negative test cases; do not exploit live customer data. Any confirmed bypass blocks merge until mitigated and retested.

## Prompt I — First end-to-end integration

Integrate two human engineers, the team server, one running Revit and one running AutoCAD on licensed Windows machines, a Rust agent plan, EOP proposals and independent Axiom BIM verification. Start with a disposable sample drawing and model. Demonstrate native read, edit preview, human approval, scoped lease, native edit, readback, report, conflict refusal and network reconnection. Publish exact host versions, source commits, screenshots/log receipt hashes and a frank failure list. If any native integration cannot be executed in this environment, mark it UNVERIFIED rather than creating simulated screenshots as proof.

## Provider/agent-use note

Use only officially supported authentication/integration paths for each provider. Claude Code/Codex consumer subscriptions may not imply permission or credits for a product's programmatic redistribution. Bring-your-own API integration is an alternative only where allowed; track costs and context disclosure.
