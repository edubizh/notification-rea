# Current slice

**Q-040, slice 2 of 2, with Q-041, slice 3 of 3** (the fifty-seventh session, kicked off at
14:58 EST on 2026-12-25; AC power, lid open, 12 GiB free; the web watch `rig-20261224` up).

One walk of the sign-up under the proxy, on a second rooted emulator, `duo-root2`, with a fresh
install. `duo-root` (the yes install) stays powered off and is not touched.

**Deliverables:** `findings/catalog/asks.yaml` (Q-040), `findings/traffic/README.md` (Q-041), and
the sign-up section of `findings/android/README.md`.

**Agents:** one `device-analyst` for the walk (the only user of the emulator), one
`traffic-analyst` on the sanitized HAR, one checker (`claim-auditor`) that re-reads both records
and registers the evidence. All Opus. No workflow.

## Steps

- [x] Step 0 (counts no slice): `last reboot`, the web watch's status, the inbox pull, one line
      in `workspace/web/q084/watch.log`. Q-089's window is not open (from 05:00 EST on 12-28).
- [ ] `scripts/emulator.sh` takes a third name, `duo-root2`, and `EMU_AVD` for the commands that
      address a device; no SDK download when the image is on disk. Create the AVD. **20 minutes
      at most; the fallback is the yes install with a snapshot first, and Q-089 parked.**
- [ ] Boot `duo-root2` with the network held and the zone named; read its log for FATAL; install
      the split set offline; frida-server and the rig; `ca-mount`, shown on a process started
      after it; the proxy; a baseline dump.
- [ ] The expectation, each branch whole, in a command of its own; a minute later `net on`.
- [ ] The walk, at human pace: first launch; the sign-up as a trial user; **yes on the primer,
      then "Don't allow" on Android's own dialog**; the first lesson; the second ask at its end:
      **"TURN ON REMINDERS", and "Don't allow" again if the dialog comes** (denied for good);
      Home; one lesson from Home; the notification settings if a trial user reaches them (one
      reminder-time change, smart scheduling, one push switch, one email switch); the phone's
      zone changed while online; one restart of the app.
- [ ] End: `net off`, `proxy off`, `mitm.sh stop` with the new user's id and name as literals,
      a dump, the saved fields (permission flags, arms), a snapshot in airplane mode if the disk
      allows, power off. Masked log made at the end.
- [ ] The HAR against the checklist of `findings/traffic/README.md`; a checker registers what
      both records say.
- [ ] Write: the traffic notes, the Android notes' sign-up section, the ask catalog, the
      report's unknowns 7, 10 and 17, the answers of Q-040 and Q-041. `make check`. `/handoff`.

## Done when

The capture holds the device registration and the request that carries the permission answer,
or says with the proxy's own log why not; a no on Android's own dialog, the second ask after it
and the state after a second no are seen on screen and in the permission's flags; each checklist
item of the traffic notes is ticked or says what the walk did instead; the evidence is registered
by a checker; Q-040 and Q-041 are answered with their labels, and `make check` is green.

## Not in this slice

A tap on a notification with the request it sends (the yes install, in the boot of Q-089's
read). The cadence of the re-asks, which needs three real days on an install that is online.
What the server sends to this new install over the next days: a later reconnect of `duo-root2`
reads it, and nothing waits for it.
