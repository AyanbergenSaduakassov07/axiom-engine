# Axiom Agents: BIM/CAD reuse survey (2026-12-29)

Metadata from `gh api`; nothing cloned or run. "Code read" means README/manifest only, not an audit.

**Licence rules.** LGPL: import it unmodified as a replaceable library; publish your changes to the library; shipped binaries/desktop builds must let users swap it (pure SaaS triggers no distribution). MPL: publish changes to MPL files only; your files stay closed. GPL/AGPL/NC/none: **do not use**.

## 1. IFC authoring, query, MCP

| Repo | Licence | ★ | Push | Reuse |
|---|---|---|---|---|
| IfcOpenShell/IfcOpenShell (`ifcopenshell`, `src/ifcmcp`, `ifcedit`, `ifcquery`, `ifcdiff`) | LGPL-3.0 | 3158 | 12-29 | pip `ifcopenshell-mcp` |
| LTplus-AG/ifc-lite (was louistrue) | MPL-2.0 | 559 | 12-29 | npm parse/mutate/diff/IDS/mcp |
| smartaec/ifcMCP | Apache-2.0 | 36 | 2025-06 | query only, reference |
| Show2Instruct/ifc-bonsai-mcp | MIT | 76 | 07-10 | needs Blender + GPL Bonsai: no |

**Pick: IfcOpenShell + ifcmcp.** In-memory model, edit/undo/validate/clash/quantify/render tools. Run as a separate server process, start with `--no-execute` (removes arbitrary-code tool), one instance per project.

## 2. Browser viewer

| Repo | Licence | ★ | Push | Reuse |
|---|---|---|---|---|
| ThatOpen/engine_components (+engine_fragment MIT, web-ifc MPL-2.0) | MIT | 796 | 12-21 | npm; Highlighter, Hider, Views, IDS, BCF |
| LTplus-AG/ifc-lite viewer | MPL-2.0 | 559 | 12-29 | WebGPU, has diff package; project from 2026-01 |
| xeokit-sdk / xeokit-bim-viewer | **AGPL-3.0** | 980/580 | 12 | unusable unless paid licence |

**Pick: ThatOpen.** Selection = Highlighter. Before/after: run `ifcdiff` on the server (returns added/deleted/changed GlobalIds), colour them in the viewer. No ready diff component in ThatOpen's component list.

## 3. Parametric elements

| Repo | Licence | ★ | Push | Reuse |
|---|---|---|---|---|
| `ifcopenshell.api` | LGPL-3.0 | (above) | 12-29 | wall, slab, door, window, railing representations, wall joins |
| pascalorg/editor (`core`, `nodes`) | MIT | 27064 | 12-28 | walls, slabs, roofs, stairs, openings; fork or npm |
| permitzip/mutinybim | Apache-2.0 | 249 | 12-29 | kernel + tool server; created 2026-11, watch |
| wassimj/topologicpy | LGPL-3.0 | 285 | 12-29 | space topology only |

**Pick: ifcopenshell.api as the single source of truth.** It has **no roof or stair generator** (those live in Bonsai, **GPL-3.0**, do not copy). Write thin roof/stair functions, using Pascal's MIT geometry as the reference.

## 4. Revit MCP / bridges

| Repo | Licence | ★ | Push | Reuse |
|---|---|---|---|---|
| bimwright/rvt-mcp | Apache-2.0 | 246 | 12-28 | 266 tools, Revit 2022-27, token auth, read-only mode, rollback |
| mcp-servers-for-revit/mcp-servers-for-revit | MIT | 521 | 04-05 | TS server + C# add-in |
| HorizunGroup/horizun-revit-mcp | Apache-2.0 | 153 | 12-21 | rehearse-then-commit writes; created 2026-08 |
| mcp-servers-for-revit/mcp-server-for-revit-python | MIT | 258 | 10-26 | pyRevit-hosted (pyRevit is **GPL-3.0**): avoid |
| mcp-servers-for-revit/revit-mcp, -plugin, -commandset | MIT | 502/218/57 | 02 | **archived** |
| Sam-AEC/aec-model-bridge | **GPL-3.0** | 161 | 12-23 | unusable |

**Pick: bimwright/rvt-mcp** for the later live add-in.

**Inside APS Automation: not as-is.** Automation is headless: no `UIApplication`/`UIDocument`, no RevitAPIUI, no sockets/MCP server in the engine. rvt-mcp handlers are `Execute(UIApplication, json)` using `ActiveUIDocument` (100+ hits). Port the handler bodies (DB API + Transaction) to `Execute(Document, json)` in an `IExternalDBApplication`. Design one shared C# command library over `Document` with two thin hosts (cloud, desktop).

## 5. AutoCAD MCP

| Repo | Licence | ★ | Push | Reuse |
|---|---|---|---|---|
| puran-water/autocad-mcp | MIT | 802 | 12-19 | Windows LT 2024+/full via AutoLISP file IPC; headless ezdxf backend runs on macOS |
| U-C4N/Autocad-MCP | MIT | 752 | 12-22 | 240+ tools, COM or ezdxf; created 2026-04 |
| daobataotie/CAD-MCP | MIT | 824 | 10-27 | COM, smaller |

**Pick: puran-water.** Headless mode usable now.

## 6. APS Design Automation for Revit

All MIT, under `autodesk-platform-services/`:

| Repo | ★ | Push | Use |
|---|---|---|---|
| aps-sample-revit-mcp-tools-bundle | 16 | 06-17 | AppBundle running tools (Revit 2027, net10) |
| aps-sample-mcp-server-revit-automation | 11 | 03-09 | MCP server submitting workitems |
| aps-revit-automation-cli | 17 | 12-22 | YAML: upload bundle, activity, workitem, poll |
| aps-sdk-node / aps-sdk-net (Apache-2.0) | 41/39 | 12/07 | auth, OSS, automation |

**Pick: the tools-bundle + CLI pair** as the skeleton. Samples target **cloud models** (ACC/BIM 360, needs user token and subscription); for the free path, change activity inputs to local .rvt/JSON uploaded to OSS.

**Build on macOS:** yes. The sample csproj is SDK-style, references NuGet `Autodesk.Forge.DesignAutomation.Revit` and `Revit_All_Main_Versions_API_x64` with `ExcludeAssets=runtime`; `dotnet build` + zip the bundle (not tested here). `Nice3point.Revit.Api.*` (Nice3point/revit-api, MIT, 95★, 11-15) is the alternative. The assemblies remain Autodesk's IP: never redistribute them.

**Free tier** (autodesk.com APS product page): 300 Revit processing minutes/month; then $3 per 12 min. Payment card required for identity; a team with paid access loses the free quota; usage suspends at the cap. Positioned for PoC: check APS terms before serving customers on it.

## 7. DXF/DWG

| Repo | Licence | ★ | Push |
|---|---|---|---|
| mozman/ezdxf | MIT | 1623 | 12-29 |
| vagran/dxf-viewer | MPL-2.0 | 601 | 12-06 |
| mlightcad (cad-viewer) | MIT, but DWG path uses libredwg-web **GPL-3.0** | 1393 | 12-29 |
| LibreDWG/libredwg | **GPL-3.0** | 1744 | 12-29 |

**Pick: ezdxf + dxf-viewer.** DWG: no permissive reader found here; use APS (AutoCAD Automation) or ODA (paid). Your earlier Structra survey noted `ezdwg`; re-verify before relying on it. If using mlightcad, exclude the DWG converter.

## 8. Drawing to BIM

| Repo | Licence | ★ | Note |
|---|---|---|---|
| aec-platform/roomgraph | MIT | 4 | vector PDF to rooms/openings/IFC, no dependencies |
| NTUZZH/Raster2IFC | MIT code | 2 | pipeline with replaceable VLM; adapters trained on CubiCasa labels (NC) |
| Digitalpresso-ai/floorplan-global | Apache-2.0 code+weights | 0 | wall/door/window/room detectors; data includes Korean AI-Hub (own terms) |
| zeromouseclicks/zero-mouse-clicks | Apache-2.0 code+weights | 0 | synthetic-only data, tiny models, beta |
| CubiCasa5k and derivatives (OpenBIM-FloorPlan-AI, LayoutLens, MitUNet) | data **CC BY-NC** | - | weights unusable commercially |
| zlzeng/DeepFloorplan, TF2DeepFloorplan, Raster-to-Graph | **GPL-3.0** | - | unusable |

**Pick:** vector PDF/DXF first (roomgraph + ezdxf, VLM for labels, human review). For scans, benchmark Digitalpresso after legal review of AI-Hub terms. All these are tiny, weeks-to-months-old projects.

## 9. IDS / checking

| Repo | Licence | ★ | Push |
|---|---|---|---|
| IfcOpenShell `ifctester` | LGPL-3.0 | 3158 | 12-29 |
| ifc-lite `ids` | MPL-2.0 | 559 | 12-29 |
| buildingSMART/validate | MIT | 77 | 12-27 |
| buildingSMART/IDS (spec) | own copyright notice | 350 | 12-23 |

**Pick: ifctester** (+ ifcmcp `ifc_validate`); validate service optional later.

## Agent-drivable web editors

- **pascalorg/editor** (MIT, 27k★, has MCP, IFC import and an `export/scene-to-ifc` writer): the best open "AI BIM" editor. Its model is its own scene graph, not IFC; roofs/stairs import imperfectly, so round-trip is lossy. **Recommendation:** do not make it the core; evaluate it in a short spike as an optional sketch mode.
- datadrivenconstruction/OpenConstructionDesign: **AGPL-3.0**, unusable.
- OpenAEC open-pdf-studio: LGPL-3.0, PDF takeoff only.

## Risks
1. Revit cloud is batch: seconds-to-minutes per job, not interactive. Keep IFC as the fast loop.
2. IFC to native Revit fidelity is on us: map an intermediate command JSON to both backends, not IFC import.
3. Single-maintainer and very new projects (rvt-mcp, mutinybim, floor-plan repos): pin versions, vendor with NOTICE.
4. Agent code-execution tools (`ifc_execute`, `revit_send_code_to_revit`) must be off or sandboxed.
5. Autodesk trademark/terms and APS pricing changes.

## No good open source
- Roof/stair parametric authoring in IFC (permissive).
- Revit-headless command set comparable to rvt-mcp (port).
- DWG read/write (permissive).
- Production-grade, cleanly licensed drawing-to-BIM recognition.
- Revit family library with clear redistribution rights (not searched deeply).
- Visual before/after diff UI (compose ifcdiff + viewer).
