# Risks

| Risk | Response |
|---|---|
| Orca changes often; merging upstream releases into our fork is costly | Build stage 1 from a pinned release; merge upstream intentionally and test each update |
| Autodesk ships its own agent tools | Stay across tools: approval, norms, any agent |
| Vendor terms change or forbid subscription use in a paid app | Written answers; attach mode; API-key fallback |
| ArchiLabs or Autodesk ships the same | Compete on own-agent choice, control, local language and norms; check monthly |
| IFC workspace is too limited to matter to Revit users | Run stage 4 early; interview before stage 5 |
| IFC to native Revit loses fidelity | One operation set for both backends; compare in tests |
| Cloud Revit is slow or costs grow | Batch export only; log minutes |
| Scope exceeds one builder | One stage at a time; exit test before the next |
| Vendored or tiny upstream projects break | Pin, fixtures as contract tests |
| Output is mistaken for an engineering-checked design | Label as preliminary; no compliance claims |

**Stop or change course if:** five interviews show no repeated task people would pay for; or eval pass rate stays under 70% after stage 2.
| Existing IFC files cannot be edited, which pilots may need | Ask in interviews; add import as a read-only underlay first |
| Norm text may not be licensed for storage or for sending to AI providers | Ask before building clause lookup; keep checks as our own code |
| Unverified norm rules read as compliance | Label status on every result; a named engineer verifies |
