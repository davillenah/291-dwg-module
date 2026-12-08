# Change tracking

- A change that leaves something unresolved gets a `CHG-XXX` row in `docs/agile/PRODUCT_BACKLOG.md`, with impact,
  affected paths and priority.
- A technical discovery gets a `FND-XXX` entry in `docs/agile/FINDINGS.md`. External facts with sources go to
  `knowledge/research.json`.
- IDs are never reused. Closed items stay, marked `done`.
- New stories get a file in `docs/agile/stories/` with Given / When / Then criteria.
- At the end of a work session add one entry to `docs/agile/SPRINT_LOG.md`.
- None of these files holds project data.
