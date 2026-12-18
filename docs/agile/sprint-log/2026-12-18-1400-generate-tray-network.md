## 2026-12-18: tray network generated from the loads (CHG-045)
`cable-routing` takes `generate` instead of drawn stretches: each network (a source and its loads) is laid out by
`network.generate` clear of what is built, split at the taps, with a conduit drop to each load, and then routed and
sized as a drawn network. The preview shows the existing raceways and ladders and stays readable with 200 loads.
Fill limits from the standard remain open.
