---
name: kickoff
description: Start-of-session protocol for notification-rea. It loads state, picks the next slice and writes tasks/todo.md. Run it at the start of every session, and after /clear or compaction.
---

# Kickoff

1. Run `make status`, then read `STATUS.md`, all of it but quickly, and `tasks/lessons.md`.
2. Run `git status` and `git log --oneline -5`. If there are uncommitted changes from a previous session, review them, then commit them or discard them deliberately. Never silently.
3. Run `make doctor` only if the slice you are about to start needs tools you haven't verified this session.
4. Check **Waiting on Eli** in STATUS. If an item there has become possible, tell Eli in one line.
5. Pick ONE slice, in this order:
   - a question that is `in_progress`
   - else the highest NEXT UP item from `make status` that isn't blocked on Eli
   - else the P5 ingest, if it's due (every 2–3 days)
6. Write `tasks/todo.md` with: the question id(s), the deliverable file, 3–7 checkable steps, the agents or workflow you'll use, and "done when …".
7. In `findings/questions.yaml`, increment `spent_slices` for those questions and set their status to `in_progress`.
8. Tell Eli in 2–3 lines what this slice will do. Then start.
