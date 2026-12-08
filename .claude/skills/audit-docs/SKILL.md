---
name: audit-docs
description: Check that documentation, agile documents and agent definitions match the code. Use before a release or after structural changes.
---
# Audit the documentation

1. Run the test suite: it checks referenced paths, identifiers and agent definitions.
2. Compare `README.md` and `docs/architecture.md` with the modules, commands and folders that exist.
3. Check that closed sprint items satisfy `docs/agile/DEFINITION_OF_DONE.md`.
4. Report each mismatch with `file:line` and a suggested fix. Change documents only if the user asks.
