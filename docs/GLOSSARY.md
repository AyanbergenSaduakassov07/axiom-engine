# Glossary

| Term | Meaning |
|---|---|
| Project | One building model and its history |
| Revision | Immutable model file with a hash and a parent |
| Operation | One typed change, such as `wall.create` |
| Proposal | Operations plus base revision, diff and digest, waiting for a human |
| Receipt | Record of what was applied, by whom, from what |
| Backend | What executes operations: IFC, cloud Revit, live Revit, AutoCAD |
| Attach mode | The user's own agent connects to our MCP server |
| Launch mode | We start the user's installed agent inside our app |
| Claim | Temporary ownership of a scope so agents do not collide |
| IFC | Open building model file format |
| APS | Autodesk Platform Services, Autodesk's cloud APIs |
| Element document | The typed list of elements that is one revision; IFC is generated from it |
| Composer | Stage 5 part that joins several agents' operations into one proposal |
