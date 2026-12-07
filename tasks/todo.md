# Current slice

(no slice in progress)

Next: `/kickoff Q-050`, from a shell that ran `source scripts/env.sh`. The lapse to day 30 on `duo-root`, offline, from the snapshot `q055-day1-offline`, with `scripts/clock-run.sh` (STATUS, Next slices, item 1; `docs/03-environment.md`, "Clock runs"). On battery, take `/kickoff Q-074` instead. If the session falls between the late evening of 2026-12-09 and 2026-12-11, do the 15-minute reconnect first (Q-058; STATUS, Handoff, "The next reconnect").

## Review of the last slice (Q-042, slice 1 of 2, 2026-12-06)

- **Asked for:** which mechanism makes each local schedule fire in an offline clock run, and whether the app then does what it does at the real time.
- **Landed:** `scripts/clock-run.sh` with its offline check and `tests/test_clock_run_script.py`; run A, three days in eleven hops (EV-0136, EV-0137); run B, the control (EV-0141); the code behind the new steps (EV-0138 to EV-0140); a section in the Android notes, the protocol corrected, the environment notes, the device agent's method, two catalog entries. Q-042 answered (observed) in one slice. 334 tests, `make check` green.
- **What the plan had wrong:** it expected alarms to fire on a hop and jobs to need a forced run. Jobs ran by themselves; the inexact alarm waited for its window's end. The first hop past the alarm showed it, because the alarm dump was read before anything else.
- **What worked:** the hard rule inside the tool, tested with a stand-in for adb, so two snapshot loads and thirteen hops stayed offline by a check and not by care; a short summary per step; using the control's wait for a code read by an agent, and checking five of its claims in the tree; shortening the control to a hop near the window's end when the Mac went onto battery.
- **What to watch:**
  - A tracked file was patched from the shell once more, against the lesson of 2026-11-30. The lesson is sharper now.
  - The first job summary printed other apps' jobs: its filter kept a flag past the section. Fixed before the first hop.
  - Two of the chief's own first readings were too strong and were rewritten after the code read: "the phone keeps its own count of the streak" and "the widget is drawn on the phone". Each fits two explanations, and the notes now say so.
  - The analyst used 48 tool calls for a budget of 30.
  - None of this slice is audited. It goes to the P4 and P5 gates.
