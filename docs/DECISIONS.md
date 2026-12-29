# Decisions

On 2026-12-29 the owner asked the agent to finalize the stack and open decisions.

| # | Decision | Why |
|---|---|---|
| 1 | Axiom Studio is one brand over three separate products and repos | Owner |
| 2 | Axiom Agents repo sits beside Axiom BIM | Separate products; Axiom BIM's remote is public |
| 3 | Users plug in their own agents | Owner |
| 4 | Reuse open source for every module | Owner |
| 5 | **Stack:** Python 3.12 (server, engine), TypeScript/React (web, runner sidecar), C# (Autodesk add-ins only), SQLite then Postgres. We write no Rust or Go | IFC libraries are Python, Cezar's runners are TypeScript, Autodesk requires .NET. A third language slows one builder; agent runs are limited by model calls, not server speed. Rust enters only as reused binaries (Tauri, maybe BIMCraft) |
| 6 | Licence-free workspace first, then cloud Revit, then live Revit/AutoCAD | No Windows or licence today |
| 7 | One proposal loop, typed operations, no code tools | Safety |
| 8 | Vendor Cezar's runners into a Node sidecar | Reuse without its git-coding model |
| 9 | Never the Agent SDK with subscription login | Anthropic terms |
| 10 | Pascal editor is not the core | Lossy IFC |
| 11 | Engine choice (IfcOpenShell or BIMCraft) is decided by spike P0.5 | BIMCraft covers roofs, stairs and agent control but is very new |
| 12 | No open-source tool replaces Revit/AutoCAD for delivery (`ALTERNATIVES.md`) | Maturity, families, file formats |

Supersedes the old spec's Rust core (`reference/spec-v1`).
