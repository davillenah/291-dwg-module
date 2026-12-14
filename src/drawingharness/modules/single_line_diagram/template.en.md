# Introduction

This memo issues the single-line diagrams of the boards of the installation. The drawings are produced from the circuits, protection devices and cable sections published by the low-voltage discipline; this memo draws them and calculates no engineering. The title block, sheet and symbols come from the drawing basis and the symbol library.

# Design data

## Layout

| Parameter | Value |
|---|---|
| Sheet format | @@SHEET_FORMAT@@ |
| Distance between circuit columns | @@PITCH@@ mm |
| Margin to the edge of the drawing area | @@MARGIN@@ mm |
| Circuit columns per sheet | @@COLUMNS@@ |
| Drawing code prefix | @@CODE_PREFIX@@ |

## Boards and circuits

| Boards | Circuits | Sheets |
|---|---|---|
| @@BOARD_COUNT@@ | @@CIRCUIT_COUNT@@ | @@SHEET_COUNT@@ |

# General calculation methodology

Each board is a horizontal busbar from which one column per circuit hangs: protection device, cable and load, joined port to port. Columns are spaced at a fixed distance and the board continues on a new sheet when the columns do not fit across the drawing area. Every symbol is taken by identifier from the library, the layers from the style catalogue and the sheet from the IRAM data.

# Calculation

The only checks are geometric: every circuit has a symbol mapped for its protection, cable and load, and its column fits the height of the drawing area.

# Results

@@SHEETS_TABLE@@

# Conclusions

@@OPEN_MATTERS@@

# References

- Circuits, protection devices and cable sections: low-voltage discipline, through the communication contract.
- IRAM 4504 and 4508 sheet data (values pending review); IEC 60617 symbols.

# Annexes

## Annex A - Input data

The input data are those of the design data section.
