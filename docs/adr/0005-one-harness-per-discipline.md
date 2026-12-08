# ADR 0005: each discipline is its own harness
**Decision.** Every engineering discipline, and every transversal service (drawing, procurement, project management),
is an independent harness with its own repository, registered one by one in the coordinator.
**Why.** One harness for all would hold hundreds of modules, many sets of standards and mixed expert agents.
The coordinator already routes one harness per discipline.
**Consequence.** Data crosses only through the communication contract. Common code is copied, not shared (ADR 0002).
One discipline is finished before the next starts.

## The family
| Harness | Scope |
|---|---|
| `pv-harness` | photovoltaic and renewables |
| `modeler3d-harness` | 3D and BIM models |
| `coordinator-harness` | routing between harnesses |
| `00-projects-harness` | project data |
| `291-lv-module` | low-voltage |
| `291-mv-module` | medium-voltage |
| `291-ltg-module` | lighting |
| `291-elp-module` | earthing-lightning |
| `291-fp-module` | fire-protection |
| `291-hvac-module` | hvac |
| `291-csa-module` | civil-structural |
| `291-ics-module` | instrumentation-control |
| `291-mec-module` | mechanical |
| `291-plb-module` | piping-plumbing |
| `291-elv-module` | telecommunications |
| `291-dwg-module` | drawing |
| `291-scm-module` | procurement |
| `291-pm-module` | project-management |

Also: `291-lv-module` covers low voltage up to 1 kV; `291-mv-module` above 1 kV and up to 33 kV.
