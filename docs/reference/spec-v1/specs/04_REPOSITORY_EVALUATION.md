# 04 — Repository Evaluation / Buy-versus-Build

**Evidence date:** 28 Dec 2026. **Method:** reviewed upstream README, selected architecture/workflow/protocol files, reported tool inventories, public licenses, and one source-provided benchmark. No code cloned into a Windows host, dependency graph built, security scan completed, or performance independently replicated. This is **design-stage due diligence**; not a final source-code/security certification.

## 1. Ranking and decisions

Scores are qualitative (**H**=strong candidate, **M**=investigate, **R**=reference only); not empirical benchmark rankings.

| Repo | Reuse recommendation | License evidence / caveats | Engineering risk / gate |
|---|---|---|---|
| [BIMwright/rvt-mcp](https://github.com/bimwright/rvt-mcp) | **H: adapt typed Revit bridge** | Project reports Apache-2.0; verify every bundled dependency | Must disable unsafe Roslyn/send-code, rebind to Axiom auth/policies |
| [BIMwright/dwg-mcp](https://github.com/bimwright/dwg-mcp) | **H: adapt typed AutoCAD bridge** | Apache-2.0 in upstream README | Default `dwg_send_code` exposed on meta toolset! Restrict at host boundary |
| [modelcontextprotocol/rust-sdk](https://github.com/modelcontextprotocol/rust-sdk) | **H: use MCP framework** | Verify commit license and transitive deps during lock | Protocol/tool ACL/auth/config tests needed |
| [IfcOpenShell/IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) | **H: use existing IFC worker** | LGPL/GPL mix; isolate applicable libraries and satisfy LGPL obligations | Native geometry speed, binaries and package compliance |
| [ThatOpen/engine_fragment](https://github.com/ThatOpen/engine_fragment) | **H: derived BIM viewer** | MIT shown upstream | Large-model conversion/caching benchmarks |
| [ThatOpen/engine_components](https://github.com/ThatOpen/engine_components) | **H: selection, controls and viewer widgets** | MIT LICENSE file | Check exact components/API stability |
| [specklesystems/speckle-sharp-connectors](https://github.com/specklesystems/speckle-sharp-connectors) | **M: study multi-app object exchange** | Apache-2.0 by default, per-folder overrides possible | Different versions/semantic loss/connector licensing |
| [specklesystems/speckle-sharp-sdk](https://github.com/specklesystems/speckle-sharp-sdk) | **M: mapping/reference layer** | Apache-2.0 by default with possible exceptions | Avoid pulling full stack for simple model graph |
| [agentmash-dev/agentmash-cli](https://github.com/agentmash-dev/agentmash-cli) | **M: adapt room/event/hook ideas** | MIT README | AgentMash advisory collisions do NOT enforce hard locks |
| [open-mercato/cezar](https://github.com/open-mercato/cezar) | **M: design reference: DAG UX/approvals** | MIT LICENSE verified | Node-based coding-worktree assumptions don't fit shared RVT/DWG |
| [tribgames/mixdog](https://github.com/tribgames/mixdog) | **M: study Rust harness/provider isolation** | Apache-2.0 README; verify LICENSE and OAuth implications | Big desktop coding platform; fork likely introduces unnecessary dependencies |
| [pj1840/floorplan2ifc](https://github.com/pj1840/floorplan2ifc) | **R: research only for floorplan topology** | License not confirmed; no redistribution until cleared | Research prototype, single-storey, real-world generalization unknown |
| [ezdxf](https://github.com/mozman/ezdxf) | **H: DXF utility** | Confirm upstream license at pinned revision | Not a DWG native editor |
| [pyRevit](https://github.com/pyrevitlabs/pyRevit) | **R/M: inspect Revit scripting architecture** | GPL caveat; legal review if bundling | Host API/version coverage; code integration obligations |
| [buildingSMART IDS](https://github.com/buildingSMART/IDS) | **H: schema/rules reference** | Check data/spec licenses separately | IDS tests IFC information requirements, not full engineering design compliance |
| [Bonsai](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.8.0/src/bonsai) | **R: IFC authoring workflows** | License applies by subproject/version | Blender host dependency and commercial distribution requirements |
| [xeokit](https://github.com/xeokit/xeokit-sdk) | **R: viewer comparison** | AGPL/commercial model | No proprietary bundling unless licensing resolved |

## 2. BIMwright Revit audit — inspected `ARCHITECTURE.md` and `docs/workflows.md`

**Observed design:** `.NET 10` MCP stdio gateway → local TCP (Revit 2022–2024) or named pipe (2025–2027) → per-year Revit add-in → `ExternalEvent` → native Revit API. Plugin discovery files list process/year/target and a per-instance auth token. Multi-instance selection is explicit and writes are guarded by an expected document ID. Batch executor uses a `TransactionGroup`; one live command is processed per ExternalEvent. Tool filtering supports read-only mode. Upstream docs describe a capped 20-subcommand batch and timeout receipts reconciled by operation ID. Source file inspected: SHA `531ba2270473cdf4af1be06c1d294fc8235b5629`.

**Good to reuse:** per-host shell builds, target/pid pinning, document guard, ExternalEvent dispatcher, typed model queries, view snapshots, transaction grouping, explicit pending result reconciliation.

**Critical threats:** upstream's `send_code_to_revit` is explicitly unsandboxed native C# (guarded by opt-in), ToolBaker and compiled code can bypass our typed restrictions; agent-visible tools and source prompts are NOT security controls. Do not expose through Axiom default; patch plugin to reject regardless of MCP frontend policy. Review discovery-file ACLs, named-pipe ACLs, local process identity, model family side effects, dangerous purge/delete, plugins interfering, and status recovery. Revit API must run in supported callback/main-thread contexts; native host can display modal dialogs.

**Decision:** prototype a thin Axiom wrapper around pinned typed handlers; if the upstream add-in cannot guarantee host-level policy enforcement, fork a minimal adapter or write a small custom add-in using its architecture as reference. **No direct production trust until Windows tests.**

## 3. BIMwright AutoCAD audit — inspected `ARCHITECTURE.md`, README and benchmark

**Observed design:** .NET MCP server → loopback or named pipe → AutoCAD per-year plug-in → `Application.Idle` main-thread queue → `Document.LockDocument()` → handler transactions. Target discovery and document lifetime checks; multi-instance ambiguity rejected. Upstream reports 84 typed tools plus code capabilities, and 2025/2027 target runtime differences. Its own benchmark (2026-11-23) reports **78/78 tools and 166/166 calls passing**, on one disposable AutoCAD 2025 fixture and a specific build; this is **not** an independently verified enterprise reliability claim. Architecture SHA `d8bfe77ab207e1f15a4b5b2b71a1fe1fd9dbb0fd`.

**Critical threat:** `dwg_send_code` is included in default `meta` toolset according to the current architecture doc; plugin C# runtime can be toggled by `MCPDISABLECODE`, and `compile_only` is **not a sandbox**. Axiom must enforce write/tool capability at plug-in boundary and remove this tool from standard client exposure. Other threats: document lock during user interaction, asynchronous host events, visibility of edits, external Xrefs and DWG corruption recovery.

**Decision:** use typed query/geometry handlers as a starting point after stripping or permanently gating scripting and verifying document target with real CAD fixtures.

## 4. AgentMash audit — `README.md` + `PROTOCOL.md`

Its shared room is an event stream recording people, branches and file modifications. Agents receive collision warnings through hooks. Upstream states **nothing is locked**: this is advisory only. On server error, hooks may permit edits to continue. For engineering, this behavior is insufficient for native model commits. Protocol SHA `6d2c488fa5524261a6dcf180e10bfefa9c620cd5`.

**Adapt:** task rooms, activity events, context notes and human-agent attribution. **Replace:** advisory checks with mandatory resource leases, epoch fencing, revision preconditions, host edit guards and approval grants. **Privacy concern:** events, prompt excerpts/diffs/telemetry behavior can change by version/config; Axiom must never silently transmit raw drawing content to a third-party room.

## 5. Cezar and Mixdog audit

**Cezar** (MIT, README inspected): multiclient workflow graphs, gates, tasks in Git worktrees, task feeds and work dashboards. Useful workflow UX; not a BIM model transaction system. Its file-based task metadata and autonomous coding defaults should not become Axiom's authoritative team state.

**Mixdog** (README inspected): Rust harness, multi-model delegation, editor/terminals and provider auth. Useful reference for model-backend abstraction and workspace UI. It describes account/OAuth usage that needs individual provider compliance review before commercially embedding. Do not fork Mixdog simply to inherit a huge coding desktop surface.

## 6. FloorPlan2IFC audit

README SHA `0e3261f1296a62baf769d197246681eebbbd9bf2`. Research pipeline: U-Net/EfficientNet segmentation → skeletonization, junction graph and wall-stub merging → IFC walls/openings via IfcOpenShell. It reports wall/door/window IoU of 0.778/0.678/0.774, ~96% geometry-verified matching over 90 samples and 15 named regressions. These are source-reported metrics on a limited research dataset; generalization to scans, hand sketches or multistorey projects is unproven. Repository license unresolved here; use only as prior-art reference until independently cleared.

## 7. Procurement / code reuse hard gates

For every selected repo, create a reusable evidence dossier with: exact commit SHA and release tag; license file and nested licenses; dependency/SBOM; vulnerability scan; maintainers/activity; native ABI and supported Autodesk years; architecture map; public API tests; code execution/secret handling audit; 10 realistic host fixtures; rollback + timeout tests; performance on large models; security review signoff. Never install an AI-recommended binary into a production engineering workstation without hash, trust, licensing and supply-chain review.

## 8. Build vs adopt outcome

**Adopt/reference:** MCP SDK, IfcOpenShell, ThatOpen viewer, DXF utilities; selectively adapt BIMwright connectors; borrow orchestration UX ideas from AgentMash/Cezar/Mixdog.  
**Build our own:** resource/lease authority, EOP language, cross-application semantic project graph, team approvals, engineering rules, provider context security, independent Axiom BIM verification and identity-preserving revision receipts.
