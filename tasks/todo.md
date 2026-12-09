# Current slice

(no slice in progress)

Next: `/kickoff Q-050`. One slice is left, with no device: the month, the tap's eight days and the no install's week as observed data beside their scenarios (`findings/sim/observed/`), then the rules they support, tests first, then Q-050's answer (STATUS, Next slices, item 1). If the session falls between the late evening of 2026-12-09 and 2026-12-11 and the Mac is plugged in, do the 15-minute reconnect first (Q-058; STATUS, Handoff, "The next reconnect").

## Review of the last slice (Q-050, slice 3 of 4, 2026-12-08)

- **Asked for:** a tap and a lesson on the day after the lesson, and the install that said no on its re-ask days, all offline.
- **Landed:**
  - One tap on the reminder: it leads into a lesson, which closed at once offline; the shade emptied, the icon stayed (EV-0148).
  - Eight days after the tap: the icon's week counts from the last open (EV-0149). Five legs on two installs now.
  - The no install's first week from the sign-up's own minute: the icon's three steps, two frozen nights, three lost-streak evenings, then no alarm, with no permission; the five "unhinged" timers fired and showed nothing (EV-0151).
  - Two opens of the no install, 6.7 and 14.7 days after its asks: no ask for notifications; "Welcome back!" and the profile ask at the second (EV-0150).
  - A tap section and a new section in `findings/android/README.md`; a results section and two limits in `findings/longitudinal/README.md`; four catalog entries; seven lines in `docs/03-environment.md`; five lessons.
  - 384 tests, `make check` green. The emulator is off with the day-4 install back.
- **Not done, and why:**
  - A lesson on either install: none starts offline. An active day and the ask at a lesson's end moved to Q-040's second slice, online on the real clock.
  - The no install's opens on its days 2 and 3: the first load came up 6.7 days on. The first week was run untouched instead, which the opens would have disturbed.
  - No widget card was read in these runs.
- **What the plan had wrong:** a lesson offline; a snapshot saved online keeping its clock; an agent per lesson (none was used).
- **What worked:** reading the alarm dump after the failed radio trick, which showed the 19-second gap; airplane mode before the clock in one command; a text read of the screen (`uiautomator`) for each open, with two screenshots looked at in all.
- **What to watch:**
  - The no install was online for half a second at each of three loads; only the first is shown not to have reached Firebase.
  - A width cut in a summary shortened alias names; the notes were corrected from the dumps before anything was registered.
  - None of this slice is audited. It goes to the P4 and P5 gates.
