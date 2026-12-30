# Current slice

**The two reads in their windows, and the web push of 12-26** (Q-089, Q-095, Q-096; each one
slice of one). Kicked off at 00:25 EST on 2026-12-30: AC power, lid open, 11.7 GiB free, no
emulator up, the web watch running. Q-095's window ends today; Q-089's on 2027-01-03.

Deliverable: `findings/longitudinal/README.md` (a section for each), the three answers in
`findings/questions.yaml`, the report's unknowns rows brought along.

Why Q-089 is read now and not after 11:02 EST on 2027-01-01 (when a third notice could be
tested): a read now answers the registered question for certain; a later kickoff inside the
window is not certain, and with none the question would be parked with nothing read.

## Steps

- [x] Step 0: the web watch's status, `last reboot`, the inbox pull (05:27:52Z, nothing new,
      the service holds 0), a frozen read (`workspace/web/q084/read-20261230-0027/`), the disk.
- [ ] Q-096: a finder reads the watch's files (the push of 12-26, what came after it, the Mac's
      power state at that second on every evening, the worker's requests of 12-29 on the first
      trial profile) and writes a record; a checker holds it against the files and registers.
- [ ] Q-089, `duo-root` (`EMU_TZ=America/Indiana/Indianapolis`): boot with the network held,
      the app's files' write times, hooks, CA, proxy, baseline dump, the expectation in the
      watch log in a command of its own, net on a minute later, 15 minutes with nothing
      opened, net off, the listing again, the capture stopped and checked. Then, only if a
      notification with words is in the shade: one tap with the network on, as a second leg
      with its own branches. Power off; never up with `duo-root2`.
- [ ] Q-095, `duo-root2` (`EMU_TZ=America/New_York`): the same order, by Q-090's runbook; what
      the app does at the boot about the follow-up alarm that was pending on 12-26.
- [ ] For each read: the chief's record, a traffic analyst on the sanitized capture, a checker
      that registers.
- [ ] The sections in the longitudinal notes, the three answers, the report's rows, the
      simulator's notes (a rule only if a read gives one; an observation as data otherwise).
- [ ] `/handoff`: `make check`, STATUS, commit, push, the note with the next command.

## Agents

Opus only: one finder and one checker for Q-096; a traffic analyst and a checker for each
device read. No workflow.

## Done when

Each of the three questions is answered with its evidence registered, or parked with the
reason, and `make check` is green. After that only the closing slice is left.
