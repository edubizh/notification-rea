# Current slice

(no slice in progress)

Next: `/kickoff Q-055`, its last slice. Register what the rig caught before it ended at 00:28 on 2026-12-04 (`scripts/harvest-events.py --from 240`), make one short reconnect to read what Firebase kept, and answer the question. No watch is started again (STATUS, "Nothing waits on real time").

## Review of the last slice (Q-043, slice 3 of 3, 2026-12-03)

- **Asked for:** one real push read end to end, or the hours watched and nothing received.
- **Landed:** five pushes of three types on the yes install, in one evening: two practice reminders delivered late with the server's five repeats of each, their silent re-posts an hour later, and a streak saver at its own hour. The icon's 21:00 step and the widget's change seen. The app's timezone report read in the code and seen twice. Q-043 answered (observed), P0 passed with gaps. Evidence EV-0123 to EV-0131.
- **Tooling that stays:** a held-back boot and a pinned zone in `scripts/emulator.sh`; a watcher that keeps going after a notification; a recorder of the whole logcat; hooks for the launcher alias and for the intents behind a notification; `scripts/harvest-events.py`; the snapshot `q055-day1-offline`.
- **What went wrong on the way,** now in `tasks/lessons.md`: three readings written ahead of their evidence and caught by the audit; the trial user's id printed to the terminal by ad-hoc one-liners until the reader script replaced them; a commit subject of 74 characters.
- **Not audited:** everything after 21:00 (EV-0129 to EV-0131). It goes to the P4 gate.
