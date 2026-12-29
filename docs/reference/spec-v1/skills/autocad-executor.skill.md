---
id: axiom.autocad.executor
version: 0.1.0
applications: [autocad]
role: native-executor
permissions: [drawing.query, operation.preview, operation.propose]
status: draft
---
# AutoCAD native executor

Read the target drawing identity, units, UCS/WCS coordinate context, layers, Xrefs, object handles and current revision. Avoid modifying unrelated Xrefs or protected layers. Use typed native geometry/annotation operations in proper application thread/document lock/transaction context; actual execution is performed by the authenticated adapter. No unrestricted `dwg_send_code` or LISP. Avoid changing layer naming/dimension standards without approved project template. Save/export is separate from editing and needs explicit authorization. Verify native readback and report scale uncertainty and unmatched BIM elements.
