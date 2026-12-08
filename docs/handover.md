# Design handover

This harness resolves the electrical design. Diagrams, plans, 3D and BIM models, and any CAD tool or MCP server belong
to an independent harness (`modeler3d-harness`), which receives one envelope of the communication contract.

```
python harness.py run ../00-projects/<project>/<language>/drawing
python harness.py handoff ../00-projects/<project>/<language>/drawing --profile <profile>
```

The result is `.drawingharness/build/handoff/<profile>.json` inside the project. The requested names are listed in
`handoffs/<profile>.json`; asking for something nobody publishes is an error.

## Profiles
None yet. The first one, for the drawing and 3D harness, is defined with the first module that publishes a design
(see `docs/agile/PRODUCT_BACKLOG.md`).

## Limits
The file holds project data: it stays with the project and is never committed.
