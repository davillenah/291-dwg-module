## 2026-12-18: existing trays and access ladders as obstacles (CHG-052)
A stdlib reader of the block references of a DXF (`shared/dxf/reader`) gives every insert its effective name, layer
and turned outline. `shared/trays/existing` turns the ones the project names (layers, name patterns) into raceways
and access ladders, and checks new trays against them: on top of one or on a ladder blocks the delivery, a square
crossing from side to side is accepted at another height, and too near warns. `cable-routing` reads them through
its new optional `existing` section.
