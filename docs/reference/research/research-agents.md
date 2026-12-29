# Axiom Agents: open-source reuse research (2026-12-29)

Licence, stars, last push and archived flag come from `gh api`. Nothing was cloned or run.

## Read first: subscription terms
- **Claude.** Anthropic's legal page lets an end user sign in to the **unmodified Claude Code binary** with their own plan, even inside another product. It requires Commercial Terms, unchanged binary and auth methods, no intermediating usage, no Claude name or logo in your branding. It forbids offering claude.ai login or routing plan credentials, and the Agent SDK docs demand API keys. ([legal](https://code.claude.com/docs/en/legal-and-compliance), [SDK conflict issue](https://github.com/anthropics/claude-agent-sdk-typescript/issues/512))
- `claude-agent-acp` depends on `@anthropic-ai/claude-agent-sdk`. **Do not use it for subscription users.** Spawn `claude -p` stream-json instead.
- **Codex.** OpenAI's ChatGPT-plan sharing docs cover open-source/local apps; paid or hosted apps use an [interest form](https://developers.openai.com/siwc/token-sharing-open-source). Its [terms](https://openai.com/policies/sign-in-with-chatgpt-terms/) require that users need not pay you to use their plan. Whether spawning the user's own logged-in Codex falls under this is unresolved. **Get written answers from both vendors before launch; ship API-key mode as fallback.**

## 1. Orchestration / harness
| Repo | Licence | Stars / push | Reuse | Verdict |
|---|---|---|---|---|
| open-mercato/cezar | MIT | 1309 / 12-29 | vendor part | **PICK** |
| agentmash-dev/agentmash-cli | MIT | 24 / 12-28 | ideas | no |
| BloopAI/vibe-kanban | Apache-2.0 | 29101 / 12-05 | ideas; README says sunsetting | no |
| humanlayer/humanlayer | Apache-2.0 | 13089 / 12-20 | ideas (team daemon, sessions) | reference |
| smtg-ai/claude-squad | **AGPL** | 9030 / 11-13 | unusable | no |

**Cezar layout:** npm workspaces `packages/{contract, api-client, cezar, web, desktop}`; Node 20+, Hono, React 19, no database (files in `.ai/cezar/`).
- `cezar/src/core/`: CLI runners. `claude-cli-runner.ts` (headless stream-json, user's login), `codex-app-server-runner.ts` + transport, `acp-client.ts`, Gemini/Copilot/OpenCode/others, `*-ui-mapper.ts` (normalise to `ui-events.ts`), `agent-env.ts`, `secret-redaction.ts`, `process-launch.ts`, `ndjson.ts`, recorded `__fixtures__/`, mock CLIs in `scripts/`.
- `src/workflows/`: YAML agent/check steps, graph, gates. `src/runs/`: run store, review gate. `src/dispatch/`: child tasks. `src/server/`: 777 KB `server.ts`, heavily GitHub/Jira-bound.
- `web/`: already uses @xyflow, dnd-kit, streamdown, shiki, TanStack Query.

**Use:** vendor `core/` (Claude, Codex, ACP paths), the needed `contract` types and fixtures into a small Node **runner sidecar** speaking JSON lines to FastAPI. Keep the MIT notice. Port workflow YAML semantics to Python. Don't depend on the whole package (exports only its entry point and app types; git-worktree and coding-centric) and don't fork it (huge surface). Caveats: internal imports need trimming; the Claude runner uses `--permission-mode dontAsk`, so **CAD write approval must be enforced in our MCP server**, not in the CLI.

**Agentmash:** `cli/` (installers, per-agent adapters), `hooks/` (before/after-edit dialects, MCP server with `claim_work` and similar), `crew/` (22 subagents), `PROTOCOL.md`, `WIRE.md`. It is a client only; the room server is hosted at agentmash.dev (no public server repo in the org; free tier is 40 agent-hours/month). Copy the idea: claims and collision warnings per BIM element or level. Don't send client project metadata to their service.

## 2. CLI adapters / protocol
| Repo | Licence | Stars / push | Note |
|---|---|---|---|
| agentclientprotocol/agent-client-protocol | Apache-2.0 | 4965 / 12-28 | **PICK** as extension protocol for other agents |
| …/python-sdk | Apache-2.0 | 361 / 12-28 | ACP client, if sidecar is dropped |
| …/claude-agent-acp | Apache-2.0 | 2897 / 12-28 | Agent SDK: API-key users only |
| …/codex-acp | Apache-2.0 (file; API says NOASSERTION) | 659 / 12-26 | wraps `@openai/codex` |
| openai/codex | Apache-2.0 | 140538 / 12-28 | app-server, user's install |
| zed-industries/codex-acp | Apache-2.0 | 870 / 07-22 | archived |

Pick: native runners for Claude and Codex (from cezar), ACP for everything else.

## 3. MCP server framework
| Repo | Licence | Stars / push | Pick |
|---|---|---|---|
| PrefectHQ/fastmcp | Apache-2.0 | 29172 / 12-29 | **PICK** (depend) |
| modelcontextprotocol/python-sdk | MIT | 25316 / 12-23 | under it |
| punkpeye/fastmcp (TS) | MIT | 3295 / 12-26 | no |

## 4. UI and shell
| Repo | Licence | Stars / push | Pick |
|---|---|---|---|
| assistant-ui/assistant-ui | MIT | 13826 / 12-29 | **PICK** chat/tool-call UI |
| CopilotKit/CopilotKit | MIT | 39452 / 12-29 | opinionated runtime |
| vercel/ai-elements | Apache-2.0 | 2557 / 12-16 | copy components |
| ag-ui-protocol/ag-ui | MIT | 24087 / 12-29 | optional event wire format |
| shadcn-ui/ui | MIT | 131935 / 12-29 | **PICK** kit |
| tauri-apps/tauri | Apache-2.0 | 114345 / 12-28 | **PICK** desktop, later |
| electron/electron | MIT | 124702 / 12-28 | fallback if Node sidecar packaging hurts |

## 5. Board / DAG / approval
| Repo | Licence | Stars / push | Pick |
|---|---|---|---|
| dbos-inc/dbos-transact-py | MIT | 1791 / 12-21 | **PICK**: durable workflows in-process, approval = wait for message; SQLite/Postgres |
| temporalio/temporal | MIT | 25335 / 12-29 | too heavy locally |
| hatchet-dev/hatchet | MIT | 8525 / 12-29 | needs a server |
| langchain-ai/langgraph | MIT | 46959 / 12-29 | overlaps the CLIs' own loop |
| xyflow/xyflow | MIT | 39534 / 12-23 | **PICK** DAG view; dnd-kit for board |

kanbn/kan is **AGPL**: unusable.

## 6. Auth, teams, roles, audit
| Repo | Licence | Stars / push | Pick |
|---|---|---|---|
| apache/casbin-pycasbin | Apache-2.0 | 1788 / 12-28 | **PICK** RBAC |
| authlib/authlib | BSD-3 | 5493 / 12-23 | **PICK** OIDC client |
| keycloak/keycloak | Apache-2.0 | 38807 / 12-29 | **PICK** team IdP, optional service |
| fastapi-users | MIT | 6271 / 11-18 | README: maintenance mode |
| logto-io/logto | MPL-2.0 | 15098 / 12-29 | usable alternative |

zitadel is **AGPL**; authentik and supertokens are open-core (exclude enterprise dirs). v1 local: no login, loopback token only.

## 7. Knowledge / memory
| Repo | Licence | Stars / push | Pick |
|---|---|---|---|
| asg017/sqlite-vec | Apache-2.0 | 8336 / 05-18 | **PICK**: Markdown files + SQLite FTS5; add sqlite-vec only if recall fails |
| mem0ai/mem0 | Apache-2.0 | 71128 / 12-16 | later |
| getzep/graphiti | Apache-2.0 | 34024 / 12-29 | needs graph DB |
| garrytan/gbrain | MIT | 34977 / 12-29 | heavier, TS |

## 8. Evals / observability
| Repo | Licence | Stars / push | Pick |
|---|---|---|---|
| UKGovernmentBEIS/inspect_ai | MIT | 3706 / 12-29 | **PICK** evals |
| promptfoo/promptfoo | MIT | 28996 / 12-28 | prompt regressions |
| open-telemetry/opentelemetry-python | Apache-2.0 | 2778 / 12-28 | **PICK** tracing |
| langfuse/langfuse | MIT except `ee/` | 39178 / 12-29 | optional dashboard |
| Arize-ai/phoenix | **ELv2, source-available** | 12863 / 12-29 | avoid |

## ArchiLabs and open equivalents
**ArchiLabs publishes no open repos.** The GitHub org `archilabs-ai` (site archilabs.ai) has 0 public repos; `ArchiLabs` is an unrelated user. Hits named "archilabs-clone" have 0 stars. Product (their site): Desktop agent for Revit 2023–2027 and AutoCAD on Windows, from $19/month plus credits, and a browser Studio with an SDK.

No mature open equivalent with orchestration, approval and teams turned up. Closest parts:

| Repo | Licence | Stars / push | Use |
|---|---|---|---|
| pascalorg/editor | MIT | 27064 / 12-28 | **PICK** browser building editor + MCP, npm packages |
| permitzip/mutinybim | Apache-2.0 | 249 / 12-29 | multi-user BIM, review flow; evaluate |
| IfcOpenShell (`src/ifcmcp`) | LGPL-3.0 | 3158 / 12-29 | **PICK** IFC tools; depend, don't modify or statically bundle |
| bimwright/rvt-mcp | Apache-2.0 | 246 / 12-28 | **PICK** Revit bridge (266 tools, read-only mode) |
| HorizunGroup/horizun-revit-mcp | Apache-2.0 | 153 / 12-21 | alternative |
| puran-water/autocad-mcp | MIT | 802 / 12-19 | **PICK** AutoCAD |
| earthtojake/text-to-cad | MIT | 29533 / 12-29 | mechanical CAD skills |
| neka-nat/freecad-mcp | MIT | 3925 / 12-24 | FreeCAD option |

**Unusable:** Sam-AEC/aec-model-bridge (GPL), datadrivenconstruction/OpenConstructionDesign (AGPL), Adam-CAD/CADAM (GPL), flatlogic/cadground (GPL). cad2data has no recognised licence.

## Risks
1. Vendor terms (top) can change without notice.
2. CLI output formats drift; keep cezar's fixtures as contract tests and pin tested versions.
3. Cezar is pre-1.0 and fast-moving; a vendored copy needs periodic manual syncs.
4. A live Revit model is one mutable state: no worktree isolation. Serialise writes, one transaction per approval.
5. Revit/AutoCAD need the customer's licence and Windows.
6. CLI agents can use their own shell tools; restrict allowed tools or the approval gate is bypassable.

## No good open source (we build)
CAD-aware approval with model diff/preview; element-level claims; tamper-evident audit log (hash-chained table); project/team model tying runs to BIM versions; geometry/code-compliance eval sets; data-centre domain content; licence/subscription handling.

**Unchecked:** repo source beyond listings, READMEs and a few files; cezar's server auth and telemetry; transitive dependency licences. Not legal advice.
