# Introduction

This document checks that the elements of the different disciplines do not interfere: that they do not occupy the same space, that they keep the separations asked between disciplines and that none sits in the maintenance space of an equipment.

# Design data

@@ELEMENTS@@ elements of the disciplines @@DISCIPLINES@@ are checked, with their run in plan, their width, their band of heights and the free space each equipment asks for. The separations between disciplines are declared by the project:

@@TABLE_RULES@@

# General calculation methodology

Each element is a run in plan with a width and a band of heights. Between two elements of different disciplines the gap in plan, less their half widths, and the gap in height are measured; the gap in space combines both. There is a clash when the gap in space is zero or negative; the maintenance space is invaded when, at the same heights, the gap in plan is under the free space one of them asks for; and the clearance is short when the gap is under the one asked between their disciplines. Each pair takes the rule that names it most specifically. Elements of one discipline are not compared: their coordination is that discipline's work.

# Calculation

@@TABLE_CLASHES@@

# Results

@@HARD@@ clashes, @@MAINTENANCE@@ invaded maintenance spaces and @@CLEARANCE@@ short clearances were found.

# Conclusions

@@OPEN_MATTERS@@

# References

- Elements and separations declared by the project.

# Annexes

## Annex A - Input data

The input data are the elements of each discipline and the separations asked between disciplines.
