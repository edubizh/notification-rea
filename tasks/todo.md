# Current slice

**Q-084: the watch is running; the hours' read is what is left** (slice 3 of 4 spent; forty-fifth
session, 2026-12-14).

Next, at any hour: `/kickoff Q-084`. If the forty-fifth session is still open at 18:05 and 23:50 EST on
12-14 it makes the first two reads itself.

## Steps left

- [ ] 1. `scripts/webpush-rig.sh status`. Read the heartbeat's gaps first: they are the minutes the
      Mac slept, and nothing can be said about a push with a short lifetime for those minutes.
- [ ] 2. `scripts/webpush-events.py workspace/web/q084/rig-20261214/<profile>/raw.jsonl --payload`
      for `chrome-profile-onb1-20261130`, `chrome-profile-q024b-20261209` and
      `chrome-profile-q084e-20261213`. Then `scripts/inbox.py pull`.
- [ ] 3. Set what came beside PART 2 of the expectation in `workspace/web/q084/watch.log` (written at
      15:12:09 EST on 12-14), each branch by name, into `workspace/web/q084/read-20261214-evening.md`.
      Durations from `date`, never by hand.
- [ ] 4. Once the evening of 12-14 is read: `scripts/webpush-rig.sh stop` (never in a browser's first
      minutes online). If it fails, the manual way is in STATUS, Handoff.
- [ ] 5. One checker (Opus) holds the new record against the raw files and registers; then the
      findings (`findings/longitudinal/README.md`, "The test account's first day"), the catalog if a
      push or a mail of a known type came (its `confidence` and evidence), and the simulator's
      observed data only if a send has a time.
- [ ] 6. From then to the stop day (about 12-21): at each kickoff the test account's profile through
      a held start and ten minutes online, and an inbox pull. One write-up slice after the stop day.

**Done when:** the hours of 12-14 are read and written with evidence ids, the rig is stopped, and
`make check` is green.

At a kickoff with the Mac plugged in and room for a snapshot (2.3 GiB; 843 MiB were free at 15:18 on
12-14): Q-083, one short reconnect of the yes install, and the online block (Q-005, Q-040, Q-041).

## Review of the last slice (forty-fifth session, 2026-12-14 11:05, worked 15:10 to 15:45; Q-084, slice 3 of 4)

- **Asked for:** `/kickoff Q-084`, at 11:05 EST, hours before the first send hour.
- **Result:** the read of what the push service had kept (nothing, for all three profiles), the inbox
  (the two sign-up mails only), and a watch that stays online by itself through the send hours, so
  that the hour of a kickoff no longer matters. The budget went from 3 slices to 4.
- **Steps:**
  - [x] 0. `scripts/inbox.py pull` at 11:08:27 EST: 0 new. Chrome still 158.0.8127.108.
  - [x] 1. The expectation, each branch whole, into the watch log at 15:12:09 EST, before any profile
        went online (three corrections under it: the start hour, the Mac's sleep, a duration).
  - [x] 2. `scripts/webpush-rig.sh start|status|stop` and a `gcm` read in the watcher; rehearsed on
        the scratch profile by one Opus web analyst, eight checks held, one bug fixed (EV-0286).
  - [x] 3. The three held legs (15:18:46 to 15:19:07 EST), then online through the rig from 15:19:14.
        At the ten-minute mark: no event in Chrome's log for any of the three, each connection
        connected (EV-0287).
  - [ ] 4. The hours online: running.
  - [x] 5. The record, checked by one Opus checker (39 statements: 24 held, 11 corrected, 4 not
        verifiable), which registered EV-0286 to EV-0288 and amended EV-0277 and EV-0280.
  - [x] 6. `make check`, STATUS, lessons, one commit, push, the note.
- **Not done, and where it goes:** the hours' read (above). EV-0279's amendment: its fact is in none of
  the walk's files. The new findings section is unaudited: the P8 gate's.
