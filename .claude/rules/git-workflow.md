# Git workflow

- `main` is published. Work on a branch named after the backlog item, for example `us-005-equipment-lists`.
- Commit and push only when the user asks. Never force a push.
- Commit messages: `type: summary` (`feat`, `fix`, `docs`, `test`, `chore`), with the backlog ID in the body.
- Before every push run `python tools/check_privacy.py`; the `pre-push` hook does it once enabled with
  `git config core.hooksPath .githooks`.
- Only harness material is versioned. Project data, reports, images, documents and drawings never are.
