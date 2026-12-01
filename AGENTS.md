# AGENTS.md

This file is for AI agents other than Claude Code (Codex, Cursor, Gemini and so on) that work in this repo.

**The operating manual is [CLAUDE.md](CLAUDE.md). Read it first. Everything in it applies to you.** In short:

- The goal and Definition of Done are in `docs/00-mission.md`. The plan and the anti-rabbit-hole rules are in `docs/01-plan.md`.
- The work queue is `findings/questions.yaml`, and every question has a slice budget. The live board is `STATUS.md`.
- Use rea first (`docs/02-rea-playbook.md`). Register evidence with `uv run nrea evidence add`. Cite ids in every claim.
- The repo is public. Never commit binaries, decompiled code dumps, captures, secrets or personal data. `nrea guard` blocks these.
- Commits are authored by **Eli Dubizh** only, with no co-author or AI attribution. `make hooks` installs the guards.
- `make check` must pass before every commit.
- Scope and ethics are in `docs/05-scope-and-ethics.md`: the project's own test accounts and emulators only, observe only, no bypasses, no outreach.
- Nothing waits on Eli or on calendar time. Behavior over time is simulated (`docs/adr/0004-simulation-and-test-accounts.md`).
