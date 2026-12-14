# Current slice

**Q-084, slice 4 of 6: the evening of 12-14, read as it happens** (forty-sixth session, kicked off
at 15:55 EST on 2026-12-14). Checkpoint committed at about 18:35 EST: the first real web push.

- **Question:** Q-084 (web push and mail to the project's own test account and trial users).
- **Deliverable:** `findings/longitudinal/README.md`, "The first real web push"; the catalog.
- **Record:** `workspace/web/q084/read-20261214-evening.md` (sections 0 and 1 checked; 2 and 3 open),
  its check `read-20261214-evening-check.md`, and every printed line in `read-20261214-evening/`.

If the forty-sixth session is gone, any `/kickoff Q-084` picks up at the first open step. The watch
belongs to no session; its recorders do not restart by themselves (STATUS, Constraints).

## Steps

- [x] 0. 15:55 to 15:58 EST: status, the three event reads, the inbox pull: nothing yet.
- [x] 1. The record started, with PART 2's branches by name.
- [x] 2. Window (a) and the mail: at 17:03:36 EST the trial user of 11-30 received a `practice`
      push; a second delivery at 17:33:37 with `retry_count` 1; nothing seen for the second trial
      user or the test account by 18:12; no reminder mail by 23:13 UTC. The recorders ended at
      17:07:33 and were restarted at 18:12:25; the Mac slept 17:38:41 to 18:11:20.
- [x] 2b. One Opus checker on sections 0 and 1 (42 held, 19 corrected, 6 not verifiable); EV-0289
      to EV-0294. Findings, web notes, two catalog entries, four report lines, D4's row.
- [ ] 3. The evening, to 23:50 EST. First `scripts/webpush-rig.sh status`; restart any recorder it
      calls NOT RUNNING; the three event reads with `--payload` (count pushes by `msg-NNNN`: a
      restart replays Chrome's stored log); `scripts/inbox.py pull`. Set what came beside the line
      of 18:13:57 in `workspace/web/q084/watch.log`: the test account's first practice push at
      22:13:47, 22:19:02, 22:22:50 or 22:43:47 to 22:52:50 EST, and a second delivery 30 minutes
      after it. Read `pmset -g log` for the evening before writing "awake". Durations from `date`.
- [ ] 4. `scripts/webpush-rig.sh stop` once the evening is read (never in a browser's first
      minutes online). If it fails, the manual way is in STATUS, Handoff, the forty-fifth session.
- [ ] 5. After the stop: make the rig's heartbeat restart a recorder that has ended, and rehearse
      it on the scratch profile with one sleep (`tasks/lessons.md`, 2026-12-14).
- [ ] 6. One checker (Opus) on sections 2 and 3; it registers. Then the findings, the catalog, the
      report's lines, and the simulator's observed data only if the test account's push has a time.
- [ ] 7. `/handoff`.
- [ ] 8. To the stop day (about 12-21): at each kickoff the three profiles through a held start
      and ten minutes online, and an inbox pull. One evening with the trial user's browser closed
      over 17:03 EST and opened an hour later gives the push's lifetime. Slice 6 is the write-up
      after the stop day; Q-084 is answered there.

**Done when:** the evening of 12-14 is read and written with evidence ids, the rig is stopped, and
`make check` is green.

Not this slice (battery, and 1.5 GiB free at 18:14): Q-083 and the online block (Q-005, Q-040,
Q-041).
