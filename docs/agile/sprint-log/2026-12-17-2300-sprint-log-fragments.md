## 2026-12-17: sprint log as one file per entry, identifiers from GitHub issues
Sessions on several computers kept colliding on the same shared files. Each sprint log entry is now its own file in
`docs/agile/sprint-log/` (`tools/sprint_log.py` prints the whole log; `SPRINT_LOG.md` keeps the earlier entries).
New CHG, FND, US and EP identifiers are GitHub issue numbers (`CHG-#57`), which never repeat; without `gh` the old
reservation stays. The backlog and findings merge by union, and the identifier test catches a row changed twice. A new
test fails when two decision records share a number.
