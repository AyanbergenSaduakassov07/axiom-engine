# 06 — Human + Agent Team Collaboration (First-Class V1)

## 1. Team-native by construction

Axiom must coordinate **multiple human engineers using different workstations and one or more AI agents per engineer**, not just a single user running several bots. Every task/operation/comment has organization, project, human initiator, agent identity (if applicable), reviewer, native software session, exact model/document and revision IDs.

## 2. Role policy

| Role | Read model | Propose changes | Execute approved changes | Approve high-risk | Manage team/policies |
|---|---:|---:|---:|---:|---:|
| Organization owner | policy | policy | policy | policy | yes |
| Project admin | yes | yes | constrained | policy-defined | project |
| Project engineering lead | yes | yes | constrained | yes for assigned discipline | no |
| Discipline engineer | yes within scope | yes | low/approved | limited reviewer role if not self | no |
| CAD/BIM technician | assigned | yes | low/approved | no | no |
| Independent reviewer | yes | comments | no by default | yes within assignment | no |
| Observer / client | selected artifacts | no | no | no | no |
| AI worker (service principal) | task-scoped | yes | only via EOP approval capability | never final high-risk approval | no |

Actual policies configurable by org; deny overrides allow; separation of duties for safety-critical changes. Emergency break-glass requires distinct admin action, short expiry and logged justification.

## 3. Rooms and workspaces

- `Organization` → `Project` → `Model/Document` → `Task Room` → `Agent Runs` → `Change Proposals` → `Reviews` → `Receipts`.
- Room shows human/agent presence, assigned scopes, dependency graph, native application session state, task budgets, outstanding approvals, findings and latest revision.
- One project can map to multiple linked DWGs, RVTs, IFCs, PDFs, plans and issue reports. Model graph stores provenance rather than pretending all objects map exactly.
- Notifications distinguish informational activity, needed human review, lease conflict, blocked input and native-host lost connection.

## 4. Concurrency / consistency

**Axiom logical lease:** short-lived project/model/resource claim with monotonic fencing epoch; allows planners to operate concurrently, but only grants native write rights when valid at execution.

**Native owner:** Revit worksharing element/workset ownership and central model synchronization still govern physical writes. Axiom must surface native ownership errors and honor the user's established Autodesk collaboration setup. For AutoCAD, a single DWG is effectively a single native writer at a time; team work divides by separate drawings/Xrefs or proposal branches, not simultaneous edits to same file.

**Revision-aware proposal:** authored against immutable baseline hash/sequence. When the baseline changes, apply semantic rebase and impact check or require a fresh human approval. Never silently apply stale approval.

**Network partition:** separate local work can continue as *drafts*, but team-governed native commits pause. No client-side offline lease extension. On reconnect, new server epoch invalidates stale edits and forces revalidation.

## 5. Example team task

1. Lead uploads brief / selects model revision `R42`.
2. Two human engineers open a shared project; different local apps bound to the same server project.
3. Agent A prepares 2D grid layout in AutoCAD; Agent B checks existing Revit grid and structural elements in read-only mode.
4. Axiom detects overlapping spatial intent and raises one coordination issue, avoiding dual writes.
5. Lead approves source-of-truth decision (e.g. Revit grid authoritative; drawing follows after approval).
6. Axiom executes native Revit edit and verifies readback; AutoCAD agent prepares corresponding change against updated model-map revision.
7. Reviewer approves drawing change and IFC audit outcome. Room contains who/why/how and unresolved discrepancies.

## 6. Approval semantics

- Every approval specifies actor, timestamp, exact proposal SHA-256, project/model native IDs, intended revision, scope, risk class, allowed tool operations and expiry.
- A changed proposal or target document invalidates previous approval.
- High-risk engineering or destructive actions may require assigned qualified reviewer and independent lead, per organizational policy.
- Approval is **authorization to run an operation**, not a legal certification of engineering adequacy.

## 7. Change conflict UI

Show impacted object IDs, 3D/2D overlay when possible, existing active claims, owner names, geometry/property changes, source of constraint, alternatives and recommended resolution. Users can split task scopes, queue, abandon, request review or create a new competing proposal. The UI must not quietly merge incompatible engineering intents.

## 8. Isolation and retention

Tenant ID enforced at DB query and object-store access; project-level ACL filters retrieval and event streams; participants cannot browse other projects through LLM retrieval or MCP. Configurable retention for prompts, derived embeddings, raw model artifacts and preview images. Customer-owned on-prem deployment must be possible without Axiom vendor reading model data.

## 9. Team MVP acceptance tests

- Cross-tenant list/query/storage attempts fail even for guessed IDs.
- Two simultaneous writers claim same drawing: exactly one current lease wins.
- Stale worker with old epoch attempts host write: blocked.
- Revoked engineer cannot execute pending approval.
- Two project members see event stream without exposing secrets.
- Approver signing old proposal hash cannot authorize altered payload.
- Revit native ownership refusal surfaces as a non-success operation receipt.
- AutoCAD Xref updates do not mutate locked unrelated parent drawings.
