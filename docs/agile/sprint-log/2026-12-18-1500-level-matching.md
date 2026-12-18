## 2026-12-18: risers matched between levels (CHG-055)
`shared/level_match` finds the same marks (risers) on a floor plan and its roof plan and gives each its own shift
beyond the nominal offset, the median for one without a partner, so a roof is never placed by a fixed offset.
