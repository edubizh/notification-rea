# Current slice

**Q-084, slice 5 of 6: the evening of 12-14 to its end, on a watch that mends itself** (forty-seventh
session, kicked off at 18:32 EST on 2026-12-14; on battery, lid open). Slice 4 ended at its checkpoint
(`cb5425e`, 18:29 EST): the first real web push, to the trial user of 11-30, twice.

- **Question:** Q-084 (web push and mail to the project's own test account and trial users).
- **Deliverable:** `findings/longitudinal/README.md` (the test account's first evening); the catalog;
  `scripts/webpush-rig.sh` and `docs/03-environment.md` (the watch restarts its own recorders).
- **Record:** `workspace/web/q084/read-20261214-evening.md`, sections 2 and 3, and every printed line
  in `workspace/web/q084/read-20261214-evening/`.
- **Agents:** one Opus checker on sections 2 and 3, which registers the evidence. No workflow.

If this session is gone, any `/kickoff Q-084` picks up at the first open step: the watch belongs to no
session, and after step 1 it restarts its own recorders.

## Steps

- [x] 0. 18:32 to 18:34 EST: status (three recorders running since 18:12:25; heartbeat gaps only over
      the lid's close), the three event reads (`events-183344.txt`: nothing since 18:12:39, the
      message ids are 9070 and 9243, both for the trial user of 11-30), the inbox pull at 23:33:46Z
      (0 new, 2 saved).
- [x] 1. The watch mends itself (18:37 to 18:39 EST). In `scripts/webpush-rig.sh` the heartbeat
      restarts a watcher whose process is gone while its browser answers, and logs it. Rehearsed on
      the scratch profile outside the rig: ended at 18:37:28, running again at 18:38:10, Chrome's
      log read back (`workspace/web/q084/mend-rehearsal/NOTES.md`). The live run got the new
      heartbeat at 18:38:39; browsers and watchers were not touched. Not rehearsed: a sleep.
- [x] 2. A waiter of this session runs (`workspace/web/q084/chief-waiter.sh`, to 23:00 EST: a new
      message id, new mail, or the hour). The rule set's own transcript for the test account is
      frozen in `workspace/web/q084/ruleset-q084-web-account-20261214.md`, and tonight's branches
      T1 to T3 are in `watch.log`. The draft scenario stays in `workspace/`: D3's own text says why
      no scenario is a web user with the permission (`tasks/lessons.md`, 2026-12-14). The reads
      after tonight need no new command while Chrome's log records (to 15:19 EST on 12-17):
      `scripts/webpush-rig.sh start <new run dir> <the three profile:port pairs>`, ten minutes,
      the three event reads, `stop`. After that hour a held `record` leg comes first.
- [x] 2b. (Applied at 19:05 EST: 24 of 24, five with one part declined; EV-0287 amended; the copies
      in the report, D4 and the web notes followed. Committed as the second checkpoint.)
      Checkpoint commit. While the waiter runs: one `claim-audit` run on what slices 3 and 4
      wrote and nobody read (the two sections of 12-14 in the longitudinal notes; the catalog's 28
      lines; focus files in `workspace/audit/s47/`). Checkpoint `768dd64` pushed at 18:49 EST. The
      run reported at 18:53: 50 claims, three votes each, 28 upheld, 18 to fix, 4 to review
      (`workspace/audit/s47/runA-longitudinal-catalog.json`). The chief's rulings U1 to U14 are in
      `workspace/audit/s47/rulings.md`; one Opus applier carries them and writes
      `workspace/audit/s47/applier-log.md`. Open: read that log, rule on what it left, `make check`,
      commit. No edit of the applier's files while it works.
- [x] 3. (Done, 21:44 and 23:31 EST: the test account's first push and first reminder mail, both 23
      hours after the lesson's end; then nothing more by 23:31. Record sections 2.4 to 2.6.)
      The evening's read: status, the three event reads with `--payload` (count by `msg-NNNN`),
      the inbox, `pmset -g log` for the hours before "awake" is written. Set it beside the line of
      18:13:57 in `watch.log` (22:13:47, 22:19:02, 22:22:50 or 22:43:47 to 22:52:50 EST, and a
      second delivery 30 minutes on). Durations from `date`. Sections 2 and 3 of the record.
- [ ] 4. The checker on sections 2 and 3; it registers. Then the findings, the catalog, the report's
      lines, and the simulator's observed data only if the test account's push has a time.
- [x] 5. The rig was stopped at 23:31 EST (battery at 12%; record section 3). Chrome's log records
      to about 23:31 EST on 12-17. The next reads are queue reads at any kickoff (STATUS,
      Constraints).
- [ ] 6. `/handoff`. Slice 6 is the write-up after the stop day (about 12-21), with the audit of
      everything Q-084 wrote; Q-084 is answered there.

**Done when:** the evening of 12-14 is read and written with evidence ids, the watch restarts its own
recorders (rehearsed), and `make check` is green.

Not this slice (battery, and 1.3 GiB free at 18:32): Q-083 and the online block (Q-005, Q-040, Q-041).
