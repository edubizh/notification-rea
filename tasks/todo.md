# Current slice

(no slice in progress)

**Last finished: Q-040, slice 2 of 2, with Q-041, slice 3 of 3** (the fifty-seventh session,
kicked off at 14:58 EST on 2026-12-25; commits `f444b47` and the handoff's). **Both questions are
answered. Nothing the slice wrote is audited.**

## Review of that slice

- [x] Step 0: the web watch, the inbox, one line in the watch log.
- [x] `scripts/emulator.sh` takes `duo-root2` and `EMU_AVD`; the AVD made with no download.
- [x] Booted with the network held, installed offline, hooks, CA shown on a process started
      after the mount, proxy, baseline dump.
- [x] The expectation in a command of its own, the network a minute later.
- [x] The walk: yes on the primer, "Don't allow" on Android's dialog; the second ask, yes, the
      dialog again, "Don't allow"; Home; the settings with five changes; the zone twice, a cold
      and a warm start. **Not done:** a lesson from Home, which the profile ask walled.
- [x] The end: offline, the capture sanitized with both literals (the second time), dumps, the
      arms, the masked log, power off. No snapshot.
- [x] The capture against the checklist; two checkers registered EV-0327 to EV-0339.
- [x] Written: the Android notes, the ask catalog, the traffic notes (version 2), both answers,
      the carry to six files, Q-090. `make check`, handoff.

**What landed.** A no on Android's own dialog, a yes on the second ask and the state after a
denial for good, on screen and in the permission's flags; the device registration, both
permission answers, one settings save and two zone patches on the wire. The phone was registered
for push before the primer; each no went to the tracker and to no field of the user; a save that
ended with smart scheduling on turned it off on the server.

**What it leaves open.** What the server sends to that install (Q-090). An active day and any ask
at a later lesson's end: a second lesson needs a profile there, so they need an account and real
days, and no question is open for them.

**What went wrong.** The capture was first sanitized without the user's id and name (deleted and
redone before any agent read it). The Mac went to battery during the walk, unseen until its end.

**Left running:** the web watch `rig-20261224`, on AC power only. Both emulators are off.

## Next

**Nothing below waits for a date or for another slice.**

**Step 0 of the next kickoff, whatever its question** (counts no slice): `last reboot`,
`scripts/webpush-rig.sh status`, `scripts/inbox.py pull` (by 2026-12-31 at the latest), each with
a line in `workspace/web/q084/watch.log`. **And two reads, each only inside its window and on AC
power, 15 minutes under the proxy and the hooks with nothing opened, the expectation written
first:** `duo-root` for Q-089 from 05:00 EST on 2026-12-28 to 2027-01-03 (start it with
`EMU_TZ=America/Indiana/Indianapolis`), and `duo-root2` for Q-090 from 20:00 EST on 2026-12-26 to
2026-12-30 (`EMU_AVD=duo-root2` in front of `ca-mount`, `proxy` and `net`). Where both are due:
`duo-root` first, powered off, then `duo-root2`. Outside a window the read is skipped; after it,
its question is parked.

**Q-088, slice 2 of 2** (no device, any hour): the audit of what its first slice wrote, by the
lines its two commits own. STATUS, Next slices, item 1.

**The P4 gate** (no device, any hour): `/phase-gate P4`. It audits what the walk's slice wrote.
STATUS, Next slices, item 2.
