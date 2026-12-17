# Change tracking

- A change that leaves something unresolved gets a `CHG-XXX` row in `docs/agile/PRODUCT_BACKLOG.md`, with impact,
  affected paths and priority.
- A technical discovery gets a `FND-XXX` entry in `docs/agile/FINDINGS.md`. External facts with sources go to
  `knowledge/research.json`.
- IDs are never reused. Closed items stay, marked `done`.
- New stories get a file in `docs/agile/stories/` with Given / When / Then criteria.
- At the end of a work session add one entry as a new file in `docs/agile/sprint-log/`, named by UTC date and time and a short name (`2026-12-17-2300-short-name.md`), starting with `## YYYY-MM-DD: title`. `docs/agile/SPRINT_LOG.md` keeps the entries up to 2026-12-17 and is not edited again; `python tools/sprint_log.py` prints the whole log.
- None of these files holds project data.
