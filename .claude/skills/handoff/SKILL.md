---
name: handoff
description: End-of-slice and end-of-session protocol for notification-rea. It runs checks, updates STATUS, commits as Eli and pushes. Run it after every slice, at about 50% context, and before stopping.
---

# Handoff

1. Make sure every new fact has been registered (`nrea evidence add`), and that the catalogs and findings are updated, including any `TBD (Q-xxx)` you resolved.
2. Update each question you worked on: its `status`, and either `answer`, `confidence` and `evidence`, or `parked_reason`.
3. Run `make check`. Fix anything that's red. Don't commit while it's red.
4. Update `STATUS.md`:
   - **Now / Next:** the current phase, plus the next 1–3 slices in concrete terms.
   - **Session log:** add one line: date, slice, questions, outcome, commit.
   - **Blockers / Waiting on Eli:** add or remove items.
   - **Handoff:** if you're ending the session, write what the next session needs to know that isn't in the files. Include open hypotheses, half-finished threads and the exact next command.
5. Reset `tasks/todo.md` to "(no slice in progress)", or leave it with the remaining steps if you're handing off mid-slice.
6. If you were corrected during the slice, add a rule to `tasks/lessons.md`.
7. Commit and push:
   ```bash
   git add -A && git status --short   # review: nothing from workspace/, no binaries
   git commit -m "<type>(<scope>): <summary> (Q-xxx)"
   git push
   ```
   The author is Eli Dubizh only. No co-author trailers and no AI attribution. The hooks enforce this, so if a hook blocks you, fix the cause. Never use `--no-verify`.
8. Give Eli a short progress note: what landed, what's next, and anything that needs him. End it, always, with the exact commands for the next session in a code block, as the last thing in the note: `/clear`, then the next `/kickoff Q-xxx`. If that slice needs rea, say to start Claude Code from a shell that ran `source scripts/env.sh` instead.
