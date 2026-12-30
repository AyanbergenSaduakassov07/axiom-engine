# Axiom Agents — Product Design

Status: approved design direction (2026-12-30). Implementation status is tracked honestly in [AUDIT.md](AUDIT.md) and [PLAN.md](PLAN.md). Positioning: [VISION.md](VISION.md).

## 1. Product summary
**Axiom Agents** specializes Orca's desktop app and agent orchestration for construction engineering. An engineer briefs a team of AI agents, watches them work in sandboxes, reviews an exact before/after diff with cited checks, approves one proposal, and delivers the result into Revit or AutoCAD.

- **Not a Revit or AutoCAD replacement.** Firms finish and deliver in the tools they already use.
- **Bring your own AI plan.** Users run Claude Code, Codex, and other agents on their own subscriptions or API keys (subject to vendor written terms — see Section 6).
- **Zero unapproved changes.** Agents propose; only a human approves and applies.

## 2. Team flow
Axiom Agents operates as a coordinated team of specialized roles rather than one generalist agent. Each role's procedure lives in `skills/<role>/SKILL.md`.

```mermaid
flowchart LR
    B["Brief"] --> DB["Design basis"]
    DB --> O["Options"]
    O --> P["Human picks"]
    P --> D["Private drafts by storey/zone"]
    D --> M["Merge"]
    M --> C["Clash & norm checks"]
    C --> K["Independent checker"]
    K --> A["One human approval"]
```

### Shared memory
- **Design basis:** site, intended building use, loads, applicable norm pack, assumptions, and open questions.
- **Decision log:** decisions made during the run and who made them.
- **Missing data rule:** missing data becomes an explicit question to the human, never a silent guess.

### Roles (`skills/<role>/SKILL.md`)
| Role | Responsibility | Key boundary |
|---|---|---|
| `lead` | Brief intake, design basis, options, delegation, final proposal packaging | Does not approve, apply, or check its own work |
| `architect` | Rooms/spaces, walls, doors, windows, slabs, roofs, stairs, 2D plans | Uses loaded project types only; no compliance claims |
| `structural` | Grids, columns, beams, structural slabs, openings, schematic placeholders | No structural calculations or sign-off |
| `mep` | Risers, shafts, plant rooms, schematic routing zones, fixture placeholders | Coordination placeholders only; no sizing guarantees |
| `fire-accessibility` | Egress routes, compartmentation flags, accessible paths, missing-input flags | Relies on project norm pack; never quotes thresholds from memory |
| `bim-coordinator` | Merges drafts, checks claims/datums, runs clash/norm/IDS checks, exchange readiness | Does not force-merge conflicts or review its own work |
| `quantity-surveyor` | Extracts quantities, areas, counts, revision deltas, CSV schedules | No invented unit prices or certified BoQs |
| `checker` | Independent read-only audit of scope, binding, checks, and honesty | **Never reviews its own work** |

## 3. Engineering knowledge and norm layers
Models do not know building norms reliably. Engineering knowledge therefore lives outside model memory, in versioned project artifacts checked by code.

| Layer | Purpose |
|---|---|
| 1. Role skills (`skills/<role>/SKILL.md`) | Procedure: how each engineer role works, what it may claim, and when to stop and ask |
| 2. Project norm pack | Per-jurisdiction register (edition, status, verifier), rules written as code, IDS files, and tests |
| 3. Clause lookup | Returns clause text and citation strictly from the project's configured pack (`norm_search`, planned) |
| 4. Checks | Code rules run on proposals; every result is `pass`, `fail`, `needs input`, or `UNKNOWN` with its clause |
| 5. Human verification | A named engineer confirms a rule against the official text before it counts as verified |

### Jurisdictions
- **First:** Kazakhstan (СН РК, СП РК, national Eurocode annexes).
- **Next:** Eurocodes and ISO 19650 / buildingSMART IDS.
- **Later:** other jurisdictions per customer, only with permission/licence for the text.

### Hard rules for norms
- Every check result is `pass`, `fail`, `needs input`, or `UNKNOWN`, with its clause citation when available.
- Unrun or unsupported checks are always `UNKNOWN`, never `pass`.
- Agents never quote norm values or clause numbers from memory.
- Rules from unverified or draft documents are labeled unverified.
- No compliance guarantees, no regulatory sign-off, and no structural-calculation claims.
- Required before relying on norms: written permission to use norm texts, and a named engineer to verify rules.

## 4. Revit and AutoCAD environment
We do not build our own Revit. Revit and AutoCAD stay the real modelling and delivery environment.

- **Use the user's loaded content:** agents reference families, blocks, and templates already present in the user's project. We copy and ship no Autodesk content.
- **Revit connector (planned):** Windows add-in exposing typed commands (`list loaded types`, `place`, `edit`, `read back`), adapted from `bimwright/rvt-mcp` (Apache-2.0) with arbitrary code execution removed.
- **AutoCAD connector (planned):** same typed-command approach, adapted from `puran-water/autocad-mcp` (MIT) with LISP execution removed.
- **Our viewer and element model:** stays small; used for preview, before/after approval diffs, and work without a CAD/BIM licence (IFC and DXF).
- **Open-source engines:** IfcOpenShell and ezdxf for model/drawing engines; FreeCAD only for opening/inspecting results. No GPL or AGPL tools or dependencies. None replaces Revit for delivery.
- **Current hardware constraint:** no Windows machine is available yet. Build add-ins once a Windows test machine is available; Autodesk's paid cloud API (APS) is the alternative path for `.rvt` generation.
- **Compatibility claim rule:** do not claim an exported file "opens in Revit" or "opens in AutoCAD" until it has actually been tested there.

## 5. Architecture
```mermaid
flowchart TB
    subgraph App["Axiom Agents App (Orca fork)"]
        UI["Agents, tasks, sandboxes, CAD/BIM pane, proposals, norms panel"]
    end
    subgraph Engine["Engine (axiom/engine — outside agent sandbox)"]
        M["Element model & history"]
        CH["Norm, IDS & clash checks"]
        AP["Proposal digest, approval & audit"]
    end
    subgraph Knowledge["Knowledge (axiom/knowledge)"]
        SK["Role skills (skills/)"]
        NP["Norm packs (register, rules, IDS, tests)"]
    end
    subgraph Connectors["Connectors (axiom/connectors — Windows)"]
        RV["Revit add-in (typed commands, no code exec)"]
        AC["AutoCAD add-in (typed commands, no LISP)"]
    end

    UI --> Engine
    Knowledge --> UI
    Knowledge --> Engine
    Engine --> Connectors
```

- **App (the Orca fork):** manages agents, tasks, sandboxes, CAD/BIM pane, proposals view, and norms panel.
- **Engine (our current Python server):** runs **outside** the agents' sandbox; owns the model, checks, approvals, revision digests, and audit history. Agents can propose, never approve or apply.
- **Connectors (Windows):** Revit and AutoCAD add-ins reached **only through the engine** via typed commands.

### Repository and rebranding plan
- **Single repository (`Axiom Agents`):** the Orca fork plus our code in new folders: `axiom/engine`, `axiom/knowledge`, and `axiom/connectors`. Existing repo content moves in without overwriting anything.
- **Visibility:** keep the repository private until the rebrand is complete. (The current `axiom-agents` repo is public.)
- **Visible rebrand:** rename every visible "Orca" — name, icons, links, app ID, updater, telemetry, and commands. Keep Lovecast's MIT copyright notice as required by the MIT licence.
- **Internal identifiers:** recommended to leave internal names and folders unchanged so upstream Orca updates do not become manual merges.
- **Interface:** keep Orca's design language and add Axiom's engineering panes.

## 6. Business assumptions (all marked untested)
| Assumption | Status | How to test |
|---|---|---|
| First users are BIM technicians and small design firms in Kazakhstan | **Untested** | Five structured user interviews |
| First weekly job to automate is a plan or brief to a checked model with quantities | **Untested** | Validate in five interviews and pilot runs |
| Revenue model: subscription per seat while users bring their own AI plan | **Untested** | Pricing interviews + paid pilot |
| Vendors permit using users' own AI subscriptions inside a paid product | **Untested** | Obtain written terms from each AI vendor before launch |
| Product name "Axiom Agents" is clear to use publicly | **Untested** | Complete trademark check |
| Norm texts may be stored, shown, and sent to AI providers | **Untested** | Obtain written publisher permission |

## 7. Order of work and exit tests
1. **Rebrand and make safe** (remove LGPL HEIC and Agent SDK chats): builds, runs, no visible "Orca". Then push.
2. **Engine inside the app, with a sandbox:** an agent can propose but cannot approve. Fix the stair error.
3. **Team roles and design basis:** one brief produces one checked proposal.
4. **Norm pack:** results cite clauses; an engineer verifies the first rules.
5. **Pilot on IFC and DXF** with real engineers.
6. **Revit add-in, then AutoCAD** (requires Windows machine and licences).

## 8. Open decisions
- Private repo until rebranded? **Default: Yes.**
- Leave internal Orca names and folders unchanged for easier upstream merges? **Default: Yes.**
- Product name "Axiom Agents", pending trademark check? **Default: Yes.**
- Who provides a Windows test machine and who verifies norm rules? **Open.**
