# Current slice

**Q-083, slice 2 of 2: the read after the open** (2026-12-16, from 18:24 EST; the session kicked
off at 16:43 on battery and waited for AC power). Deliverable: `findings/longitudinal/README.md`,
the section "The fourteenth day", and the answer of Q-083.

- [x] Power and disk: AC from about 18:23; the smali and jadx trees removed for room; the emulator
      booted on the second try (it refuses to start on a short disk).
- [x] The reconnect: expectation 18:33:31, online 18:34:41 to 18:49:42, 14 messages, the snapshot
      `q083-day14-offline` at 18:50.
- [x] The record, the checker (EV-0309), the findings section, the copies by one applier, the
      answer of Q-083 (in part), Q-085 registered, `make check` green.
- [ ] The app's own one-hour follow-up, due 19:34:47 with a window to 20:18:47: the emulator is
      up, offline, on the real clock for it. Read it (`scripts/harvest-events.py --from 102`, the
      masked log's "Re-pinging" line and Android's alert line), have it registered, add one bullet
      to the section, then `scripts/harvest-rig.sh stop` and `adb shell reboot -p`, and bring
      STATUS's emulator line up to date.

**Next: `/kickoff Q-085`, at any hour and in any power state** (one slice, no device): the
simulator after the yes install's eleventh to fourteenth day.

- [ ] Step 0, the web watch (below).
- [ ] Read `findings/sim/README.md` before any rule; the install's replay data is
      `findings/sim/observed/q055-install.yaml` with the scenario `q055-install` (both end on the
      tenth day).
- [ ] Tests first: the days 11 to 14 in the observed file (EV-0302, EV-0304, EV-0309: a campaign
      push in the pause, a silent push a day, the open on day 13, the two practice pushes of day
      14 with six receipts each), with the counts pinned.
- [ ] The decision: does the return after an open become a rule, or stay an observation that a
      test names? Two readings fit (`workspace/audit/s51/rulings.md`, Y2). Write it down before
      building.
- [ ] The two churn-prevention notes in `findings/sim/rules.yaml` that still end at the read of
      12-15; one count over the hook files for `is_final_retry` before 12-16.
- [ ] `uv run nrea sim run --all --write`, `uv run nrea sim lifecycle --write`, the matrix's time,
      then every number the prose takes from them; `make check`; `/handoff`.

**After it: the online block** (Q-005, Q-040 slice 2, Q-041 slice 2), on AC power, with the disk
checked (4.5 GiB let the emulator boot; a snapshot costs about 2.3) and the jadx tree rebuilt
first if Q-041 needs it (STATUS, Now / Next, item 2).

**A web watch runs** since 00:03 EST on 2026-12-15 (`workspace/web/q084/rig-20261215`; hold on AC
power only). It was started with:

```bash
NREA_RIG_BATTERY_FLOOR=101 scripts/webpush-rig.sh start workspace/web/q084/rig-20261215 \
  workspace/web/chrome-profile-onb1-20261130:9241 \
  workspace/web/chrome-profile-q024b-20261209:9242 \
  workspace/web/chrome-profile-q084e-20261213:9243
```

**Step 0 of every kickoff while it runs** (ten minutes, counts no slice):

- [ ] `scripts/webpush-rig.sh status` (gaps, restarts, the push connections). On battery the Mac
      sleeps with dark wakes; read the gaps first.
- [ ] For each profile: `scripts/webpush-events.py workspace/web/q084/rig-20261215/<profile>/raw.jsonl
      --payload`, saved into `workspace/web/q084/read-<date>/`; count by `msg-NNNN` (known: 9070,
      9243 and 9084 for the trial user of 11-30, 8856 for the second trial user, 8849 for the test
      account).
- [ ] `scripts/inbox.py pull` (four mails saved; a mail of 12-15 is gone from the service on 12-22).
- [ ] `pmset -g log` for the Mac's state at each send hour, before anything says "not sent".
- [ ] One dated line in `workspace/web/q084/watch.log`: the outcome of each branch that is still
      open (N1 to N4 of the line of 17:37 EST on 12-16), and the next day's branches, each whole,
      before their hours.
- [ ] **Chrome's log was switched on again at 19:09 EST on 12-16** (`node
      scripts/webpush-watch.mjs record <port>` for 9241 to 9243). By the note of 12-15 each such
      call gives three more days, so to about 19:09 EST on 12-19; that was not checked in Chrome's
      own files, and each watcher start makes the same call. Run it again at any kickoff after
      12-18.

**Q-084's slice 6** is the write-up after the stop day, about 12-21: the week's reads checked at
once, the audit of everything Q-084 wrote, the answer.
