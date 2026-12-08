---
name: log-finding
description: Record a technical finding or an open change with the next free identifier. Use after discovering a limitation, edge case or side effect.
---
# Log a finding

1. Decide: a discovery goes to `docs/agile/FINDINGS.md` (`FND-XXX`); unresolved work goes to
   `docs/agile/PRODUCT_BACKLOG.md` (`CHG-XXX`).
2. Search both files first and update an existing entry instead of duplicating it.
3. Finding: context, impact, limitation and solution. Change: impact, affected paths, priority, status.
4. No project data. Run `python tools/check_privacy.py`.
