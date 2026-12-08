# ADR 0003: unittest and no new dependencies
**Decision.** Tests use the standard library; only numpy and matplotlib are required.
**Consequence.** The suite runs on a clean installation. pytest can still run it.
