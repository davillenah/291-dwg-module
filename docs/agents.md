# Agents

Definitions in `.claude/agents/`, usable by Claude Code when it is opened in `291-dwg-module`.

| Team | Agent | Role | Can write |
|---|---|---|---|
| engineering | `discipline-expert` | judgement, guides research, records knowledge | knowledge base (CLI) |
| engineering | `researcher` | one question, Haiku, low effort, at most 2 | no |
| solutions | `drawing-design-expert` | council: design; Haiku, low effort | no |
| solutions | `drawing-standards-expert` | council: standards; Haiku, low effort | no |
| solutions | `drawing-works-expert` | council: works; Haiku, low effort | no |
| study | `document-reader` | reads half of a document; Haiku, low effort; two at a time | no |
| study | `document-verifier` | checks against the page images and corrects; Sonnet, medium effort; two at a time | extracted data only |
| platform | `developer` | code, tests, documentation | yes |
| platform | `auditor` | independent review | no |
| platform | `verifier` | runs tests, pipelines and privacy check | no |
| platform | `delivery-auditor` | quality gate of every delivery, real project or simulation: documents against internal documentation, problem and accepted proposal; Opus, medium effort | no |

Rules for all of them: `CLAUDE.md`. They are started only on demand; running a module starts none.

`Edit`, `Write`, `Bash` and `Agent` permissions cannot be narrowed by the definition itself: which files the expert
or a verifier changes is limited by instruction, not enforced.

## Solution council
The `brainstorm` skill makes the three experts propose, challenge each other and return one proposal that the user
accepts or rejects. Their knowledge is in `knowledge/experts/`. A small model at low effort gives questions and
options, not authority: every claim needs verification.

Inside a project, the debate is a stage of every simulation (`simulate` skill): the engine writes the brief, records
the proposal and the decision in the hidden folder of the project, and keeps the simulation as a draft until a
proposal is accepted. Every simulation has its own debate; the demands of earlier ones stay in force and each adds at
least one.

## Private library
`library/` is where the user leaves standards and documents. The `study-library` skill studies each one once: two
`document-reader` agents read it, the main session stores the results, two `document-verifier` agents check them
against the page images and correct them, and the main session confirms the changes. Private memory is
`library/memory/`. Nothing there is versioned.

## Planned, not created
Report writer, technical reviewer, maintenance. Create them when there is recurring work.
There is no coordinator agent: the main session coordinates through the `sprint-loop` skill. Drawing agents
belong to the drawing harness.
