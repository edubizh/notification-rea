# Current slice

(no slice in progress)

**Last: the audit of Q-083's slice 1, ended on 2026-12-15** (fiftieth session, kicked off at 16:34
EST; it counted no slice). 127 statements from the lines of commit `b6401bb` were audited, 93 held,
and every correction was applied or declined with a reason (`workspace/audit/s50/`). The board was
cut down to what a kickoff can read. STATUS, Handoff has the rest.

**Next: `/kickoff Q-083`, from 03:30 EST on 2026-12-16** (better from 04:35, when every branch's
whole send ladder is in the queue): slice 2 of 2, the read after the open.

- [ ] Step 0, the web watch (below). The disk: a snapshot costs about 2.3 GiB (3.0 free at 16:39
      on 12-15); if it does not fit, remove the jadx tree first (STATUS, Constraints).
- [ ] The reconnect, as `docs/03-environment.md` has it ("A short reconnect, step by step"). The
      live install's newest files are of the open (03:11 to 03:13 on 12-15), of the follow-up at
      04:41 and of the power-off at 14:08. New folder:
      `workspace/android/6.106.7-2508/q083-read2-<date>`.
- [ ] The expectation in a command of its own, a minute before the network: from
      `workspace/android/6.106.7-2508/q083-read2-prep/expectation-draft.md` (O4 of 03:10:35 on
      12-15, with a count of messages for each branch; put the read's own minute into the counts,
      and read each EV id it names first). Then `scripts/emulator.sh net on`, 15 minutes, nothing
      opened.
- [ ] Offline, a dump, a snapshot in airplane mode, rig stop, power off.
- [ ] The record, one checker that registers, the findings, the install's days 11 to 14 in the
      replay data (an open on day 13), the answer of Q-083, `make check`, `/handoff`.
- **Before 03:30 EST on 12-16 the emulator stays off.** A kickoff then does step 0 only.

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
      --payload`, saved into `workspace/web/q084/read-<date>/`; count by `msg-NNNN` (known: 9070 and
      9243 for the trial user of 11-30, 8849 for the test account).
- [ ] `scripts/inbox.py pull` (a mail of 12-15 is gone from the service on 12-22).
- [ ] `pmset -g log` for the Mac's state at each send hour, before anything says "not sent".
- [ ] One dated line in `workspace/web/q084/watch.log`: the outcome of each branch written at 00:02
      EST on 12-15 that is still open (W1, M1 to M3, and what the line of the fiftieth session left),
      and the next day's branches, each whole, before their hours.

**Q-084's slice 6** is the write-up after the stop day, about 12-21: the week's reads checked at
once, the audit of everything Q-084 wrote, the answer.
