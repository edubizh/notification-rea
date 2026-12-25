# Current slice

(no slice in progress)

**Last finished: Q-005, slice 1 of 2, with Q-087, slice 1 of 1** (the fifty-fifth session, kicked
off at 11:49 EST on 2026-12-25; commits `12f11a2`, `92041ad` and the handoff's). **Q-005 and
Q-087 are answered. Q-041 is at 2 of 3 slices.**

## Review of that slice

- **What landed.** One reconnect of the yes install under a proxy, from 12:01:53 to 12:16:53 EST,
  with nothing opened. The app's HTTPS was read: six of six handshakes accepted on three Duolingo
  hosts, none refused (EV-0318). The queue held 66 messages: two practice pushes a day for 12-17
  to 12-21 and a second stop notice, first sent at 02:11:40 on 12-22, 6 days and 23 hours after
  the app's last write of its user copy, as the first notice had been (EV-0321, EV-0322). On the
  wire, a receipt for each of the 66 deliveries (EV-0319, EV-0320). The sections are "The first
  capture" in `findings/traffic/README.md` and "The fifteenth to twentieth day" in
  `findings/longitudinal/README.md`.
- **What the check changed.** One checker on the two finders' records: 159 statements, 133 held,
  20 corrected, 6 not verifiable; it registered EV-0318 to EV-0324. A second, short check for the
  follow-ups of 13:20:54.
- **What the expectation missed.** The notice's day (12-22, not 12-23), the count (66, not 80 to
  100), the silent pushes (none), and the order of belief: a dropped queue had been put first.
- **What went wrong.** A first boot in the wrong zone, offline, for a minute; the username left
  in the sanitized capture until the analyst reported it; the documented proxy pattern, which
  would have read nothing. Each has a line in `tasks/lessons.md` or in STATUS, Constraints.
- **New tools.** `scripts/emulator.sh ca-mount`, `scripts/mitm.sh start|stop|hosts`,
  `scripts/mitm-tls-log.py`, with a test for the proxy's host pattern.
- **Not audited.** Both new sections and the two answers (Q-088, part 3).
- **Left running:** the web watch `rig-20261224`, on AC power only. The emulator is off.

## Next

**Step 0 of the next kickoff, whatever its question** (counts no slice): `last reboot`,
`scripts/webpush-rig.sh status`, `scripts/inbox.py pull` (by 2026-12-31 at the latest), each with
a line in `workspace/web/q084/watch.log`.

**Then Q-088** (a should, two slices, no device, any hour): the simulator and the deliverables
after the second week, and the audit of what this slice wrote.

**The phone is not started before 05:00 EST on 2026-12-28.** From then, and by 2027-01-03:
**Q-089**, one short read of the yes install, unopened since its second stop notice, to see
whether the reminders came back by themselves. Only after it **Q-041, slice 3 of 3**, the walk
under the proxy, which opens the app (STATUS, Now / Next, "The order").
