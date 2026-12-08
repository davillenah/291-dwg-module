---
name: brainstorm
description: Make the three drawing experts research, propose, challenge each other and return one solution proposal for the user to accept or reject.
---

# Brainstorm a solution

Invoking this skill authorises the council: `drawing-design-expert`, `drawing-standards-expert`, `drawing-works-expert`.
No other agents, and no more than two rounds without asking.

## 1. Brief
Write the problem, goals, constraints and what is unknown. Remove names of people, companies, clients, sites and
project identifiers. Ask the user only for what blocks any proposal.

## 2. Memory first, then research only what is missing
Run `python harness.py standards search <words>` for the values of the codes involved. Run `python harness.py library`; if documents are pending, follow the `study-library` skill first. The files in
`library/memory/` are memory too, and prevail over secondary web findings.

List what is stored, for each expert file and `knowledge/research.json`:
`python harness.py knowledge --file knowledge/experts/<name>.json list`
If the memory answers the brief, **do not search**: go to step 3 and propose from it.
Otherwise give each expert only the missing questions in **research** mode, with the stored list as excluded.
Research is worldwide. Record every result, failed searches included:
`python harness.py knowledge --file knowledge/experts/<name>.json import <results.json>`

## 3. Propose
Start the three in parallel in **propose** mode with the same brief. They do not see each other.

## 4. Challenge
Send each one the other two proposals in **challenge** mode.

## 5. Synthesis
You write it, in the language of the user:
- recommended solution and why;
- alternatives discarded, with the reason;
- disagreements left open, with both arguments;
- claims not verified and data still needed;
- the decision asked of the user.

## 6. Decision
Wait for the user. Nothing in a project changes before acceptance. For a project, record the proposal and the answer
with `python harness.py council projects/<project> propose <file>` and `decide`.

**Rejected:** ask why if unclear, then research again, only questions that are not stored: other technologies,
architectures, countries or sources that address the objection. Never ask a stored question again; a `not_found` one
only from a different angle, worded as a new question. Then repeat steps 3 to 5 with a different solution. Record the proposal and the decision with the
project, never in this repository if they hold project data.
