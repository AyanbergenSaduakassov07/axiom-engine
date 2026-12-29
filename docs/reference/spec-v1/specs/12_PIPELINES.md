# 12 — Multi-Modal Design Pipelines: Sketch → CAD → BIM → Verification

## 1. Workflow levels

**P0:** user prompts bounded Revit and AutoCAD operations; inspect/project/document/preview/commit/readback.  
**P1:** existing IFC audit finding → relevant native element → qualified fix proposal → approval → rerun checker.  
**P2:** dimensioned sketch/scanned plan/PDF → semantic 2D floor-plan model → DXF and native AutoCAD → IFC/native Revit model → independent check.  
**Beyond P2:** detailed multidisciplinary structural/MEP design and automated documentation with approved engineering analysis systems.

## 2. Sketch-to-model pipeline

```mermaid
flowchart TD
  A[Sketch PDF image or DXF] --> B[Input inspection and rights check]
  B --> C[Scale units orientation confidence]
  C --> D[Image/document understanding]
  D --> E[Vectorization and topology graph]
  E --> F{Ambiguities?}
  F -- Yes --> G[Engineer resolves dimensions openings types]
  G --> H[Validated DesignIntentGraph]
  F -- No --> H
  H --> I[AutoCAD typed plan operations]
  H --> J[Revit typed BIM operations]
  I --> K[CAD native readback]
  J --> L[Revit native readback and IFC export]
  K --> M[Cross-app mapped consistency tests]
  L --> M
  M --> N[Axiom BIM auditing]
  N --> O[Engineer-reviewed deliverables and UNKNOWN list]
```

## 3. Intermediate representation (DesignIntentGraph)

Key objects: `CoordinateFrame`, `Level`, `GridAxis`, `WallSegment`, `RoomBoundary`, `DoorOpening`, `WindowOpening`, `Slab`, `ColumnProposal`, `TextAnnotation`, `DimensionConstraint`, `MaterialProposal`, `UncertainObservation`, `ElementMapping`. Each object has source bounding region, units, provenance, confidence, interpretation status, human correction history and optional native IDs.

Important separation: `DetectedLine` is not automatically a `StructuralWall`. `GridLine` is not a load-path calculation. The IR must distinguish observed 2D shapes from inferred semantic design elements.

## 4. Validation gates

- PDF/vector raster DPI and image rotation; known dimensions required for reliable scale.
- Explicit CAD units and layer/style mapping; prevent millimeter vs meter errors.
- Planar topology checks: wall junctions, closed spaces, openings on valid host walls, overlaps, positive dimensions.
- Structural semantics cannot be generated without approved system and preliminary design criteria; label speculative proposals.
- Native CAD export verified by reopening and querying entities; Revit IFC export checks hierarchy, IFC schema and geometric presence.
- Cross-app counts/geometric spatial mapping compared with tolerances and noted exceptions.

## 5. Source uncertainty handling

Use confidence by **observation**, not a single meaningless global 95%. Low-confidence openings, illegible dimensions, inconsistent measured scale, missing floors or unclear annotation become review tasks. Ask engineer to identify dimension anchors and wall types, otherwise stop at draft output. Report "modeling reconstructed to preliminary BIM" rather than "full engineering building generated".

## 6. Suggested first benchmark fixtures

1. Clean vector DXF single-room plan with exact dimensions.
2. Scanned architectural plan with clear scale and doors/windows.
3. Hand-drawn one-storey sketch with deliberately ambiguous wall widths.
4. Multi-page PDF with scale inconsistency (must flag, not fabricate).
5. Existing IFC with missing classifications; approved mapping pack provided.
6. Revit and AutoCAD linked grid fixture; create change proposal, verify mapping.

## 7. Role division across Studio suite

- Axiom CAD-to-BIM owns recognition and semantic reconstruction.
- Axiom Agents owns planning, adapters, execution, human review, team tasks and deliverables.
- Axiom BIM owns audit/checking and standardized finding receipts.
- Shared Engineering Kernel owns rule catalogs, IR, identities, provenance and operation policies.

## 8. Out-of-scope first release

Automatically converting arbitrary blurry hand sketches into an accurate, permit-ready RVT with detailed MEP, reinforcement, fire plans and engineering seals. Axiom must make uncertainty visible.
