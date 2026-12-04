# Current slice

**Q-043, slice 3 of 3 (re-budgeted from 2), with Q-055 (still its slice 1) and a first look for Q-042: the harvest, brought back.** Catch one real push on the yes install and read it end to end; or write up exactly what was watched and what was not.

Why a third slice: the emulator's process ended at 23:24 on 2026-12-02, three hours before the first send the simulator expects (about 02:37), so the watch that slice 2 was budgeted for never covered a window in which a send was expected. The rig is detached and costs little; this slice ends tonight after the 22:00 window, with a push read end to end or with the absence written up.

Deliverables: "A received push" in `findings/android/README.md`; the open list of `findings/longitudinal/README.md`; `scripts/emulator.sh` and `docs/03-environment.md` (the fixes below).

## What was found at the start (19:14 on 2026-12-03)

- The rig's three tasks were dead and the emulator gone. Last night: the phone's timezone went to GMT at about 19:01 (and its clock 381 s back), the emulator's process ended at 23:24 with no line in its log, the watcher gave up at 23:29. The Mac ran on battery from about 22:00, fell to 1% and was restarted at 18:53 today.
- So the watch covered 12:34 to 23:24 on 2026-12-02 (hooks off 13:18 to 14:18 and 17:43 to the app's next start), and nothing from 23:24 to today 19:23.
- The app's saved copy of the user object says the timezone is GMT (saved 21:30 on 2026-12-02); at the sign-up it held the Mac's zone. So the server has counted this user's days in GMT since last night.
- At 19:24 today the launcher alias `PreStreakSaver5Launcher` is enabled (none was on 2026-12-02), and the one alarm is `UNEXTENDED_STREAK_APP_ICON_UPDATE` at 21:00:30 today.

## Steps

- [x] Find why the rig died; read the Mac's power log and the last lines the rig wrote
- [x] `scripts/emulator.sh`: `start` pins the zone (automatic zone off, the zone as a property before Android starts) and, with `EMU_HOLD_NET=1`, boots with the network held back; `net on|off`
- [x] Boot `duo-root` offline at 19:23, check zone, clock and that nothing was delivered; hooks, poller and watcher running detached into `workspace/android/6.106.7-2508/q043-harvest-20261203a/`; state at boot saved under `state/`
- [x] One more observe-only hook: the launcher alias the app enables (`component`)
- [x] 20:01:02: `scripts/emulator.sh net on`. Firebase handed over 12 deliveries: two practice pushes, each sent six times while the phone was offline (EV-0126, EV-0127). No `intendedReceiveDate` in any; one notification shown, the second replacing the first
- [x] The shown push: both channels, the posted record, a screenshot of the shade; the tap, the swipe and the button read from the intents the app created, without tapping (a tap would open the app, and the install is watched as a user who stays away)
- [x] Evidence EV-0123 to EV-0128 registered; "A received push, end to end", "What the phone tells the server about the user's day" and the icon on a device written into `findings/android/README.md`; the comparison with the simulator into `findings/longitudinal/README.md`; catalog, hypotheses, copy file, decision logic and the simulator's notes updated
- [x] Q-043 answered (observed). `/phase-gate P0`: `claim-audit` on the new claims, 25 claims, 11 upheld, 7 fixed, 7 reviewed, all applied; PASSED-WITH-GAPS (`14831d6`)
- [ ] After 21:00:30 (the alarm has a one-hour window): the enabled alias before and after, and the next alarm (Q-042)
- [ ] About 21:52 and 22:00 to 22:35 on the phone's clock: whether an evening push comes now that the saved user holds the phone's zone again, and of which type. A push received live would also show whether a receipt ends the server's repeats
- [ ] `/handoff`: STATUS rewritten, the session log, the note to Eli. The rig stays up for the night (about 03:07, the next daily reminder)

Do not open the app or do a lesson before the first push has come.

Agents: none. The rig's processes are detached and the readings are single commands; the judging is the chief's.

Done when: Q-043 is answered with what the phone received (or with the exact hours watched and nothing received), the zone bug cannot recur (`emulator.sh`), the evidence is registered, and the rig is still watching at the handoff.
