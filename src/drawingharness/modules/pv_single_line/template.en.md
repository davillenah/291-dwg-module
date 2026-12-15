# Introduction

This document presents the single-line diagram of the photovoltaic generator: how the strings are grouped on each MPPT input, the switching and surge protection on the direct current side of each inverter, and its alternating current output.

# Design data

The strings, the module, the inverter, the section of the DC cables and the AC feeder are those of the photovoltaic design, received through the communication contract. The DC surge protection is the one the project declares: class @@SPD_CLASS@@, impulse current @@SPD_KA@@ kA. The sheets are format @@SHEET_FORMAT@@ with the title block of the drawing basis.

# General calculation methodology

One sheet is drawn per inverter. Each string is shown with the symbol of the photovoltaic generator, labelled with the number and power of its modules. The strings of one MPPT input join on a bar; from each bar a line goes down, through its DC switch, to the DC bar of the inverter, where the surge protection hangs. Under the inverter the cable and the protection of its AC output are drawn.

# Calculation

@@MPPT_TABLE@@

# Results

@@SHEETS_TABLE@@

@@SHEET_COUNT@@ sheets were issued, as SVG and DXF.

# Conclusions

@@OPEN_MATTERS@@

# References

- Strings, inverter, module and feeders handed over by the photovoltaic design through the communication contract.
- Symbols to IEC 60617, from the library of the harness.

# Annexes

## Annex A - Input data

The input data of the single-line are the pitch between strings, the margins, the height of the texts, the prefix of the sheet codes and the DC surge protection.
