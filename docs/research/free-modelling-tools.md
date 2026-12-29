# Free modelling tools: use them instead of our own web app? (checked 2026-12-29)

**Recommendation: C, in its lightest form.** Keep our server, typed operations and approval as the core. Bonsai and FreeCAD are
where a user opens our IFC, not our engine or editor. Build a connector only when a pilot asks.

Nothing was installed or run. "Unverified" marks a claim not checked in a primary source; "judgment" marks my opinion.
This is not legal advice.

## Options
| Tool | Licence | Headless / scripting, IFC | AI agent add-ons | 2D output | Maturity; Revit feel (judgment) | Mac / Win |
|---|---|---|---|---|---|---|
| [Bonsai](https://extensions.blender.org/add-ons/bonsai/) on Blender | [GPL-3.0+](https://extensions.blender.org/add-ons/bonsai/) | Python (`bpy`); background drawing [fixed 2026-07](https://github.com/IfcOpenShell/IfcOpenShell/commit/eafa158ca0cd5ba2ca22b5e588b0375cab2efbce); native IFC authoring | [ifc-bonsai-mcp](https://github.com/Show2Instruct/ifc-bonsai-mcp) (MIT), [bonsai-mcp](https://github.com/Show2Instruct/bonsai-mcp) (runs arbitrary code) | [SVG plans, sections, sheets](https://wiki.osarch.org/bonsai-exporting-2d-documentation/); PDF/DXF by conversion; [docs unfinished](https://docs.bonsaibim.org/studio/guides/drawings/index.html) | Strongest open BIM; releases are [daily alphas](https://github.com/IfcOpenShell/IfcOpenShell/releases). Feel: low (Blender UI) | [macOS arm64, Windows x64](https://github.com/IfcOpenShell/IfcOpenShell/releases) |
| [FreeCAD 1.1](https://www.freecad.org/releases/1-1/) BIM workbench | [LGPL-2+](https://wiki.freecad.org/License) | [FreeCADCmd headless](https://wiki.freecad.org/Headless_FreeCAD), no view objects there; IFC native, [still work in progress](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/NativeIFC.md) | [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp) (MIT); its [restricted mode](https://github.com/neka-nat/freecad-mcp/blob/main/docs/restricted-mode.md) types primitive solids, default runs Python | [TechDraw: SVG, DXF, PDF](https://wiki.freecad.org/TechDraw_Workbench); headless use unverified | General CAD since 2012. Feel: medium-low | [macOS 12+, Windows 10+](https://www.freecad.org/releases/1-1/) |
| [Pascal editor](https://github.com/pascalorg/editor) | MIT code; [assets differ](https://github.com/pascalorg/editor/blob/main/ASSETS.md) | Browser, CLI; [IFC **import** only documented](https://github.com/pascalorg/editor#faq) | Own MCP | Unverified | Created 2025-10. Feel: low-medium (design tool) | Browser |
| [BIMCraft (IPedrax)](https://github.com/IPedrax/BIMCraft) | MIT or Apache-2.0; its `.rvt` reader [has its own terms](https://github.com/IPedrax/BIMCraft/blob/main/crates/rvt/LICENSE) | Rust CLI headless; IFC2x3/4/4.3 both ways; claims `.rvt` read | Own MCP | Plans, sheets, PDF, SVG, DXF/DWG (claimed) | Created 2026-10, "early". Feel: **high** (copies Revit workflow) | macOS 11+, Windows x64, unsigned |
| [CADCraft (storytold)](https://github.com/storytold/cadcraft) | Apache-2.0 | Rust CLI; DXF, DWG; no IFC seen in README | Own MCP | DXF, DWG, PDF, SVG (claimed) | Created 2026-10, "early". Feel: AutoCAD-like | macOS, Windows, web |
| [BimCraft (getcadcraft)](https://github.com/getcadcraft/bimcraft), a different project | Apache-2.0 | Browser and desktop; IFC unverified | unverified | plans, sheets (claimed) | Created 2026-10. Unverified | macOS, Windows |
| [LibreCAD](https://librecad.org/) | [GPL-2.0](https://github.com/LibreCAD/LibreCAD/blob/master/LICENSE) | 2D only, no IFC; agent server not found | none found | DXF, PDF, SVG | Mature. Feel: old AutoCAD | both |
| [QCAD](https://github.com/qcad/qcad) | [GPL-3.0](https://github.com/qcad/qcad/blob/master/LICENSE.txt) | 2D only; [batch tools are Pro (paid)](https://qcad.org/en/qcad-documentation/qcad-command-line-tools) | [sandraschi/qcad-mcp](https://github.com/sandraschi/qcad-mcp) (MIT, tiny, needs Pro) | DXF, SVG | Mature. Feel: AutoCAD-like | both |
| [Sweet Home 3D](https://www.sweethome3d.com/) | GPL (version unverified) | Java; IFC unverified | none found | floor plan | Mature, interior design; not BIM | both |

Also seen: [blender-mcp](https://github.com/ahujasid/mcp-for-blender) (GPL-3.0, ~42k stars) is general mesh modelling, not BIM.
[ifcmcp](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src/ifcmcp) (LGPL) works on IFC without Blender; run it with `--no-execute`.

**Warning on BIMCraft.** A [third-party report of 2026-11-08](https://github.com/iamdrewbyte/Read-Only-Agent-Sessions-Write-and-Overwrite-Arbitrary-Files)
says its "read-only" agent mode can overwrite any file (version 0.11). Not reproduced; no matching fix found in a skim of recent commit
titles. Treat as open before spike P0.5 runs any BIMCraft code. Star counts of these months-old projects say little about quality.

## Licences in plain words
Files you make with these tools are yours ([Blender](https://www.blender.org/about/license/), [FreeCAD](https://wiki.freecad.org/License),
[GNU on output](https://www.gnu.org/licenses/gpl-faq.en.html#GPLOutput)).

| Form | Blender + Bonsai (GPL) | FreeCAD (LGPL) |
|---|---|---|
| (a) User installs app, we ship our own add-on | A published add-on that uses `bpy` [must be GPL-compatible](https://www.blender.org/about/license/) (GPL-3.0+ for [Blender's extension site](https://docs.blender.org/manual/en/latest/advanced/extensions/licenses.html)). Anyone may copy it. You may charge for download | An add-on with no FreeCAD code [may use any licence](https://wiki.freecad.org/License) |
| (b) We bundle the app | Allowed as [separate programs side by side](https://www.gnu.org/licenses/gpl-faq.en.html#MereAggregation): ship licence and source (or offer), restrict nothing, add-on stays GPL | Allowed: [say you use it, let users swap or get the original](https://wiki.freecad.org/License); publish changes. No closed rebrand |
| (c) We run it headless on our server | [Using is not distributing](https://www.gnu.org/licenses/gpl-faq.en.html#UnreleasedMods): no source duty (not AGPL). Shipping that same server on-premise **is** distribution | No duty while not distributed |
| (d) We copy its code | The program that contains it must be GPL. **Do not** | Copied files stay LGPL and changes are published. Allowed by invariant 7, but unnecessary |

Is our server infected by a GPL add-on? GNU: programs talking over [sockets are normally separate](https://www.gnu.org/licenses/gpl-faq.en.html#MereAggregation),
unless they exchange intimate internal structures. A small documented JSON API over HTTP is the safe side (judgment; a court decides).

**What must change for a Bonsai add-on** (none needed for plain IFC handoff or a FreeCAD add-on):
1. Put the add-on in a **separate public repository**, GPL-3.0-or-later, written by us, HTTP/JSON only; no imports either way; not in our installer at first.
2. `AGENTS.md` invariant 7: append "Exception: the Blender add-on lives in its own GPL-3.0-or-later repository; no GPL code enters this one."
3. `docs/REPOS.md` "Do not use": Bonsai may be an external host for that add-on, never a dependency here. Record it in `docs/DECISIONS.md` and the add-on's notices.

## Three architectures
| | A: own web modeller only | B: replace with Bonsai / FreeCAD | C: our core + connectors |
|---|---|---|---|
| Gain | One stack, full control | Mature 3D editing and drawings for free | A's control, plus a real editor when wanted |
| Cost | We slowly rebuild CAD editing | Rewrite; desktop install; GPL (Bonsai); approval enforced only by an add-on | Small now; each live connector is a new product surface |
| Effort (relative) | Small now, unbounded if we chase editing | Large | Small for handoff; medium for a live connector |
| Main risk | Too limited for real users | User or agent edits the file around approval; upstream alpha churn | Users expect their Bonsai edits to sync back; they will not |

**Why C.** The product is propose, check, approve, and that does not need a desktop modeller. B breaks two things we chose:
the element document as truth (decision 17; Bonsai's truth is the IFC file) and the one rule that every change passes our server.
Its agent servers mostly run arbitrary code (invariant 3). And Bonsai does not feel like Revit, so it does not win Revit users (judgment).

**What C means concretely.**
- Now, zero code: download IFC, open it in Bonsai or FreeCAD. Test that walls, doors and levels arrive as real objects.
- Web: keep it a viewer plus approval (plan, then ThatOpen 3D). Do not build drawing or editing tools.
- 2D: try [`ifcopenshell.draw`](https://docs.ifcopenshell.org/autoapi/ifcopenshell/draw/index.html) (LGPL) for server-side SVG plans, then ezdxf for DXF. Output quality and pip availability unverified.
- Later, if asked: a connector that only loads the latest approved revision. Simpler than the Revit backend, because Bonsai reads IFC and needs no operation library.
- Edits made in Bonsai stay outside our history until IFC import exists. Say so in the UI.
- Free Autodesk editions stay rejected as a product base ([BLUEPRINT.md](../BLUEPRINT.md)); Revit remains the delivery target through stages 4 and 8.

## Changes to PLAN.md (proposed, not made)
| Stage | Change |
|---|---|
| 0.5 | Add: before running BIMCraft, check the read-only report and pin a fixed version, or run it sandboxed |
| 2 | Add to exit test: "exported IFC opens in Bonsai and FreeCAD with walls, doors, windows, slabs and levels intact" |
| 2 | Add a short spike: floor plan SVG from `ifcopenshell.draw` |
| after 4 | New optional stage, started only if 2 of 5 interviewees ask: Bonsai connector (load approved revision), GPL, separate repo |
| 4, 8 | Unchanged |

Also worth an interview question: "Which program do you open an IFC in today, and would you install Blender?"

## Not checked
- IFC round-trip quality in any tool; any install or run; binary bundles' third-party licences.
- Sweet Home 3D licence text, Pascal 2D output, getcadcraft IFC support, Revit-user familiarity (no user research).
- CADCraft and BIMCraft "clean-room" provenance.
