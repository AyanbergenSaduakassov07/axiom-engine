# 07 — Engineering Intelligence, Standards and Verification

## 1. Principle

An LLM's engineering knowledge is **not** a standards-compliance engine or structural calculator. The product must combine well-sourced retrieval, applicability decisions, deterministic validators, real calculation software where authorized, model context and human review.

## 2. Axiom NormGraph

Data model for a standard requirement:

```yaml
rule_id: AX-KZ-PLACEHOLDER-0001
jurisdiction: KZ
source_title: '[licensed publication or approved project criteria]'
source_ref: '[document edition and clause]'
effective_from: null
revision: 1.0.0
applicability:
  building_type: '[declared project type]'
  discipline: architectural
  preconditions: [known_units, validated_model_geometry]
check:
  kind: geometric_clearance
  operator: gte
  threshold: '[source-verified requirement - do not invent]'
  method: 'clear boundary derived from approved geometric convention'
status_if_missing_inputs: UNKNOWN
reviewer: '[qualified source reviewer]'
source_rights: '[licensed link or permission]'
```

Placeholder is NOT an authentic Kazakhstan code requirement. Versioning, jurisdiction, effective date, exceptions, source rights and review history are mandatory before activation.

## 3. Knowledge categories

1. **IFC information semantics:** buildingSMART IFC entity relationships, required properties, classification and IDS checks.
2. **Geometry/spatial:** intersections, spatial connectivity, clear distances, openings, placements, tolerances, bounding boxes, topology.
3. **Engineering calculation:** approved algorithms (e.g. preliminary beam deflection) behind versioned computational interfaces, required input list and explicit limits of use. External analysis programs can be integrated later, with traceable results.
4. **Project requirements:** client criteria, deliverable standards, drawing layers, naming, family templates and model exchange conventions.
5. **National/international regulatory documents:** metadata, applicability and verified implementable rules; licensed text storage only where permitted.
6. **Agent skills:** procedural instructions for preparing model tasks, never a substitute for executable validation.

## 4. Execution statuses

- `PASS`: requirements and data available; deterministic method verified condition.
- `FAIL`: requirements and data available; condition not met.
- `UNKNOWN`: missing inputs, unsupported geometry, conflicting source, missing external evidence, ambiguous applicability or checker failure.
- `NOT_APPLICABLE`: rule excluded by documented applicability predicate.

Every result stores checker version, source edition/clause, tested native/IFC element IDs, model revision, measurement/units, tolerance, input provenance and explanation. No conversion of `UNKNOWN` to `PASS` because an LLM sounds confident.

## 5. Example of safe property auto-repair

Axiom BIM flags a missing IFC classification. The executor queries approved project classification mappings. If a single authoritative mapping exists for the target type, propose assigning that property. If mappings disagree, ask reviewer. Update native Revit family/type parameters if possible rather than only patching exported IFC; re-export/readback and rerun the rule. Preserve rollback reference. Never invent classification values from a vague model description.

## 6. Norm pack governance

Roles: `source curator` (document/revision provenance), `rules engineer` (implements check), `qualified reviewer` (approves applicability/logic), `release manager` (publishes). Two-person review for design-critical checks. CI fixture set contains passing, failing, not-applicable and missing-input examples. Publish immutable pack hash with date and jurisdiction. Projects pin a pack version until explicit reviewed upgrade.

## 7. Regional plan

Start with Kazakhstan-based project template conventions and a small curated set of source-verified, machine-testable rules. Include IFC4/IFC4x3 semantics and buildingSMART IDS where appropriate. Support project-specific national standards and adopted international code versions, with edition and transition logic. Exact СН РК / СП РК / СТ РК / Eurocode editions and legal force must be confirmed against official/current sources and legal rights before implementation; cannot claim blanket compliance from this blueprint.

## 8. Retrieval and model context

Index **authorized** documents by source, clause, edition, language and effective date; retrieve small relevant chunks with access control and citations. Maintain a rule graph linked to native model categories/parameters. Extract numerical requirements only with source validation; no mass automatic rule-generation production release. Handle Russian/Kazakh/English source languages with original-language clause preserved.

## 9. Boundaries of assurance

Validation of IFC schema or property fields is NOT a structural, fire, geotechnical, environmental or construction-permit assessment. Structural designs require prescribed calculations, input surveys and qualified professional judgment. The product explicitly marks a generated model as **preliminary / unapproved** until engineering review outside the tool.
