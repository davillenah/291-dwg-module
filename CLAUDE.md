# 291-dwg-module: rules for every agent and contributor

2D drawing engineering harness: Python 3.11+, standard library engine, numpy and matplotlib for
the modules. Each module is a self-contained plugin that renders a calculation report from private project inputs.
Other disciplines are independent harnesses: this one reaches them only through the communication contract.

Read `docs/coding-standards.md` and `docs/testing.md` before changing anything. These rules are mandatory.

1. The whole harness is in English: code, identifiers, comments, tests, documentation, and every file and folder name.
   What the harness produces for the user (documents, their file and folder names) follows the chosen language (i18n),
   Spanish by default. Spanish text lives only in translations: templates, input wording and delivery names.
   **Every terminal conversation with the user is in Spanish.**
2. Clean code and SOLID. The engine (`core/`, `contracts/`) never depends on a concrete module.
3. No design value is hard-coded: it is a validated parameter read from the project inputs.
4. Domain code is pure: no file access, no formatting.
5. A template is never written by code. Edit a template only when the user asks for it.
6. Templates hold no project data, only `@@MARKERS@@`. Wording that depends on the installation is a clause.
7. Every change ships with tests. All tests pass before the work is called done.
8. Golden files change only on purpose, with the diff explained to the user.
9. Harnesses of other disciplines are reached only through the communication contract.
10. Research: consult `knowledge/research.json` first; record every result, including failed searches.
11. Never put names of people, companies, clients, sites or project identifiers in web searches.
12. No agent approves engineering. A licensed professional signs.
13. The repository holds the harness only: never project data, reports, images, documents or drawings.
14. There is no personal space in the repository: the user hands over projects or asks for simulations. Nothing in
    `src/` or `tests/` may depend on a folder outside the repository, nor on `projects/` or `simulations/`.
15. `library/` is private: documents are never versioned or stored elsewhere, and never quoted in searches. Data
    extracted from a published standard is kept, in English and with its file and page, in `knowledge/standards/` and
    `knowledge/experts/`. What is learnt from any other document stays in `library/memory/`.
16. Internal files of a project or simulation go in the hidden `.drawingharness/` folder. A requested simulation is run with
    the `simulate` skill: the debate of the solution council is one of its stages and the user decides.
17. A simulation is 100 % production of the harness: every file, figure and statement in it comes from the engine and
    the modules, fed by the project inputs and the stored knowledge. Nothing in a simulation folder is written or
    edited by hand and nothing is invented: a missing value stays an open matter.
18. Every simulation runs the complete pipeline up to the debate of the council, and each simulation is more demanding
    than the previous one: earlier demands stay in force and each debate adds at least one.
19. The harness serves any drawing installation. A module declares in its manifest what its method and wording
    cover; it never borrows a method. A kind of installation is supported only when its example in `examples/` runs the
    whole pipeline.
20. **IMPORTANT. Every simulation lives in ONE single folder, `simulations/sim-NNN/`, with one global number
    (`sim-001`, `sim-002`, ... whatever the project), and BOTH languages INSIDE it: `es/` and `en/`, each with its
    summary (`LEEME.md`, `README.md`) and one folder per memo; everything internal in the hidden `.drawingharness/`.
    Every simulation is a simulation of a realistic example project with fictitious data (`examples/` or a copy of
    it): never a loose scratch folder, never a folder deleted and recreated, never a second place. A correction or
    an adjustment of the delivery gate is a REVISION inside the same folder
    (`python harness.py simulate <project> --revise NNN`): same number, same council, one more round in
    `.drawingharness/rounds.json`. A new number is created only for a new, more demanding cycle, with its own debate. The
    progress is compared with the previous simulation of the same project, never with the previous round.**
21. **Nothing is delivered to the user, in a real project or in a simulation, before `delivery-auditor` answers `OK`.**
    Internal agents adjust what it orders (see the `delivery-gate` skill); the user then receives the result.

22. Code and data ported from another repository (for example `EPC-291`) is copied once, adapted to this structure
    and recorded in an ADR with its origin. Nothing here imports from, or reads, a folder outside this repository.
    Never copy PDFs, golden files or project data; norm values stay `pending review` until a person approves them.

## Commands
| Purpose | Command |
|---|---|
| Run a project | `python harness.py run ../00-projects/<project>/<language>/drawing [--lang en] [--offline]` |
| Tests | `python -m unittest discover -s tests -t .` |
| Update golden files, on purpose | `python -m tests.golden.update` |
| Check that nothing private would be published | `python tools/check_privacy.py` |
| Export the design for another harness | `python harness.py handoff ../00-projects/<project>/<language>/drawing --profile cad-bim` |
| Regenerate input schemas | `python harness.py schemas ../00-projects/<project>/<language>/drawing` |
| List the private documents to be studied | `python harness.py library` |
| Find data extracted from standards | `python harness.py standards search <words>` |
| Create a blank project | `python harness.py new <directory> [--from <project>] [--system industrial]` |
| Run a numbered simulation for the user (both languages) | `python harness.py simulate ../00-projects/<project>/<language>/drawing [--offline]` |
| Revise a simulation inside its own folder | `python harness.py simulate ../00-projects/<project>/<language>/drawing --revise NNN [--reason "..."]` |
| Show, record or decide the council proposal | `python harness.py council ../00-projects/<project>/<language>/drawing [propose <file> \| decide accepted]` |
| Tell whether the documents may be issued | `python harness.py status ../00-projects/<project>/<language>/drawing` |

## Languages
Spanish is the default. Every language has its own `template.<language>.md` (`template.es.md`, `template.en.md`) and `inputs/i18n/en/`. See `docs/architecture.md`.

## Git
`main` is the published branch. Commit and push only when the user asks. See `.claude/rules/git-workflow.md`.
**IMPORTANT. Parallel sessions.** Several sessions may work on this repository at once, so: `git pull` before starting; each session works on its own branch (named after the backlog item) or in its own `git worktree`, never directly on `main` and never two sessions in the same folder; every session ends with a commit on its branch, even of unfinished work (the user asked for this), so no change is left uncommitted between sessions; never change the line endings of a file you edit (files are kept byte for byte: CRLF stays CRLF, LF stays LF); one change repeated across many harnesses is made by one session only; sprint log entries are one file each in `docs/agile/sprint-log/`, so sessions never edit the same file; the backlog and the findings merge by union, and the identifier test catches a row changed twice.
**IMPORTANT. Pull before push, every branch.** Before every push: `git fetch --all --prune`, then `git pull` of the branch (fast-forward or merge, never `--force`). Fetch every branch of `origin` and keep a local branch for each one; push every branch, so that GitHub and every computer hold the same branches and the same commits.
**IMPORTANT. Collaborative work, several computers.** The user works in several sessions on several computers: treat every other session as a colleague working at the same time, and never assume this copy is the latest. (1) Start of a session: `git fetch --all --prune`, pull `main` and the branch to work on, and look at the recent branches (`git branch -r --sort=-committerdate`) and the newest files of `docs/agile/sprint-log/` to see what is in progress. (2) One branch per backlog item (`chg-NNN-short-name`), started from the latest `origin/dev`; never commit on `dev` or `main` directly and never on a branch that another session is using. (3) Commit and push the branch after every step, not only at the end, so the other computers see the work. (4) New identifiers (CHG, FND, US, EP) are GitHub issue numbers, which the server hands out once and never repeats: open the issue first (`gh issue create`, harness content only, the repository may be public), write the identifier as `CHG-#<number>` and push the row at once. If `gh` is not logged in on that computer, ask the user to run `! gh auth login` once; until then take the next three-digit number free on `dev`, `main` and every remote branch, as before. ADRs keep their numbers; a test fails when two share one. (5) Integrate through `dev`, then `main`: see the next rule; if a push is refused, pull and repeat. Never `--force`, never rewrite or delete a branch pushed by another session.

**IMPORTANT. Every feature in its own branch or worktree, integrated into `dev` and then `main`.** A worktree is a second folder of the same repository with another branch checked out (`git worktree add`): two sessions on one computer then never share a folder, and git refuses to check out one branch twice. (1) Every feature, fix or backlog item gets its own branch `chg-NNN-short-name` from the latest `origin/dev`; when another session may work in this repository on the same computer, also its own worktree: `git worktree add ../<repo>-chg-NNN -b chg-NNN-short-name origin/dev`. Nothing is committed on `dev` or `main` directly. (2) Integration, one branch at a time: fetch, merge the latest `origin/dev` into the branch, run the whole test suite, merge the branch into `dev` with `--no-ff`, run the tests again on `dev`, push `dev`. (3) `dev` to `main`: only forward (`main` must be an ancestor of `dev`; if `main` moved, merge it into `dev` and test again), then push `dev` to `main`, so both stay equal after each integration. (4) After the merge remove the worktree (`git worktree remove`, `git worktree prune`) and keep the branch pushed; never reuse the name of a worktree whose branch is not pushed. (5) At most three sessions write to one repository at a time, each on its own item and files; shared files (backlog, sprint log, registries) are changed in small commits pushed at once.

## Work tracking
`docs/agile/`: product backlog, sprint backlog, findings, definition of done. See `.claude/rules/change-tracking.md`.

## Simulations and projects
Problems met while simulating or building (tool not open, missing command, wrong path, derivable data) are solved by the agent, not handed to the user. The closing report is the result shown plus the problems found and fixed. The user is asked only for project data that cannot be derived or sourced; engineering values are never invented.
