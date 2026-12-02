# Current slice

**Q-043, slice 2 of 2, with Q-055 (slice 1 of 2): the harvest.** Catch one real push on the yes install, online on the real clock, and read it end to end.

Deliverable: `findings/android/README.md` ("A received push"), and `findings/longitudinal/README.md` for what came and when against the simulator (Q-055).

State at the start (2026-12-02, 12:32 local): the Mac is on AC power with the lid open, 52%. Disk is at 1.1 GiB, so the watcher gets a disk guard before the emulator runs for hours.

- [x] Add a disk guard to `scripts/harvest-watch.sh` (clean power-off below a free-space floor) and exercise it without a device (exit 5 seen; commit `0f0cf9a`)
- [x] Boot `duo-root`, wait for `BOOT_COMPLETED` to finish, start frida-server, the spawn-gating hooks, the poller and the watcher in a new folder `workspace/android/6.106.7-2508/q043-harvest-20261202b/` (up since 12:34 local, 36-hour deadline)
- [x] Read the state at the start (alarms, jobs, channels, posted): one icon alarm for 00:00:30, five jobs, no channel, nothing posted
- [x] Read that state a second time (about 12:45: the same one alarm)
- [x] While the rig waits for the 17:00 window, the second track: **Q-074, slice 2: the report, version 1** (`findings/REPORT.md`), with Android, the two walks and the matrix (commit `370cb5b`)
  - [x] written from `findings/android/README.md`, `findings/longitudinal/README.md` and `findings/flows/decision-logic.md`; citations validate
  - [x] `R-STREAK-SAVER` is `decided_by: server` (EV-0068, EV-0069); transcripts and lifecycle regenerated
  - [x] the push kind `passive_aggressive` read in the code (EV-0121): a lead on who sends the stop notice
  - [x] `claim-audit` on the report (three skeptics per claim): 25 claims, 5 upheld, 16 corrected, 4 reviewed; all applied; committed
- [x] A third track while the rig waits: **Q-051, slice 3 of 3: email after the stop, as rules.** Two engine conditions and three rules, tests first; `email` as a matrix dimension; the reading in `findings/longitudinal/README.md` ("What email adds"); Q-051 answered (inferred)
- [ ] When the watcher ends with code 0: the payload from `frida-events.jsonl` (keys against "Push pipeline"), the channel, the posted record, a screenshot of the shade, one tap, the intent from logcat
- [ ] Register the evidence, write the findings, update the catalog entry of the type that came, compare with the simulator's first event
- [ ] `/handoff`

Agents: none for the rig (the background tasks must belong to the main session, which their exit wakes). A `device-analyst` only if the tap needs a longer walk.

Done when: one received push is described from payload to opened screen with its evidence ids, and Q-043 is answered; or, if no push comes in the windows the simulator names, that absence is written as an observation with the hours online, and Q-043 is answered or parked with the reason.

Do not open the app or do a lesson before the first push has come.
