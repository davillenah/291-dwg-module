# ADR 0008: the DXF block is the master drawing of every electrical symbol

Date: 2026-12-15. Status: accepted (asked by the owner).

## Context
Each electrical symbol had an SVG and a DXF made by different tools, kept in several places, and they drifted apart:
the SVGs had gained a type label (ACB, MCB, ...) and slot examples that the DXFs lacked. The owner edits symbols in a
CAD program and asked that a change made in the DXF update the SVG, never the other way round.

## Decision
- The DXF block of a symbol (`library/<folder>/<file>.dxf`, block named like the file) is its master drawing: lines,
  polylines, texts, solids, solid hatches and the ATTDEF label slots.
- `python harness.py symbols sync` writes every SVG again from its DXF, and the catalogue record (view box, size, fixed
  texts, slot positions). The catalogue keeps what a block cannot hold: ports, titles, slot examples, equivalences.
  `symbols sync --check` lists the SVGs out of date; a test fails while any is.
- Every generated SVG says in its first comment that it comes from the DXF and must not be edited.
- An entity the reader does not support is an error that names it, never a silent omission.
- The SVG to DXF converter (`shared/dxf/svg_blocks.py`) stays: drawings still use it to write their DXF, and it can
  rebuild a block from an SVG if a DXF is ever lost.
- The DXF files of the library are harness material: `.gitignore` and `tools/check_privacy.py` allow them only there.

## Migration
Before the switch, the 220 texts present only in the SVGs (type labels) were written into the DXF blocks, and the
407 slot examples present only in the SVGs were written into the catalogues, so the switch lost nothing: lines,
texts and slots of the 227 symbols were compared before overwriting.

## Consequences
Curves arrive as the polylines of the DXF, not as SVG Bézier paths; the rendered drawings were checked by eye.
Plan symbols (`plan-arch-symbol`) have no DXF yet and keep their SVG as the drawing.
