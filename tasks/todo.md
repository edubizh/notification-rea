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
- [ ] 20:00:30: `scripts/emulator.sh net on`. Read what Firebase hands over after 20 hours offline: each payload's `type`, `intendedReceiveDate` and `google.sent_time` (when the server sent it), and whether the phone shows or drops it
- [ ] About 20:55 and after 21:00:30 (the alarm has a one-hour window): the enabled alias before and after, and the next alarm (Q-042)
- [ ] 22:00 to 22:35: the streak saver, if the server still counts a streak for this user. Check what timezone the app's copy of the user object holds by then
- [ ] If a push is shown: the channel, the posted record, a screenshot of the shade, one tap, the intent from logcat
- [ ] Register the evidence (last night's watch and its end; tonight's reconnect; the icon alias; the zone the app reported). Write "A received push", the zone finding and the icon observation into `findings/android/README.md`; the hours watched into `findings/longitudinal/README.md`; update the catalog entry of any type that came
- [ ] Answer Q-043 (a push read end to end, or not observed with the exact hours); `docs/03-environment.md` and `tasks/lessons.md`; `/handoff`

Do not open the app or do a lesson before the first push has come.

Agents: none. The rig's processes are detached and the readings are single commands; the judging is the chief's.

Done when: Q-043 is answered with what the phone received (or with the exact hours watched and nothing received), the zone bug cannot recur (`emulator.sh`), the evidence is registered, and the rig is still watching at the handoff.
