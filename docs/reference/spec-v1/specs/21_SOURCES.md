# 21 — Research Sources, Evidence and Caveats

**Research check:** 28 Dec 2026. These URLs document third-party statements and design constraints. Features, versions, licenses and company claims change; pin source revisions during implementation. Third-party benchmarks are **self-reported** unless independently reproduced.

## Competition / product prior art

- [ArchiLabs Desktop](https://archilabs.ai/desktop) — connected Revit/AutoCAD workflows, sketch/PDF/model demos, product positioning. No independent benchmark implied.
- [ArchiLabs overview](https://archilabs.ai/) — native host connectivity, published product/pricing claims.
- [BIMLOGIQ Argus](https://bimlogiq.com/docs/copilot/docs/what-is-bimlogiq-copilot) — agentic multi-step Revit workflow product.
- [Autodesk Revit Public MCP Server](https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-RevitMcp/files/ADSKMCP_RevitMcp_revit_mcp_server_html.html) — technical preview 2027.2+, documented read/write/experimental configurations, availability differs by build.
- [Autodesk MCP introduction](https://www.autodesk.com/blogs/aec/2026/06/17/revit-public-mcp-server/) — rationale for multiple layered Revit MCP providers; note release/version changes since article.

## Host application engineering sources

- [Autodesk Revit External Events](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API/files/Revit_API_Developers_Guide/Advanced_Topics/Revit_API_Revit_API_Developers_Guide_Advanced_Topics_External_Events_html.html) — native API callback pattern for modeless UI.
- [Autodesk Revit Transactions](https://help.autodesk.com/view/RVT/2026/ENU/?guid=Revit_API_Revit_API_Developers_Guide_Basic_Interaction_with_Revit_Elements_Transactions_html) — native transaction requirements.
- [Autodesk Revit API Deployment](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API/files/Revit_API_Developers_Guide/Introduction/Getting_Started/Using_the_Autodesk_Revit_API/Revit_API_Revit_API_Developers_Guide_Introduction_Getting_Started_Using_the_Autodesk_Revit_API_Deployment_Options_html.html) — main-thread execution restriction.

## High-priority repository source files inspected

| Repo/document | SHA of reviewed file | Relevance |
|---|---|---|
| [rvt-mcp ARCHITECTURE.md](https://github.com/bimwright/rvt-mcp/blob/master/ARCHITECTURE.md) | `531ba2270473cdf4af1be06c1d294fc8235b5629` | process/document target guarding, ExternalEvent, transactions, raw script risk |
| [rvt-mcp workflows.md](https://github.com/bimwright/rvt-mcp/blob/master/docs/workflows.md) | `d51478c2565b93e430ef30438f4fed64d0670805` | safe workflow examples and exposed capabilities |
| [dwg-mcp ARCHITECTURE.md](https://github.com/bimwright/dwg-mcp/blob/master/ARCHITECTURE.md) | `d8bfe77ab207e1f15a4b5b2b71a1fe1fd9dbb0fd` | Application.Idle, DocumentLock, default code-execution exposure |
| [dwg-mcp README](https://github.com/bimwright/dwg-mcp) | `ee9d5c347ff6ccf47edd229e1a3e5438aae1fb30` | stated toolset, versions and Apache-2.0 |
| [dwg-mcp source benchmark](https://github.com/bimwright/dwg-mcp/blob/master/docs/benchmarks/2026-11-23-autocad-2025.md) | `f35b379e6eefe503eb2b646a65bc20ad56434fed` | self-reported 78/78 tool and 166/166 call result |
| [AgentMash PROTOCOL](https://github.com/agentmash-dev/agentmash-cli/blob/main/PROTOCOL.md) | `6d2c488fa5524261a6dcf180e10bfefa9c620cd5` | event rooms, advisory collision semantics |
| [AgentMash README](https://github.com/agentmash-dev/agentmash-cli) | `a1850d0991b24efbb32d6ce23c1e89f070324d30` | MIT, hook behavior, privacy and no hard locks |
| [Cezar LICENSE](https://github.com/open-mercato/cezar/blob/main/LICENSE) | `e5db241ddbfc259d70ae819a3c197ed5d00c8fbf` | MIT |
| [Cezar README](https://github.com/open-mercato/cezar) | `9aa4a4efee458b589832d3b0b06c3ddf6fd07135` | task orchestration, worktrees, UI controls |
| [Mixdog README](https://github.com/tribgames/mixdog) | `e212f4aa9f2c6b137bda3a9cb285ec459f44395c` | Rust harness, provider auth, orchestration ideas |
| [floorplan2ifc README](https://github.com/pj1840/floorplan2ifc) | `0e3261f1296a62baf769d197246681eebbbd9bf2` | experimental raster segmentation/IFC topology; no license confirmed |

## General component references

- [MCP official Rust SDK](https://github.com/modelcontextprotocol/rust-sdk).
- [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) — IFC authoring/geometry, mixed LGPL/GPL modules.
- [That Open Fragments](https://github.com/ThatOpen/engine_fragment) — MIT lightweight BIM rendering.
- [That Open Components](https://github.com/ThatOpen/engine_components) — MIT UI/model components; [license](https://github.com/ThatOpen/engine_components/blob/main/LICENSE.md).
- [Speckle .NET Connectors](https://github.com/specklesystems/speckle-sharp-connectors) — interop patterns, Apache default with exceptions.
- [buildingSMART IDS](https://github.com/buildingSMART/IDS) — model information requirements, not broad design safety verification.
- [ezdxf](https://github.com/mozman/ezdxf) — DXF editing API.
- [FloorPlan2IFC](https://github.com/pj1840/floorplan2ifc) — research prototype with limited claimed metrics.

## Evidence categories

**Verified docs/source inspection:** statements reproduced from public docs or upstream source files as of research check.  
**Vendor/source claims:** features or benchmark figures reported by a vendor/repo, not independently validated.  
**Axiom design decisions:** architecture/requirements/targets that we propose to implement, not existing capabilities.  
**Open external gate:** licensing, native Windows runtime behavior, provider commercial authentication and national standards source rights, which need exact source verification.

No third-party source repository was cloned, installed, executed, fuzzed or independently benchmarked while preparing this document package. Existing private Axiom BIM source was not available for direct code audit; integration spec intentionally avoids inventing its API endpoints.
