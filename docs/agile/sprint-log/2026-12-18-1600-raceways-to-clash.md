## 2026-12-18: raceways reach the clash check (CHG-019)
`cable-routing` now publishes every tray and conduit as `raceways.elements` (axis in plan, width, band of heights)
and `clash-detection` takes them when the project sets `use_raceways`, so the raceways are never declared twice.
With the routing to the loads done by `generate` (CHG-045), the port of the plan engine is complete.
