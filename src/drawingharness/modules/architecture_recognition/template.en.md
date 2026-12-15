# Introduction

This document presents the walls and openings recognized in the architectural plan the project hands over, to be used as the base of the drawings of the other disciplines.

# Design data

Source: @@SOURCE@@, with @@STROKES@@ strokes. Walls of @@THICKNESS_RANGE@@ m thickness and openings of @@OPENING_RANGE@@ m width are looked for.

# General calculation methodology

A stroke as thick as a wall is a wall drawn as a band; two parallel strokes as far apart as a wall is thick, overlapping along a good stretch, are its two faces. The thickness most of the candidates agree on, weighing each by its length and thickness, is the thickness of the walls of the plan. The candidates of that thickness are joined along their line into walls, and groups of walls much smaller than the building (dimensions, frames, texts) are left out.

A gap between two stretches of one line of wall, as wide as an opening, is a door when an arc of the plan swings in it, a window when strokes run along it, and an opening otherwise.

# Calculation

## Walls

@@TABLE_WALLS@@

## Openings

@@TABLE_OPENINGS@@

## Rooms

@@ROOMS@@

# Results

@@WALL_COUNT@@ stretches of wall @@THICKNESS@@ m thick and @@OPENING_COUNT@@ openings were recognized. The drawing @@DRAWING@@ holds them at real size and in millimetres.

![](./assets/architecture_recognition.png){ width=95% }

::: {custom-style="Anexo"}
Figure 1. Walls and openings recognized over the strokes of the source.
:::

# Conclusions

@@OPEN_MATTERS@@

# References

- Architectural plan handed over by the project.

# Annexes

## Annex A - Input data

The input data are the source of the plan, its units and the ranges and tolerances of the recognition.
