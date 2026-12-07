# ADR 0005: Our own push payloads, delivered on the offline emulator

- Status: accepted (2026-12-06). Decided by Eli. It widens "observe-only" in `docs/05-scope-and-ethics.md` by this one thing and by nothing else.

## Context
The Android build knows 65 kinds of push (EV-0069). Our installs have received three of them: `practice`, `streak_saver` and the silent `remove_and_resend_silent` (EV-0126, EV-0129, EV-0131). Any other kind reaches a user only when the server decides to send it, and nothing in this project waits on real time (ADR 0004). What the phone does with each kind is in the code, but part of that code did not decompile (Q-045), and code that was read is still not behavior that was seen. The direct way to see it is to hand the app a payload of that kind and watch.

## Decision (Eli)
The chief may deliver push payloads that we wrote ourselves to our own install on `duo-root`, under these conditions:

1. **Offline, from a snapshot.** The network is off before the first payload, and the snapshot is restored before the network comes back, as for a clock run. The app reports each push it receives and each tap (EV-0088 to EV-0091). Offline those reports stay on the phone, and the restore discards them. So nothing that a made-up push causes reaches Duolingo: no receipt, no tracking event, no faked activity.
2. **On the device only.** The payload is handed over on the emulator, either as a broadcast to the app's own receiver sent as root, or as a call into the app's own handler through Frida. Nothing is sent through Firebase or through any server.
3. **Written from what the code reads.** One payload per kind, with the keys the handler reads for that kind and the shape of the pushes we received. This is not fuzzing: no malformed input, and no hunt for crashes.
4. **Nothing else changes.** No bypass of pinning, root detection, integrity checks or paywalls (ADR 0002). No account other than the trial user of the install.

## What such an observation can and cannot support
- It shows **what the phone does with a payload of that shape**: whether it shows it or drops it, the channel, the buttons and the intents behind them, the timers and jobs it sets, and any change of the icon or the widget. That is a `device-observation`. Its summary must say that the payload was written by us, that the network was off, the snapshot's name, and the clock offset if the clock was moved.
- It never shows **that the server sends such a payload**, nor when, to whom or with which words. The title and body in our payloads are placeholders of ours. They are marked as ours and are never quoted as Duolingo's copy.
- A notification type in the catalog does not become `observed` as something a user receives because the phone rendered our payload. Only the phone's handling of it does.

## Consequences
- `docs/05-scope-and-ethics.md` lists this under In scope, with the conditions.
- Q-046 is registered for the work, in P4.
- The simulator may take phone-side rules from these observations (what is dropped, what follows what). Server-side rules keep their labels.
