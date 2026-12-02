# Current slice

**Q-043, slice 2 of 2, with Q-055 (slice 1 of 2): the harvest, still running.** Catch one real push on the yes install, online on the real clock, and read it end to end. This is the same slice as before the `/clear` at 13:15 on 2026-12-02; nothing is spent anew on Q-043 or Q-055.

**While it waits: Q-072, slice 2 of 2: `findings/psychology.md`, version 1,** with the Android chains.

State at 13:17 local on 2026-12-02: AC power, lid open, 93%. The emulator, the hooks, the poller and the watcher are up since 12:34. The hooks followed a restart of the app's process at 13:07. No push yet; the first send the simulator expects is at 17:00. Disk 3.3 GiB.

Budget decision for Q-043 (at 2 of 2): no third slice. It ends inside this one, with a push read end to end, or with the absence written up after the windows below.

## Track 1: the harvest (Q-043, Q-055)

- [x] Rig running into `workspace/android/6.106.7-2508/q043-harvest-20261202b/` (see STATUS → Handoff)
- [x] Found at 14:13 that the rig's three tasks had died at about 13:18, with the `/clear`; the emulator stayed online. The phone's log for the gap shows no push and no notification. Rig started again at 14:18 into `…/q043-harvest-20261202c/`, checked with `ps`; lessons and `docs/03-environment.md` corrected
- [x] 17:00 to 17:35 today: nothing came. Registered as EV-0122 with the state at the start of the watch; written into `findings/android/README.md` and `findings/longitudinal/README.md`. The simulator expected nothing at 17:00 for this install (smart scheduling on, and a lesson that day), so the window tests little
- [x] The rig made independent of the session: `scripts/harvest-rig.sh start|status|stop`, running detached since 17:44 into `…/q043-harvest-20261202d/`
- [ ] About 02:37 on 2026-12-03 (23.5 hours after the lesson): the first real test. Check with `scripts/harvest-rig.sh status`
- [ ] 22:00 on 2026-12-03, if no lesson is done: the streak saver. After it, with nothing: answer Q-043 as not observed, write the hours for Q-055
- [ ] When the watcher ends with code 0: the payload from `frida-events.jsonl` (keys against "Push pipeline"), the channel, the posted record, a screenshot of the shade, one tap, the intent from logcat
- [ ] Register the evidence (also the state at the start of the watch), write "A received push" in `findings/android/README.md`, update the catalog entry of the type that came, compare with the simulator's first event in `findings/longitudinal/README.md`
- [x] Nothing came by 17:35: the hours online are written as an observation, the rig stays up for about 02:37 and 22:00 tomorrow, and the slice stays open

Do not open the app or do a lesson before the first push has come.

## Track 2: psychology, version 1 (Q-072)

Deliverable: `findings/psychology.md`.

- [x] Read what the Android work established, with its ids: the report's sections 2 and 8, `findings/android/copy-templates.md`, the asks in the catalog, the readings in `findings/longitudinal/README.md`
- [x] Rewrite section 1 as the design by chain, not as the daily loop (`tasks/lessons.md`, 2026-12-01): thirteen sentences
- [x] Add to the levers what Android changes: twelve levers extended, seven new ones (2.13 to 2.19)
- [x] Bring section 3 (the lifecycle), section 4 (holds back, presses), and sections 5 and 6 up to date
- [x] Check every scope word and label against its source; `make check` green; checkpoint commit `c7984b0`
- [x] `claim-audit` on `findings/psychology.md`: 25 claims, three votes each, 7 upheld, 13 fixed, 5 reviewed; all applied, also where the playbook and the report repeat them (`workspace/audits/psychology-v1-claim-audit-20261202.json`)
- [x] Q-072 answered (inferred)

## Track 3: the playbook, version 1 (Q-073, slice 2 of 2)

Added at 13:25, while the audit of track 2 ran. Deliverable: `findings/playbook.md`.

- [x] What Android adds to principles 1 to 17, each with its ids
- [x] Five new principles (18 to 22): the ladder of asks after a no, the rising state on a quiet surface, the user's own alarm, one budget for server and client, a switch per add-on
- [x] "What we would not copy" from 4 to 11 practices; the build order and the limits brought up to date
- [x] `claim-audit` on `findings/playbook.md`: 25 claims, three votes each, 6 upheld, 12 fixed, 7 reviewed; all applied, also in the psychology file, the report and one line of the Android notes (`workspace/audits/playbook-v1-claim-audit-20261202.json`)
- [x] Q-073 answered (inferred)

Not now, and why: Q-045 (the undecompiled timing code) needs jadx or rea's JADX worker, which can take most of the Mac's memory while the emulator must stay up for the harvest. It goes after the harvest.

Agents: none for the rig (its background tasks must belong to the main session). The `claim-audit` workflow for the audit (Opus, under 10 agents).

Done when: `findings/psychology.md` is version 1 with the Android chains, audited, and Q-072 is answered; and the harvest has either given a push that is written up, or its first window is recorded and the rig is still running at the handoff.
