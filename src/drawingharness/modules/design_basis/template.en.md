# Introduction

This memo sets the drawing basis of the project: the sheet, the scale, the units, the disciplines in scope and the title block data that every drawing must follow. It calculates no engineering: it validates what the project declares and the area of the sheet left free for the drawing. The sheet values come from the IRAM data of the harness and stay pending review until a person approves them.

# Design data

## Project

| Item | Value |
|---|---|
| Client | @@CLIENT@@ |
| Site | @@SITE@@ |
| Locality | @@LOCALITY@@ |

## Sheet and scale

| Parameter | Value |
|---|---|
| Sheet format | @@SHEET_FORMAT@@ |
| List of modifications over the title block | @@MODIFICATIONS_LIST@@ |
| Scale | @@SCALE@@ |
| Drawing units | @@UNITS@@ |
| Disciplines in scope | @@DISCIPLINES@@ |

## Title block

| Field | Value |
|---|---|
| Company | @@COMPANY@@ |
| Drawn by | @@DRAWN_BY@@ |
| Checked by | @@CHECKED_BY@@ |
| Approved by | @@APPROVED_BY@@ |
| Revision | @@REVISION@@ |
| Status | @@STATUS@@ |
| Issue date | @@ISSUE_DATE@@ |

# General calculation methodology

The only calculation is geometric. The useful zone of the sheet is the area inside the coordinate strip; the drawing area is that zone less a band across its full width, as high as the title block and, when it is used, the list of modifications. The real size covered is the paper size times the scale denominator.

# Calculation

The sheet geometry is read from the standards data (IRAM 4504 and 4508). Nothing is fixed in the code.

# Results

| Result | Value |
|---|---|
| Free drawing area on paper | @@FREE_WIDTH@@ mm × @@FREE_HEIGHT@@ mm |
| Real size covered at the scale | @@REAL_WIDTH@@ m × @@REAL_HEIGHT@@ m |

# Conclusions

Every drawing of the project takes the sheet, scale, units and title block data from here. A change in these data requires drawing again every sheet that reads them.

# References

- IRAM 4504 and IRAM 4508 (values pending review).
- Data supplied by the project.

# Annexes

## Annex A - Input data

The input data are those of the design data section.
