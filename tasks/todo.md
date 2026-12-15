# Current slice

(no slice in progress)

**Last: Q-084, slice 5 of 6, ended on 2026-12-15** (forty-eighth session, kicked off at 23:57 EST on
12-14). The evening of 12-14 is checked, registered (EV-0295 to EV-0301) and in the findings
(`findings/longitudinal/README.md`, "The test account's first evening"). STATUS, Handoff has the rest.

**A watch runs** since 00:03 EST on 2026-12-15 (`workspace/web/q084/rig-20261215`; hold on AC power
only). It was started with:

```bash
NREA_RIG_BATTERY_FLOOR=101 scripts/webpush-rig.sh start workspace/web/q084/rig-20261215 \
  workspace/web/chrome-profile-onb1-20261130:9241 \
  workspace/web/chrome-profile-q024b-20261209:9242 \
  workspace/web/chrome-profile-q084e-20261213:9243
```

**Step 0 of every kickoff while it runs** (ten minutes, counts no slice):

- [ ] `scripts/webpush-rig.sh status` (gaps, restarts, the push connections).
- [ ] For each profile: `scripts/webpush-events.py workspace/web/q084/rig-20261215/<profile>/raw.jsonl
      --payload`, saved into `workspace/web/q084/read-<date>/`; count by `msg-NNNN` (known: 9070 and
      9243 for the trial user of 11-30, 8849 for the test account).
- [ ] `scripts/inbox.py pull` (a mail of 12-15 is gone from the service on 12-22).
- [ ] `pmset -g log` for the Mac's state at each send hour, before anything says "not sent".
- [ ] One dated line in `workspace/web/q084/watch.log`: the outcome of each branch written at 00:02
      EST on 12-15 (W1 to W3, M1 to M3, O1 to O3, B1, B2), and the next day's branches, each whole,
      before their hours.

**Next slice:** `/kickoff Q-083` (the yes install's reconnect; then the online block, Q-040, Q-005 and
Q-041). **Q-084's slice 6** is the write-up after the stop day, about 12-21: the week's reads checked
at once, the audit of everything Q-084 wrote, the answer.
