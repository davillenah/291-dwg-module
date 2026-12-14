# Communication contract 1.0

The only agreement between harnesses. Each discipline keeps its own engine.

## Envelope
```json
{
  "contract_version": "1.0",
  "discipline": "drawing",
  "project": "reference-project",
  "module": {"id": "design-basis", "version": "1.0.0"},
  "revision": "<sha256 of outputs>",
  "outputs": [{"name": "drawing.sheet_count", "value": 12, "unit": "-", "origin": "calculated", "status": "preliminary"}],
  "requests": [{"name": "lv.board_design", "from_discipline": "low-voltage", "reason": "board data for the single-line diagram"}]
}
```

| Field | Rule |
|---|---|
| `name` | dotted lower_snake_case, unique in the envelope |
| `unit` | mandatory; `-` if dimensionless |
| `origin` | `input`, `calculated`, `declared` |
| `status` | `preliminary` (default), `verified` |
| `revision` | content hash; a mismatch rejects the file |

## Exchange file
`.drawingharness/build/exchange.json` holds `discipline`, `project` and `modules` (a list of envelopes). It also holds
`synthetic_data: true` when the inputs are invented; such a file is never handed over.

## Consuming another discipline
Save one envelope as JSON, list it in `project.json` under `imports`, and require its output names.

## Validation and change
- `schemas/envelope.schema.json` describes the structure for consumers in any language.
- `python -m drawingharness validate <file>` rejects non-compliant files.
- Each run lists the outputs that changed since the previous one.
- A different major `contract_version` is rejected.

## Current limits
- `imports` reads single envelopes, not a whole exchange file.
- `requests` are transported and validated, but nothing answers them automatically yet.
- The revision detects accidental edits; it is not a signature.

## What this harness consumes and publishes
| Module | Consumes (from `low-voltage`) | Publishes |
|---|---|---|
| `design-basis` | nothing | `drawing.sheet_format`, `drawing.scale_denominator`, `drawing.units`, `drawing.disciplines`, `drawing.title_block`, `drawing.free_zone`, `drawing.identity`, `drawing.modifications_list` |
| `multi-line-diagram` | same as `single-line-diagram` | `multiline.sheets` |
| `sheet-list` | `diagram.sheets`, optional `multiline.sheets`, `drawing.title_block` | `sheets.list` |
| `transmittal` | `sheets.list`, sheets, `drawing.title_block` | `transmittal.document` |
| `single-line-diagram` | `supply.system`, `loads.boards`, `loads.circuits`, `protection.devices`, `feeders.sections` | `diagram.sheets` |

The consumed names and row keys are those of the `cad-bim` profile of the low-voltage harness. The example imports a fictitious
envelope (`examples/office-building/imports/low-voltage.json`) built with the engine's own `Envelope` class.
