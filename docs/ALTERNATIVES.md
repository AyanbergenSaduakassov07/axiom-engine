# Can open source replace Revit or AutoCAD? (checked 2026-12-29)

**Not today for professional delivery.** Good enough to try as our building engine. Based on repo metadata and READMEs; nothing was installed or tested.

| Project | What | Licence | Age, stars | Use for us |
|---|---|---|---|---|
| [BIMCraft](https://github.com/IPedrax/BIMCraft) | Revit-style BIM in Rust: walls, roofs, stairs, MEP, sheets, IFC, reads `.rvt`, MCP | Apache-2.0 (as shipped) | Oct 2026, ~1,580 | **Candidate engine: spike P0.5** |
| [ConstructCraft](https://github.com/francisreboucas/constructcraft) | BIM in Rust | GPL-3.0 | Oct 2026, ~360 | Do not use |
| OpenConstructionDesign | CAD-BIM in Rust, AI-driven | AGPL-3.0 | | Do not use |
| [FreeCAD](https://github.com/FreeCAD/FreeCAD) (BIM workbench) | Mature general CAD | LGPL-2.1 | since 2012, ~37k | Fallback; heavy |
| [Open CAD Studio](https://github.com/HakanSeven12/OpenCADStudio) | AutoCAD-style in Rust, DWG read/write | GPL-3.0 | Mar 2026, ~4,800 | Do not embed |
| [acadrust](https://github.com/hakanaktt/acadrust) | DWG library in Rust | MPL-2.0 | ~240 | DWG candidate |
| CADaddy | AutoCAD-style, DWG | excludes Anthropic users | | Do not use |
| [pyRevit](https://github.com/pyrevitlabs/pyRevit) | **Not an alternative.** Scripting add-in that needs Revit | GPL-3.0 | 2015 | Do not use |

## Same experience and impact?
| | Revit / AutoCAD | Open alternatives |
|---|---|---|
| Concept modelling from prompts | yes | usable candidates |
| Manufacturer and office families | large ecosystem | little |
| Native `.rvt` / full-fidelity `.dwg` delivery | yes | no `.rvt` writing found; DWG support partial or GPL |
| Multi-user office workflow | proven | early |
| Maturity | decades | the Rust projects are months old |

Firms deliver in Revit and AutoCAD, so those stay the target for real work. An open engine gives the fast, licence-free loop.

## BIMCraft cautions
2.5 months old, fast changing, few contributors. Test output quality, stability and licences before depending on it. Its `.rvt` reader has its own provenance note; review it before shipping.
