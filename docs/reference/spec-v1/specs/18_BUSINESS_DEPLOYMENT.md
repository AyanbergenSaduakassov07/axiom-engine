# 18 — Business Model, Deployment and Licensing

## 1. Who buys first

**Initial buyer:** BIM coordinator or engineering manager in a 5–50-person firm, especially Kazakhstan/CIS firms with Autodesk workflows and repeated QA/drawing workloads. Primary use case is not novel AI but reliable model-change throughput, coordination, evidence, and time saving. Later target private industrial design offices and national infrastructure organizations.

## 2. Launch packages

| Tier | Scope | Commercial logic |
|---|---|---|
| Individual evaluation | One workstation, one human, local project, limited operations, BYO approved model | Adoption and developer feedback |
| Team | Multi-human shared project, roles, approvals, local host connections, history and team server | Subscription per active human seat plus execution usage allowance |
| Enterprise / on-prem | Private deployment, managed policies, SSO, retention, compliance support, audit export, enterprise DPA | Annual contract, service/support, optional custom engineering packs |

AI tokens/API provider charges should be transparent and separable from Axiom platform seats; users must understand which supported clients/auth flows are permitted. Do not lock commercial viability to workarounds that abuse account subscriptions.

## 3. Deployments

**Team server self-hosted** first: HTTPS-protected Axum app, PostgreSQL, S3-compatible artifacts, OS-vault-backed secrets, named user identities. Installer registers native plugins on each engineer's Windows PC; plugins connect only to local Axiom daemon, which uses authenticated outbound connection to team server. Customer-owned Autodesk applications keep executing locally.  
**Managed cloud** optional after security/data residency review; customers choose whether model artifacts/snapshots are synced.  
**Air-gapped private network** supported for deterministic model tasks and approved on-prem inference; cloud agent features unavailable without approved endpoints.

## 4. Third-party IP and licensing

- Revit and AutoCAD are Autodesk trademarks and separately licensed; Axiom is not an Autodesk replacement and must not bundle the commercial host apps.
- Repo source must be pinned by SHA with license and transitive dependencies recorded. Apache-2.0/MIT: include required copyright/license notices. LGPL libraries: perform legal review of library linking/distribution modifications and provide required notices/source availability when relevant. GPL/AGPL: don't bundle into closed-source core without satisfying obligations or separate commercial licensing.
- Any national construction-code text requires access rights/licensing and possibly restrictions on indexing, cloud transfer or redistribution.
- Build verified code-signed native installers and display compatible software versions.
- Run trademark clearance for Axiom Studio / Axiom Agents names and visual identities.

## 5. Competitive differentiation tests

- If customers only want chat-to-Revit, existing ArChiLabs/Argus/Autodesk MCP may be cheaper. Axiom must prove measurable advantage in team coordination + independent validation + conflict safety.
- Pilot questions: How many hours spent on repeated edits and QA? How often do separate editors overwrite/duplicate effort? Which approved templates and standards are binding? What evidence is required before deliverables? How are Autodesk model permissions managed? What percentage of operations can be safely automated?
- Demonstrate working across both Revit and AutoCAD with one project room and one evidence ledger, not a superficial UI prototype.

## 6. Early commercial KPI hypotheses

Activation: percentage of invited engineers connecting a host and completing a verified task. Retention: weekly active engineering projects and repeated verified operations. Business value: review hours and drafting/audit hours saved, as confirmed by pilot participants. Safety: unintended native modifications, undo recoveries and false compliance claims. Unit economics: model-provider spend per verified task plus support costs. Set paid pricing after measured trial economics.

## 7. Go-to-market route

1. Internal Axiom BIM + adapters demonstrator with anonymized real engineering fixtures.
2. Pilot with a small local BIM practice willing to provide review and compatible Autodesk workstation access.
3. Expand to cross-discipline teams and industrial CAD workflows.
4. Enterprise/offline deployment after authorization, security and model data policy validation.

No customer project or engineering document should be treated as publicly shareable without explicit permission.
