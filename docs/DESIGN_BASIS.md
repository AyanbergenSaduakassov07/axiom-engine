# Design Basis

The lead fills this document before modelling starts and keeps it updated. Missing data becomes an explicit open question to the human, never a silent guess. Norm packs are named from the project register only: record pack, edition, and verification status, never quoted norm values or clause numbers from memory. Assumptions stay labelled until a named human confirms them.

## Template

| Field | Fill with |
|---|---|
| Project / base revision | Project name, revision ID, base digest |
| Site | Plot or address reference, orientation, access and boundary constraints |
| Intended use | Use/occupancy category, room program, target occupancy |
| Storeys and zones | Storey count, levels, heights, zone split for drafts |
| Grid and datums | Grid spacings, origin, coordinate system, reference level |
| Structural system | Preferred or agreed system, or `open question` |
| Loads | Known inputs and assumed loads, each labelled assumed or open; no norm values |
| Norm pack | Pack name, edition, register status, verification status, text permission |
| Delivery target | Target format (2D CAD, 3D BIM, both) and tool (Revit, AutoCAD, IFC, DXF) |
| Assumptions | Numbered `A-n`, each with owner and confirmation state |
| Open questions | Numbered `Q-n`, blocking or non-blocking, addressed to the human |

## Filled example (fictional)

| Field | Example value |
|---|---|
| Project / base revision | Lakeside Community Library, rev 4, digest `sha256:example-only` |
| Site | Plot 14, Sample District; north edge faces a public path; vehicle access from west lane |
| Intended use | Public library with reading hall, children's room, small cafe, staff area; target occupancy 180 |
| Storeys and zones | Two storeys: ground and first; ground split into west public zone and east service zone |
| Grid and datums | Rectangular grid, bays 7.2 m by 6.0 m; origin at south-west corner; local project coordinates; finished ground floor level ±0.000 |
| Structural system | Open question Q-02: steel frame versus masonry with concrete slabs |
| Loads | Self-weight to be taken from proposed assemblies; live load assumed 4.0 kPa in the reading hall, marked A-1 and unconfirmed |
| Norm pack | Exampleland Building Code Pack, draft register entry, unverified; text permission pending |
| Delivery target | 3D BIM plus 2D general arrangement plans; Revit delivery, IFC preview |
| Assumptions | A-1 live load 4.0 kPa is a project assumption pending engineer confirmation, not a cited norm value; A-2 no basement or below-ground works |
| Open questions | Q-01 exact occupancy classification and applicable egress requirements; Q-02 structural system; Q-03 survey confirmation of boundary and level |

### Example open questions

- **Q-01 (blocking):** What occupancy classification and egress inputs apply? Owner: human architect of record. No value entered until answered.
- **Q-02 (blocking):** Which structural system is preferred? Owner: human client with lead.
- **Q-03 (non-blocking):** Confirm site boundary and reference level from the survey; current values come from the brief only.
