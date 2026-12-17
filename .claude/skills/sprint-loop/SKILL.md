---
name: sprint-loop
description: Work through the sprint backlog one item at a time until it is finished or blocked. Use when the user asks to run the sprint.
---
# Sprint loop

1. Read `docs/agile/SPRINT_BACKLOG.md` and `docs/agile/DEFINITION_OF_DONE.md`.
2. Take the first `[ ]` item, mark it `[~]`, and read its story if there is one.
3. Write the tests, implement, and run the full suite and both language pipelines.
4. Fix what you break before moving on.
5. Check the definition of done. Mark `[x]`, or leave `[~]` and log what blocks it.
6. Record findings and open changes, then repeat from step 2.
7. Close with an entry file in `docs/agile/sprint-log/` and report to the user.

The main session coordinates. Do not start subagents unless the user asks. Commit and push only if asked.
