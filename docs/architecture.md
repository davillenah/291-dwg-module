# Architecture

```
project (data) ──► Pipeline ──► Module plugin ──► report.md / results.json / assets
                      │              │
                   Registry      outputs() ──► Envelope ──► outputs.json ──► exchange.json ──► other harnesses
                      ▲                                          ▲
                manifest.json                          imports from other disciplines
```

2D drawing engineering harness. Other disciplines are separate harnesses.

## Layers (dependencies point inwards)
| Layer | May depend on |
|---|---|
| `domain` (pure model) | standard library, numpy |
| `parameters`, `presenter`, `record` | domain, core helpers |
| `module` (facade) | the layers above, contracts |
| `shared` (domain knowledge used by several modules) | standard library, `core.errors`, `core.storage`, `core.formatting` |
| `core`, `contracts`, `knowledge`, `shared` | never on a concrete module |

Modules never import each other: they exchange data only through published outputs.

## Shared packages
`shared/` holds drawing domain knowledge used by several modules (cable and conductor data, short-circuit
helpers, protection curves). It depends on no module. Pure code, except the loaders that read its own data files (`symbols/library`, `styles/data`).
Holds so far: `symbols` (IEC 60617 library with its catalogues; the DXF block of each electrical symbol is its master
drawing and its SVG is generated from it, ADR 0008), `styles` (layer catalogue, text style, linetypes, disciplines), `titleblock` (IRAM sheets) and `dxf` (R12 writer, ADR 0007) and `diagrams` (scene primitives, labels and page rendering shared by the diagram modules).

## Design patterns in use
| Pattern | Where | Why |
|---|---|---|
| Plugin + Registry | `core/registry.py`, `manifest.json` | add modules without touching the engine |
| Template Method | `core/pipeline.py` driving `core/module.py` | one execution sequence for all modules |
| Strategy | `shared/` | alternative methods for one calculation (for example the way a conductor is rated) |
| Specification | module `domain.py` | admissibility rules as data |
| Repository | `knowledge/repository.py` | one access point to the research file |
| Adapter | `*/record.py` | keep the legacy result keys without polluting the domain |
| Presenter | `*/presenter.py` | formatting separated from calculation |
| Dependency Injection | `Pipeline(project, registry, build_directory)` | testability |

## SOLID
- **S**: parameters, domain, presenter, record and figures are separate files.
- **O**: new modules, orientations and rules are added, not edited in.
- **L**: every `Module` is interchangeable for the pipeline.
- **I**: optional behaviour (`figures`, `warnings`) has defaults.
- **D**: the engine depends on the `Module` abstraction.

## Languages
Spanish is the default. `--lang en` overlays `inputs/i18n/en/<module>.json` on the inputs, renders
`template.en.md`, switches the number convention (`core/language.py`) and builds into `.drawingharness/build/en/`. Documents are
published to an `en/` folder beside the Spanish ones; records are not republished. A translation may replace text
only, never a value (`core/localization.py`). Both templates of a module must use the same markers. Translated
static files go in `assets/i18n/en/<module>/`. When a Spanish template or wording changes, its translation must
be updated too: only the marker set is checked automatically.

## Handover to other harnesses
`core/handover.py` selects the outputs named in a profile of `handoffs/` into one envelope. See `docs/handover.md`.

## Clauses, optional inputs and issue state
`core/clauses.py` and `core/clause_library.py` fill project wording. A manifest may list `optional` outputs, used when
present. Modules report `blockers`; the pipeline writes `.drawingharness/build/status.json`.

## Design feedback
A module may return `Proposal(module, path, value, reason)`. The pipeline writes the value into the inputs where it
is defined, records it in `projects/<p>/decisions.json`, and runs the **whole** pipeline again until nothing else
is asked (maximum 5 passes; oscillations and conflicting requests are errors). No built-in module proposes
changes yet.

## External data
`Module.acquire` is the only step that may reach outside, through a cached, injectable source
(`core/services.py`). Only what the request needs is sent, never project identity. `--offline` uses the cache only.

## Execution
1. Load `project.json`; discover manifests.
2. Order modules from `requires` / `publishes`; imported envelopes can satisfy requirements.
3. For each: parse, compute, publish, render, write.
4. Compare with the previous envelope and list changed outputs.
5. Write `.drawingharness/build/exchange.json`.

## Incremental pipeline
A module is recalculated only when its fingerprint changes. The fingerprint covers: the code of the harness, the
module directory (also plugins outside `src/drawingharness`), the module input schema, the inputs, the values it requires
or reads optionally, the template, the language, the project settings, the installation, the static assets.
Before a recalculation the build folder of the
module is cleared; a publish removes only the assets that the harness itself published earlier and that the new build
no longer has (tracked in `.drawingharness/published/`). Use `--all` to force a full recalculation.

## Known limitations
- A failing module stops the run; earlier modules keep their new build files and `exchange.json` is not updated.
