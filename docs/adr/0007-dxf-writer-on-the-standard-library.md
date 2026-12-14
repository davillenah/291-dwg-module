# ADR 0007: the DXF writer uses the standard library only
**Decision.** DXF files are written by `shared/dxf` (format R12, AC1009) with the standard library. `ezdxf`, which EPC-291 uses,
is not added to the dependencies. It may be used in tests, only when installed, to prove that the output can be read.
**Why.** `docs/coding-standards.md` allows a third-party dependency in the engine only with an ADR, and writing needs only
lines, polylines, circles, text, blocks, layers and linetypes. R12 is read by every CAD program.
**Consequence.**
- Layers come from `shared/styles` by role; an uncatalogued role is an error.
- R12 cannot hold lineweights or the plot flag: the catalogue keeps them (CHG-010: write them in a later format).
- Reading the DXF of an architectural plan (EP-004) is a different need and still waits for a decision (CHG-008).
- The output was checked by reading it back with `ezdxf` 1.4.5. It was not opened in a CAD program: do that before the first delivery.
