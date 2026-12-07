# Current slice

(no slice in progress)

Next: `/kickoff Q-050`. Two slices are left (STATUS, Next slices, item 1). On battery, or by default: the month in the replay, no device. Plugged in, from a shell that ran `source scripts/env.sh`: the device slice (a tap and an open on the day after the lesson; the no install), about half an hour of emulator, offline. If the session falls between the late evening of 2026-12-09 and 2026-12-11, do the 15-minute reconnect first (Q-058; STATUS, Handoff, "The next reconnect").

## Review of the last slice (Q-050, slice 2 of 4, 2026-12-07)

- **Asked for:** the lapse to day 30 on the emulator, offline.
- **Landed:**
  - The run: 30 days in 41 hops and 17 minutes, every stop found by the stepper; one widget update by hand on day 31; one open of the app and eight more days. The network was never on, and the live install is back.
  - EV-0145 to EV-0147 (the device) and EV-0142 to EV-0144 (the code, by one `apk-analyst`).
  - `findings/android/README.md`, "The phone by itself, a month offline"; a results section and a new limit in `findings/longitudinal/README.md`; the widget and icon entries of the catalog; four lines in `docs/03-environment.md`; four lessons.
  - 384 tests, `make check` green.
- **Not done, and why:** step 7, the month in the replay and the rule decisions. The run and its write-up filled the slice, as the plan's fallback allowed. Q-050 is re-budgeted from 3 to 4, with one line in STATUS.
- **What the plan had wrong:** it expected 50 to 90 minutes of hops; the run took 17, because the phone holds no alarm after the first week. That left room for the open on day 31, which was not planned and is the run's second finding.
- **What worked:** asking what the stale widget said against the reading "it stays at one week", and giving Android's update by hand; listing which saved files the app rewrote, which settled the freezes and found the server's timeline; cropping the widget out of each screenshot and comparing hashes before looking at any.
- **What to watch:**
  - The Mac went onto battery in the middle of the run, seen by chance at 17:06. Check power between calls.
  - Hops slowed from 25 seconds to minutes while the analyst and the chief's own reads ran beside the stepper; one call passed the ten-minute limit. A `cut` in the pipe held the log back.
  - The first reading of the day-30 screenshots would have gone into the findings as a rule without the check above.
  - None of this slice is audited. It goes to the P4 and P5 gates.
