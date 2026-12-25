# Current slice

**Q-005, slice 1 of 2, with Q-087, slice 1 of 1** (the fifty-fifth session, kicked off at 11:49 EST
on 2026-12-25 with `/kickoff Q-005`; AC power, lid open, 19 GiB free, the web watch running).

- **Q-005:** can the Android app's HTTPS be read with a system CA on the rooted emulator, does the
  app pin, and does the fallback work? Deliverable: `findings/traffic/README.md`, the TLS section.
- **Q-087** (registered at this kickoff): what Firebase kept for the yes install from 18:49 EST on
  12-16 to today. Deliverable: `findings/longitudinal/README.md`.

One device leg serves both: the yes install's reconnect, made under the proxy.

## Why this order

- The yes install is read first, from its own live disk state. A state of the phone without that
  install, online, may be handed its queue or may report the app as gone (our reading of how
  Firebase treats one device id, not tested): `p0-clean` and `q040-decline` stay offline until the
  read is saved.
- The CA goes over a tmpfs (`scripts/emulator.sh ca-mount`): nothing is written to the system
  image, no reboot, and a snapshot load takes it away. The documented `install-ca` rewrites the
  system overlay and reboots twice.
- The proxy reads Duolingo's hosts only and listens on the Mac's loopback. Firebase's own
  connection does not pass through it.

## Steps

- [x] Step 0 (no slice): `last reboot`, the web watch's status, the inbox pull, each in the watch log
- [x] Q-087 registered; Q-005 in progress
- [x] The jadx tree rebuilt into `jadx-rebuilt`, before the boot (763 MB)
- [x] Tools: `scripts/mitm-tls-log.py` (hosts and TLS outcomes, no paths or bodies),
      `scripts/emulator.sh ca-mount`, `scripts/mitm.sh` detached; rehearsed on the Mac against a
      neutral host, with a client that trusts the CA and one that does not (commit `12f11a2`)
- [x] The read: cold boot with the network held (a second one, in the install's zone); hooks; the
      CA mounted and seen in the app's own mount namespace; proxy on; the expectation at 12:00:51;
      the network on from 12:01:53 to 12:16:53, nothing opened; proxy off, a dump, the snapshot
      `q087-day23-offline`
- [ ] The phone up, offline, until the two follow-up alarms of 13:02 have fired; then the masked
      copy again, the rig stopped, power off
- [x] The sanitized capture and the host log to a `traffic-analyst`, the queue to a second finder
- [ ] One checker holds both records against the run's frozen files and registers
- [ ] Write-up: the TLS section and the capture's first requests; the read's section; both answers
- [ ] `/handoff`

## Agents

`traffic-analyst` (Opus) on the sanitized capture; one Opus checker that registers. The chief
drives the phone: the read is one shot.

## Done when

Q-005 has an answer that rests on an observation: per host, whether the app's requests decrypted
or the handshake was refused (then ADR 0002 applies and the refusal is the evidence). Q-087's
queue is registered beside its expectation, branch by branch.

## After this slice

Q-041 slice 2 (the settings walk on the yes install, under the proxy, from the snapshot of this
read) and Q-040 slice 2 (a lesson on the no install, online; a sign-up walk under the proxy).
