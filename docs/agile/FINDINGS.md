# Findings

Internal technical findings. External facts with sources go to `knowledge/research.json` instead.

## FND-001 Symbol files of EPC-291 carried identifiers of a real project
The SVG text (`<desc>` and comments) and the catalogue field `source` of 100 symbols named sheets of a real project. They were removed in the port;
`tests/unit/test_symbols.py` now fails if such text comes back. Open: review any further port for the same pattern.

## FND-002 The layer catalogue mixed disciplines of other harnesses
146 roles in EPC-291, 38 of them photovoltaic. Only the 108 generic ones were ported. The discipline grouping test found that `plan.architecture-*`
had no discipline: fixed in the data.

## FND-003 The symbol files keep fixed texts and label slots outside the main group
In the ported SVG the group with the symbol id holds only the lines; the fixed texts (for example `MCB`) and the label slots are siblings in the root.
`SymbolLibrary.markup` returns everything that is drawn (without ports and metadata) with the slots filled; `svg_fragment` alone would lose the labels.

## FND-004 R12 DXF text is read in the code page of the file
Written as UTF-8, accents showed as two characters. `shared/dxf` now declares the Windows Latin code page (`ANSI_1252`) in the header, writes the file in it and escapes
the characters it lacks as U+XXXX sequences. Seen by rendering the example DXF with `ezdxf` and `matplotlib`.

## FND-005: the DXF files of the symbol library were ignored by git

`.gitignore` ignores every `*.dxf` and `tools/check_privacy.py` refused them, so the 227 DXF blocks added on
2026-12-15 (commit 628ddbb) stayed only on the local disk while the tests passed there. Both now allow DXF files
under `src/drawingharness/shared/symbols/library/` only. A test that needs files must be checked against
`git ls-files`, not only against the working tree.
