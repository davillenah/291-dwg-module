---
name: simulate
description: Run a simulation for an end user project, with the debate of the solution council as one of its stages. Use whenever the user asks to simulate or design a project.
---

# Simulate a project

Invoking this skill authorises the council (`drawing-design-expert`, `drawing-standards-expert`, `drawing-works-expert`) for the
debate of each simulation.

0. A simulation is always of a realistic example project with fictitious data, and goes to `simulations/`
   with the next global number. Never delete or recreate a simulation folder.
1. `python harness.py simulate projects/<project>` (add `--offline` as asked). It runs the complete pipeline in both
   languages and publishes `es/` and `en/` inside the same `sim-NNN/` folder, each with its own summary. Never write
   or edit a file inside a simulation folder. To correct or adjust an existing simulation run
   `python harness.py simulate projects/<project> --revise NNN --reason "..."`: it re-runs inside the same folder,
   keeps the number and `.drawingharness/council/`, and appends a round to `.drawingharness/rounds.json`. A simulation of the
   old layout is archived in `.drawingharness/archive-old-layout/` by its first revision. A new number only starts a new,
   more demanding cycle with its debate.
2. Debate it: follow the `brainstorm` skill, starting from `.drawingharness/council/brief.md` of the new simulation,
   without names of people, companies, clients, sites or project identifiers. The experts answer every demand in
   force and propose new ones; a demand on a published number is written as `- demand text [check: <output.name> <op> <value>]`
   (operators `<=`, `>=`, `==`, `<`, `>`; a field of a record as `output.name.field`; one marker per condition), for
   example `- raise the yield [check: production.annual >= 10000]`, so that the engine states in the next brief
   whether it is met. `council propose` warns, without refusing, about a demand that mentions P50, P90, DC/AC,
   production, kWp or kW and carries no marker: add it or accept the warning for a qualitative demand. A claim that neither the brief nor the stored knowledge supports is marked as
   unverified or left out.
3. Write the synthesis to a temporary file in English. It starts with the recommendation in one sentence, then a
   `## Problem` section that states the problem of this exercise in a few sentences, then `## New demands` with
   the bullets this debate adds. `council propose` refuses a synthesis without a non-empty `## Problem`; the summary
   of the simulation shows the problem first, then the rest of the proposal. Record it:
   `python harness.py council projects/<project> propose <file>`. The engine refuses a proposal that adds no demand
   and updates the simulation. Tell it to the user in their language.
4. Wait for the user. Record the answer:
   `python harness.py council projects/<project> decide accepted` or `decide rejected --reason "..."`.
   Rejected: debate again with a different solution that meets the reason. Accepted: change in the project inputs only
   what the accepted proposal says, and the next simulation reflects it.
5. Report the state of the simulation, its open matters and the progress since the previous one.

Each level of demand also runs another kind of installation: `python harness.py run examples/<example> --lang en`
on a copy of the example the previous level did not use, and report what it could not calculate.

An accepted proposal is a decision of the user, not an approval of the engineering.

6. Close the loop with the `delivery-gate` skill before the user sees anything: it applies to simulations and to real
   projects alike. Its adjustment rounds are `--revise` rounds of this same simulation, never a new number.
