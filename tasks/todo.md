# Current slice

(no slice in progress)

**Last: Q-083, slice 1 of 2, ended on 2026-12-15** (forty-ninth session, kicked off at 02:48 EST). The
yes install's queue was read a fifth time (no practice push from the 103 hours 52 minutes after the
stop notice; a second year-in-review push; three silent pushes on three days), and the app was then
opened once without a lesson (`findings/longitudinal/README.md`, "The eleventh to thirteenth day";
EV-0302 to EV-0306). STATUS, Handoff has the rest.

**Next: `/kickoff Q-083`, at any hour.**

- **From 03:30 EST on 2026-12-16:** slice 2 of 2, the read after the open.
  - [ ] Step 0, the web watch (below). The disk: a snapshot costs about 2.3 GiB (2.8 free at 14:09
        on 12-15); make room first.
  - [ ] `EMU_HOLD_NET=1 scripts/emulator.sh start duo-root`; prove the live install (its newest files
        are of the open, 03:11 to 03:13 on 12-15, of the follow-up at 04:41 and of the power-off at
        14:08); frida-server; `scripts/harvest-rig.sh start
        workspace/android/6.106.7-2508/q083-read2-<date> 2`; a dump.
  - [ ] The expectation in a command of its own, a minute before the network: O4 as written at
        03:10:35 on 12-15 (`q083-reconnect-20261215/watch/watch-log-to-0314.txt`), with the count of
        messages for each branch. Then `scripts/emulator.sh net on`, 15 minutes, nothing opened.
  - [ ] Offline, a dump, a snapshot in airplane mode, rig stop, power off.
  - [ ] The record, one checker that registers, the findings, the install's days 11 to 14 in the
        replay data (an open on day 13), the answer of Q-083, `make check`, `/handoff`.
- **Before that hour the emulator stays off.** A kickoff then counts no slice: step 0, then one
  `claim-audit` run on what slice 1 wrote (the new section of the longitudinal notes, and the
  applier's lines listed in `workspace/audit/s49/applier-log.md`), its verdicts applied.

**A web watch runs** since 00:03 EST on 2026-12-15 (`workspace/web/q084/rig-20261215`; hold on AC
power only). It was started with:

```bash
NREA_RIG_BATTERY_FLOOR=101 scripts/webpush-rig.sh start workspace/web/q084/rig-20261215 \
  workspace/web/chrome-profile-onb1-20261130:9241 \
  workspace/web/chrome-profile-q024b-20261209:9242 \
  workspace/web/chrome-profile-q084e-20261213:9243
```

**Step 0 of every kickoff while it runs** (ten minutes, counts no slice):

- [ ] `scripts/webpush-rig.sh status` (gaps, restarts, the push connections). The Mac slept from
      04:18 to 05:10 and from about 05:16 to 14:08 on 12-15: read the gaps first.
- [ ] For each profile: `scripts/webpush-events.py workspace/web/q084/rig-20261215/<profile>/raw.jsonl
      --payload`, saved into `workspace/web/q084/read-<date>/`; count by `msg-NNNN` (known: 9070 and
      9243 for the trial user of 11-30, 8849 for the test account).
- [ ] `scripts/inbox.py pull` (a mail of 12-15 is gone from the service on 12-22).
- [ ] `pmset -g log` for the Mac's state at each send hour, before anything says "not sent".
- [ ] One dated line in `workspace/web/q084/watch.log`: the outcome of each branch written at 00:02
      EST on 12-15 (W1 to W3, M1 to M3, O1 to O3, B1, B2), and the next day's branches, each whole,
      before their hours.

**Q-084's slice 6** is the write-up after the stop day, about 12-21: the week's reads checked at
once, the audit of everything Q-084 wrote, the answer.
