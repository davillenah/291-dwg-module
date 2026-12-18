## 2026-12-18: diagram DXFs from the master DXF blocks (CHG-040)
Single-line and multi-line DXF sheets now copy each symbol from its master DXF block (ADR 0008) instead of converting
its SVG; every master block of the library is written without error, and the example sheets were compared by eye.
Also removed a profiling file committed by mistake with CHG-045.
