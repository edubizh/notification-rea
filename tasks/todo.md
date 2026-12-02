# Current slice

- [ ] (no slice in progress)

Last finished (2026-12-02): Q-043, slice 1 of 2: the rig for a received push, and the yes install nine hours after its sign-up.

Review:
- No push was caught. The Mac was on battery (60% and falling 6% in twelve minutes with the emulator up) and the first send the simulator expects was five hours off, so the emulator was powered off cleanly after 10 minutes online.
- Built and tested: `scripts/harvest-watch.sh` (its notification path, with a notification from the shell; not its battery guard or deadline) and `scripts/frida/observe-spawn.py` with `notify-observe.js` (hooks loaded in the running process, then in a process held at its start after `am kill` and a widget broadcast; no error, no crash).
- Observed and registered as EV-0120: nothing posted and no channel; the app starts at boot for the widget; one alarm after the boot where the walk had left seven; the same five workers, none for a reminder.
- A mistake caught before the commit: the first write-up said 14 minutes online and a power-off at 12:21. The files' times say 12:06:53 to 12:16:40. Corrected in the findings, the evidence entry and STATUS.
- Not done: the push itself (payload, channel, shade, tap). That is slice 2, on AC power.
- Refused by the harness: deleting the snapshot `p0-clean`. Disk is at 1.1 GiB; the options are in STATUS under Waiting on Eli.

Next up is in `STATUS.md` → Handoff: `/kickoff Q-043` on AC power, or `/kickoff Q-074` on battery.
