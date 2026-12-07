# Current slice

(no slice in progress)

Next: `/kickoff Q-050`, from a shell that ran `source scripts/env.sh`, with the Mac plugged in. The lapse to day 30 on `duo-root`, offline, from the snapshot `q055-day1-offline`, with `scripts/clock-run.sh until` (STATUS, Next slices, item 1, and Handoff, "How to run the lapse"). On battery, take `/kickoff Q-074` instead. If the session falls between the late evening of 2026-12-09 and 2026-12-11, do the 15-minute reconnect first (Q-058; STATUS, Handoff, "The next reconnect").

## Review of the last slice (Q-050, slice 1 of 3, 2026-12-07)

- **Asked for:** the full clock run. The Mac was on battery for the whole session, so the run was not started, and the slice took what the run needs first.
- **Landed:**
  - `src/nrea/clockrun.py` with `nrea clock-next` and `nrea clock-brief`; `scripts/clock-run.sh next` and `until`; a screenshot in every dump. On the pilot's dumps the finder names the hops chosen by hand.
  - A `no_network` span in the simulator; the scenario `clock-run-pilot`, `findings/sim/observed/clock-run-pilot.yaml` and `tests/test_sim_clock_run.py`; "The simulator beside the pilot" in the longitudinal notes.
  - 384 tests, `make check` green. No evidence added and no rule changed.
- **What the plan had wrong:** it listed the replay test as one item with a shade rule in it. A shade would change every transcript and the matrix's counts for an observation of three days. It is a named disagreement now, to be decided with the run to day 30 in hand.
- **What worked:** checking the finder against the pilot's own dumps before any device; changing the observed data in memory to see each replay test fail, since the test and its data were written together; one `until` call for several hops, with the offline check before each.
- **What to watch:**
  - Two tracked test files were appended to with a shell heredoc, against the standing lesson. The lesson now names appending.
  - Two of the new tests passed before their feature existed, and one of them then failed for the test's own fault. A test of "this still happens" proves nothing until the feature is in.
  - `next` and `until` have never run against a device. The first hop of the next slice is their test.
  - The safety check timed out on batches of edits to one file three times. One edit per call went through each time.
  - None of this slice is audited. It goes to the P5 gate.
