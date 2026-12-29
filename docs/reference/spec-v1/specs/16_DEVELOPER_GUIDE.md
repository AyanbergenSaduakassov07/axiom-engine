# 16 — Developer Setup, Monorepo and Engineering Practices

## 1. First workstation prerequisites

- Windows 11 x64 for native Revit/AutoCAD integration; genuine Autodesk licenses/installations and appropriate test projects.
- Rust stable, Cargo, .NET SDK matching selected host versions, Node.js LTS and package manager (pin exact versions in lockfiles), Python 3.12+ in isolated environment subject to existing Axiom BIM compatibility, PostgreSQL and optional S3-compatible development server.
- macOS/Linux may run Rust/Web/Python control-plane unit tests but cannot locally execute licensed Windows Revit plugin tests.
- Do not install third-party CAD connectors from random source release executables on production user machines; reproducibly build pinned and reviewed source in isolated test host.

## 2. Proposed repository structure

```text
axiom-studio/
├── README.md
├── docs/                      # this specification package
├── apps/
│   ├── desktop/               # Tauri + React
│   ├── team-admin-web/        # optional admin/review frontend
│   └── cli/                   # axiom command-line client
├── crates/
│   ├── axiomd/                # local daemon
│   ├── axiom-team-server/     # Axum/Postgres team auth+events
│   ├── axiom-eop/             # schemas, preconditions, result states
│   ├── axiom-orchestrator/    # dynamic DAG scheduling
│   ├── axiom-project-graph/   # semantic graph, identity maps
│   ├── axiom-policy/          # RBAC/approvals/leases
│   ├── axiom-mcp/             # external MCP facade
│   ├── axiom-agents/          # provider adapters
│   └── axiom-observability/   # redacted trace/audit types
├── adapters/
│   ├── revit/                 # C# add-in, per-host-version shells
│   ├── autocad/               # C# palette/add-in, per-host-version shells
│   └── ifc/                   # Python binding to existing Axiom BIM
├── packages/
│   ├── contracts/             # generated JSON Schema + clients
│   ├── ui/                    # shared desktop/components
│   └── engineering-skills/    # versioned reviewed skill packs
├── examples/
├── tests/
│   ├── fixtures/
│   ├── e2e-team/
│   ├── host-revit/
│   └── host-autocad/
├── scripts/
├── .github/workflows/
└── infra/                     # development compose and self-host install
```

## 3. How to run a task as a coding agent

1. Read project constitution and relevant spec/ADR; identify module ownership and relevant APIs.
2. Inspect current code; never overwrite local uncommitted human or other agent modifications.
3. Create an issue-linked worktree/branch scoped to one package or implementation boundary.
4. Implement the smallest vertical slice with tests first for contracts and policy decisions.
5. Do not modify Autodesk native live projects; use disposable explicit test fixtures.
6. Produce test/benchmark evidence, supported host versions, risks and open limitations.
7. Open pull request; another agent/human reviewer checks architecture, permissions and error handling; merge only when CI and relevant integration gates pass.

## 4. Core implementation sequencing

- Build `axiom-eop` types/state machine and tests first; these contracts are shared by all adapters.
- Build `team-server` permissions/lease epoch logic in isolation with testable fake clocks.
- Build native host `get_capabilities`, `bind` and `query` before any write operations.
- Build one typed write per host and a fake host adapter for CI; verify idempotency and status on partial failure.
- Add Tauri desktop after event stream and task model work; UI should consume real API, no simulated success.
- Integrate Axiom BIM over a versioned worker API; do not copy private repo functions without auditing their current signatures.

## 5. Suggested local commands (after scaffold; not currently executable)

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
pnpm install --frozen-lockfile
pnpm -r typecheck
pnpm -r test
dotnet test adapters/revit/tests/Revit.Contracts.Tests.csproj
dotnet test adapters/autocad/tests/AutoCAD.Contracts.Tests.csproj
python -m pytest adapters/ifc/tests
```

These paths are proposed future repo contents; this document package does **not** include a working source application.

## 6. Debugging decision tree

- No host session: verify plugin installed, correct year, PID and local pipe ACL; no fallback to arbitrary visible CAD process.
- Read works, write denied: verify actor role, project policy, lease and approval ID, model document token and native worksharing ownership.
- Transaction timeout: query operation ID; do not blindly re-run.
- IFC rule mismatch: compare source edition, model revision, mapping, units and checker version; mark unknown if evidence insufficient.
- Multi-agent overlap: inspect `resource_claim` + task DAG before tweaking prompt.

## 7. Development guardrails

- Pin exact upstream adapter commits and vendor docs in `THIRD_PARTY.md`.
- New native command requires schema, policy scope, dry-run/preview behavior, host plugin tests, audit mapping and threat review.
- Every new AI role has budget, tools and evaluation dataset.
- No automatic source upgrade, prompt self-modification or new dependencies without human review.
- Use a clean engineering fixture for benchmarks, never customer-sensitive models in public CI.
