## 2026-12-18: tray ports, footprints and reducers off fittings (CHG-054)
`shared/trays/placement` publishes what projects measured by hand: the ports of a model in the frame of its views,
the insertion frame of a placed part, its view placed (cut when cut) and its real footprint, which keeps the empty
corner of a tee or elbow. `clashes` compares footprints, not boxes. `assemble` moves a change of width that falls
inside the arm of a fitting to the end of the arm, so the reducer never sits inside the fitting.
