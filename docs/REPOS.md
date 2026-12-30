# Open source we reuse

Researched 2026-12-29: metadata from the GitHub API, READMEs and a few files. **Nothing was cloned or run.** Before adopting: pin a commit, read the code, check transitive licences, add to `THIRD_PARTY.md`. Detail: `reference/research/`.

| Module | Pick | Licence | How | Stage |
|---|---|---|---|---|
| IFC engine | [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) (`ifcopenshell.api`, `ifcdiff`, `ifctester`) | LGPL-3.0 | pip, unmodified | 1 |
| IFC agent tools | IfcOpenShell `ifcmcp` | LGPL-3.0 | reuse internals behind our tools, `--no-execute`; never expose directly (it writes without approval) | 1 |
| MCP server | [FastMCP](https://github.com/PrefectHQ/fastmcp) | Apache-2.0 | depend | 1 |
| Viewer | [ThatOpen components](https://github.com/ThatOpen/engine_components) (web-ifc MPL-2.0) | MIT | depend | 1 |
| Model authoring starter | Axiom BIM `authoring.py`, `mcp_server.py` | ours, Apache-2.0 | copy | 1 |
| UI kit and chat | [shadcn/ui](https://github.com/shadcn-ui/ui), [assistant-ui](https://github.com/assistant-ui/assistant-ui) | MIT | depend | 1, 3 |
| Agent runners | [Cezar](https://github.com/open-mercato/cezar) `packages/cezar/src/core`, contract types, fixtures | MIT | set aside (decision 30); replaced by Orca fork | — |
| Other agents | [Agent Client Protocol](https://github.com/agentclientprotocol/agent-client-protocol) | Apache-2.0 | protocol | 5 |
| Cloud Revit | [tools-bundle](https://github.com/autodesk-platform-services/aps-sample-revit-mcp-tools-bundle), [automation CLI](https://github.com/autodesk-platform-services/aps-revit-automation-cli), [Nice3point API refs](https://github.com/Nice3point/revit-api) | MIT | copy skeleton | 4 |
| Workflows, approvals | [DBOS](https://github.com/dbos-inc/dbos-transact-py) | MIT | depend | 5 |
| Task graph UI | [React Flow](https://github.com/xyflow/xyflow) | MIT | depend | 5 |
| Claims and warnings | [AgentMash](https://github.com/agentmash-dev/agentmash-cli) ideas | MIT | set aside (decision 30); replaced by Orca fork (its room server is hosted and receives prompt excerpts) | — |
| Knowledge | Markdown + SQLite FTS5 ([sqlite-vec](https://github.com/asg017/sqlite-vec) later) | Apache-2.0 | depend | 6 |
| DXF | [ezdxf](https://github.com/mozman/ezdxf), [dxf-viewer](https://github.com/vagran/dxf-viewer) | MIT, MPL-2.0 | depend | 6 |
| PDF plan to model | [roomgraph](https://github.com/aec-platform/roomgraph) | MIT | evaluate (very small project) | 6 |
| Roles, login | [PyCasbin](https://github.com/apache/casbin-pycasbin), [Authlib](https://github.com/authlib/authlib), Keycloak | Apache-2.0, BSD | depend | 7 |
| Live Revit | [bimwright/rvt-mcp](https://github.com/bimwright/rvt-mcp) | Apache-2.0 | adapt; remove code execution | 8 |
| Live AutoCAD | [puran-water/autocad-mcp](https://github.com/puran-water/autocad-mcp) | MIT | adapt | 8 |
| Evals, tracing | [inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai), OpenTelemetry | MIT, Apache-2.0 | depend | 1 |
| Desktop shell | [Tauri](https://github.com/tauri-apps/tauri) | Apache-2.0 | depend | 9 |
| Sketch mode spike | [Pascal editor](https://github.com/pascalorg/editor) | MIT | evaluate; not the core (IFC round trip is lossy) | 6 |

Added 2026-12-29: [BIMCraft](https://github.com/IPedrax/BIMCraft) (Apache-2.0) is a candidate engine, pending spike P0.5; [acadrust](https://github.com/hakanaktt/acadrust) (MPL-2.0) is a DWG candidate. See `ALTERNATIVES.md`.

## Added 2026-12-30
[Orca](https://github.com/stablyai/orca) (MIT) is forked as the app and agent orchestrator (decision 34). Its desktop app bundles LGPL HEIC libraries: remove them from the fork. The licence grants no right to the Orca name. The Cezar and AgentMash rows above are set aside (decision 30).

## Do not use
AGPL: xeokit, claude-squad, kan, zitadel, OpenConstructionDesign. GPL: Bonsai, pyRevit, LibreDWG, aec-model-bridge, CADAM, cadground. Non-commercial: CubiCasa-trained weights. Also: Arize Phoenix (ELv2), `claude-agent-acp` for subscription users (Agent SDK).

## We must build (no good open source found)
Approval with model diff; element-level claims; hash-chained audit log; roof and stair authoring in IFC; the headless Revit command library; geometry evals.

## Licence duties
LGPL: keep the library replaceable, publish changes to it (matters for the installer). MPL: publish changes to MPL files. Autodesk assemblies and family content: never redistribute.
