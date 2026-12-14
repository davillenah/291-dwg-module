# Introduction

This memo issues the multi-line diagrams of the boards of the installation. The drawings are produced from the circuits, protection devices and cable sections published by the low-voltage discipline; this memo draws them and calculates no engineering. The title block, sheet and symbols come from the drawing basis and the symbol library.

# Design data

## Layout

| Parameter | Value |
|---|---|
| Sheet format | @@SHEET_FORMAT@@ |
| Distance between circuit columns | @@PITCH@@ mm |
| Distance between conductors | @@CONDUCTOR_PITCH@@ mm |
| Poles of a single-phase circuit | @@POLES_SINGLE@@ |
| Poles of a three-phase circuit | @@POLES_THREE@@ |
| Drawing code prefix | @@CODE_PREFIX@@ |

## Boards and circuits

| Boards | Circuits | Sheets |
|---|---|---|
| @@BOARD_COUNT@@ | @@CIRCUIT_COUNT@@ | @@SHEET_COUNT@@ |

# General calculation methodology

Each board is a set of horizontal busbar lines, one per conductor, from which one column per circuit hangs: every conductor of the circuit goes down to the poles of its protection device and on to the load. Columns are spaced at a fixed distance and the board continues on a new sheet when the columns do not fit across the drawing area. Every symbol is taken by identifier from the library, the layers from the style catalogue and the sheet from the IRAM data.

# Calculation

The only checks are geometric: every protection device has a multi-line symbol for its pole count, the ports of the symbol are spaced like the busbar lines, and every column fits the height of the drawing area.

# Results

@@SHEETS_TABLE@@

# Conclusions

The conductors of every circuit are drawn from the busbar to its load or label. A change in the circuits or protection devices of the low-voltage discipline requires drawing again every sheet that reads them.

# References

- Circuits, protection devices and cable sections: low-voltage discipline, through the communication contract.
- IRAM 4504 and 4508 sheet data (values pending review); IEC 60617 symbols.

# Annexes

## Annex A - Input data

The input data are those of the design data section.
