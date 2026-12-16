# Current slice

(no slice in progress)

**Last: the fifty-first kickoff, 16:43 EST on 2026-12-16** (`/kickoff Q-083`; it counted no slice).
The read hour was long past, but the Mac was on battery at 18% and fell about 1% a minute with the
session at work (16% at 16:45; raw capacity 650 of 4065 mAh, current about 2.4 A), and the disk had
763 MiB free. A reconnect needs about 25 minutes of emulator, so **the emulator was not started.**
Step 0 was done (below, "What step 0 found on 12-16"). Eli was told in one line to plug in; a
background waiter of the session watches for AC power.

**Next: `/kickoff Q-083`, at any hour, with the Mac on AC power**: slice 2 of 2, the read after the
open. The queue is in no hurry: the phone is offline since 03:14 EST on 12-15, and at the 18 sends a
day the install drew before the stop notice, Firebase's limit of 100 messages (EV-0133) is reached
on about 12-20. Read before that day.

- [ ] Step 0, the web watch (below).
- [ ] **Power, before anything of the emulator:** `pmset -g batt` must say AC Power. On battery, do
      step 0 only, tell Eli in one line, start a waiter for AC, and take Q-084's preparations.
- [ ] **Disk, before the boot:** 763 MiB free at 16:43 on 12-16 (3.0 GiB at 16:39 on 12-15; macOS
      moves it by gigabytes). `df -h /` again. Under 2 GiB, remove the jadx tree first (764 MB, one
      `jadx -d` run makes it again; STATUS, Constraints). The emulator has run with 1.1 GiB free
      (2026-12-02); do not boot under that. A snapshot costs about 2.3 GiB: with less than 2.8 GiB
      free the read ends without one, as Q-059's did, and STATUS says so.
- [ ] The reconnect, as `docs/03-environment.md` has it ("A short reconnect, step by step"). The
      live install's newest files are of the open (03:11 to 03:13 on 12-15), of the follow-up at
      04:41 and of the power-off at 14:08. New folder:
      `workspace/android/6.106.7-2508/q083-read2-<date>`.
- [ ] The expectation in a command of its own, a minute before the network: from
      `workspace/android/6.106.7-2508/q083-read2-prep/expectation-draft.md` (O4 of 03:10:35 on
      12-15, with a count of messages for each branch; put the read's own minute into the counts,
      and read each EV id it names first). Then `scripts/emulator.sh net on`, 15 minutes, nothing
      opened.
- [ ] Offline, a dump, a snapshot in airplane mode if the disk has the room, rig stop, power off.
- [ ] The record, one checker that registers, the findings, the install's days 11 to 14 in the
      replay data (an open on day 13), the answer of Q-083, `make check`, `/handoff`.

**What step 0 found on 12-16** (read at 16:45 EST into `workspace/web/q084/read-20261216-1647/`;
the line of 16:4x EST in `workspace/web/q084/watch.log`; nothing registered: slice 6 takes the week
at once):

- No new message id for any of the three profiles since 17:37 EST on 12-15.
- The test account's practice push expected at 21:43:47 EST on 12-15 was not received; by
  `pmset -g log` the Mac was asleep at that second, so the read does not part "not sent" from "sent
  with a short lifetime".
- **A fourth mail,** dated 02:28:50 UTC on 12-16, 23 h 45 min 1 s after the first reminder mail's
  date; pulled, not opened.
- Open at the read: 12-16's own seconds (17:03:35 and 17:34:40 EST for the two trial users,
  21:43:47 EST for the test account).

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
- [ ] `scripts/inbox.py pull` (a mail of 12-15 is gone from the service on 12-22).
- [ ] `pmset -g log` for the Mac's state at each send hour, before anything says "not sent".
- [ ] One dated line in `workspace/web/q084/watch.log`: the outcome of each branch that is still
      open, and the next day's branches, each whole, before their hours.
- [ ] **How long Chrome's log still records is not checked.** STATUS, Constraints gives about
      23:31 EST on 12-17 without a new `record` call. Each watcher start switches the log on again
      (`scripts/webpush-watch.mjs`, `--record`; the last restart was at 11:55:14 EST on 12-16), and
      whether that renews the three days was not looked up. Before 23:31 EST on 12-17, run
      `node scripts/webpush-watch.mjs record <port>` for each of 9241 to 9243.

**Q-084's slice 6** is the write-up after the stop day, about 12-21: the week's reads checked at
once, the audit of everything Q-084 wrote, the answer.
