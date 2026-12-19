# Introduction

This document sets the route of every circuit over the drawn trays and conduits, its length and the size of each raceway from the cables it carries.

# Design data

The network has @@NODES@@ nodes and @@STRETCHES@@ stretches, declared by the project. The circuits and the section of their cables are those of the low-voltage design. Fill limits: @@TRAY_FILL@@ % in a tray and @@CONDUIT_FILL@@ % in a conduit for one, two or more cables; a fill above @@NEAR@@ % of the limit is reported as close.

# General calculation methodology

Each circuit takes the shortest way from its origin to its destination through the nodes the project names. A conduit carries one circuit and is blocked for the others; a tray carries all that pass. A plenum adds its height once to every circuit that goes through it. The length of each stretch is the distance between its nodes.

Each raceway takes the smallest commercial size whose free section holds that of its cables within the fill limit. The outside diameter of each cable is that of the next section up in the table of the project.

# Calculation

## Routes

@@TABLE_ROUTES@@

## Raceways

@@TABLE_RACEWAYS@@

# Results

@@ROUTED@@ circuits have a route. The drawing @@DRAWING@@ holds the network with the size of each stretch, at real size and in millimetres.

![](./assets/cable_routing.png){ width=95% }

Tray parts counted on the drawing (straights in whole sections):

@@TRAY_BILL@@

::: {custom-style="Anexo"}
Figure 1. Cable routes and raceway fill.
:::

# Conclusions

@@OPEN_MATTERS@@

# References

- Circuits and sections handed over by the low-voltage design through the communication contract.

# Annexes

## Annex A - Input data

The input data are the nodes, the stretches, the requested routes, the table of cable diameters and the commercial sizes of trays and conduits.
