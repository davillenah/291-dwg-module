# Coding standards (people and agents)

## Language
Code, comments, documentation and tests in English. Templates (report content) in Spanish, one file per language (`template.es.md`, `template.en.md`).

## Clean code
- Names say intent; units are part of parameter names (`length_m`, `ambient_max_c`).
- Small functions with one reason to change (the suite limits their length).
- No global mutable state. Immutable dataclasses for parameters and results.
- Comments explain why, not what. Every source file has a docstring.
- Errors are specific subclasses of `HarnessError`, with the path of the faulty value.
- Constants are named. Physical constants live in the domain; design choices are parameters.

## SOLID and patterns
Follow `docs/architecture.md`. Introduce a pattern only when it removes a real duplication or coupling.

## Dependencies
The engine uses the standard library only. A new third-party dependency needs an ADR.

## Data
- No project data in code or templates.
- Public names read by other harnesses change only with a contract version change.
- Legacy Spanish keys survive only inside `record.py` adapters.

## Definition of done
See `docs/agile/DEFINITION_OF_DONE.md`.
