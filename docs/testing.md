# Testing

Run everything: `python -m unittest discover -s tests -t .` (standard library only).

| Kind | Folder | Proves |
|---|---|---|
| Unit | `tests/unit` | domain, parameters, engine, contract, knowledge |
| Architecture | `tests/unit/test_architecture.py` | dependency direction, purity, documentation, template hygiene |
| Integration | `tests/integration` | pipeline, CLI, add-on plugin, cross-discipline import, change detection |
| Golden | `tests/golden` | reports, records and contracts do not change unnoticed |
| Agents | `tests/agents` | roster, permissions, mandatory rules |

## Private project data
`projects/` and the golden reports are not versioned because they hold client data. Without them, the tests that
need a project are skipped.

## Golden files
`tests/golden/files-en` holds the English reports; values must match the Spanish run.
Goldens are built from fictitious example projects and change only on purpose.
Tests run offline from the recorded cache.
To update on purpose: `python -m tests.golden.update`, then review `git diff` and explain it.

## Not covered
- Figures are only checked to exist: pixel comparison is too fragile.
- Agent tests are structural. Model judgement is not deterministic and is not unit tested.
- No coverage percentage is measured.
- Golden tests prove equality with the legacy output, not that the engineering is right.
