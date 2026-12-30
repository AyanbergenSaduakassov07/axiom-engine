# Connectors — Revit and AutoCAD add-ins

Typed commands the Revit and AutoCAD add-ins expose, mapped to operations in `server/app/model.py` (the engine). Add-ins carry no arbitrary code execution (Revit) and no LISP execution (AutoCAD); they only send typed commands to the engine through the app.

## Command set (both add-ins)

| Command | Meaning | model.py op(s) |
|---|---|---|
| list loaded types | Enumerate family types (Revit) / block definitions (AutoCAD) in the open document | none — reads document content only |
| place | Place an instance of a loaded type at a point | `wall.create`, `door.create`, `window.create`, `column.create`, `beam.create`, `slab.create`, `roof.create`, `space.create`, `grid.create` (`model.py:42`–`273`) |
| edit | Change an existing element's geometry or properties | `element.set`, `wall.move`, `element.move`, `element.copy`, `element.rotate`, `element.mirror`, `element.offset`, `wall.corner`, `wall.type`, `property.set`, `element.delete` (`model.py:68`–`259`) |
| read back | Report the document as element ids, types, positions, and property sets since the last known revision | `diff(old, new)` returns added / changed / removed element ids (`model.py:703`) |

Read-back returns the engine's revision digest; nothing in the document changes without a human approval through the app.

## Placement and approval

Add-ins run on Windows, inside Revit or AutoCAD. Commands reach the engine only through the app/server; the add-in never calls host APIs directly on the model — `server/app/model.py` owns every change and validates it on `apply`. Agents propose; only a human approves and applies (PRODUCT_DESIGN.md §5).

## What needs Windows

- Revit and AutoCAD add-ins are Windows desktop add-ins; they cannot be built or tested on this machine — no Windows test machine is available yet (PRODUCT_DESIGN.md §4).
- Until a Windows machine exists, `.rvt` generation can go through Autodesk's paid cloud API (APS); that path is untested.
- The engine (`server/app/model.py`) runs on any platform and needs no Windows.

## Unverified API claims (mark before relying on them)

- Revit add-in adapted from `bimwright/rvt-mcp` (Apache-2.0), arbitrary code execution removed — **unverified**: command names, family-type listing, and place/edit/read-back behaviour against the Revit API not yet tested on Windows.
- AutoCAD add-in adapted from `puran-water/autocad-mcp` (MIT), LISP execution removed — **unverified**: block listing and insert/edit behaviour against the AutoCAD/ObjectARX API not yet tested on Windows.
- APS `.rvt` generation path — **unverified**.
- No compatibility claim ("opens in Revit / AutoCAD") is made until a file has actually been tested in the host application (PRODUCT_DESIGN.md §4).

Record verified claims here once tested on a Windows machine.
