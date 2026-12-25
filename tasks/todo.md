# Current slice

**Q-088, slice 1 of 2** (the fifty-sixth session, kicked off at 13:53 EST on 2026-12-25; AC power,
lid open, 12 GiB free; no device). Deliverable: `findings/sim/README.md`, with the rule set, the
install's scenario and observed file, the regenerated transcripts and D3, and the carry to D4, D7,
D8 and D9.

Step 0 (counts no slice) is done: the web watch `rig-20261224` is up and has received nothing;
the inbox has nothing new; both are a line in `workspace/web/q084/watch.log` at 13:53:51.

## The decision, written before the code

**Built: one switch, `contact_moves_stop`.** The count of days that ends the practice pushes and
places the stop notice runs from the last lesson or from a later contact that a scenario lists,
the same contact that moves the reminder. Why now, where Q-085 built nothing:

- Both stop notices lie 6 days 23 hours after the app's last write of its user copy, to within a
  second (EV-0322). Of the three readings of the first notice's day in the note of
  `stop_after_days`, only the count from that write gives the second notice's day as well: the
  count from the last lesson has no lesson to count from, and no freeze was held.
- With the switch the published 7 gives both notices, so the three scenarios of our install drop
  their measured `stop_after_days: 8`. That is a test on the first cycle of something read from
  the second, and one measured value fewer.
- Both of Q-087's readings give the same sends in the one scenario where a contact follows a
  stop. The switch is the first reading's mechanism; the note says so, and that no scenario has a
  contact early in a pause, where the two would part (Q-089).

**Stays out, as data or as a named disagreement:**

- the notice's hour (an hour before the reminder's second, both times, one install);
- the afternoon push's time (the stand-in 17:00 stays; the sends lay 3 to 55 minutes from it);
- the second flagged push: the rule fires in the second week and the install received none, so
  a lost streak alone is not its trigger; listed as not seen, rule not rewritten;
- a pause that ends by itself (Q-089 reads the one case);
- the silent pushes' absence, and the server's re-posts (the scenario keeps its one switch).

## Steps

- [ ] 1. Tests first: the engine's count from a contact (`tests/test_sim_engine.py`), the schema
      form `{days, contacts}`, and the replay of days 15 to 23 (`tests/test_sim_replay.py`).
- [ ] 2. The engine, the schema, `rules.yaml` (the switch, six rules, the notes of
      `stop_after_days`, `contact_moves_reminder` and the stop notice), the three scenarios.
- [ ] 3. `observed/q055-install.yaml` to 2026-12-25: eleven pushes, the seventh reconnect, what
      the simulator sends that was not received.
- [ ] 4. Regenerate: transcripts, the matrix (must not move), D3. `make check` green, then a
      checkpoint commit and one line in STATUS.
- [ ] 5. The prose: "What the fifteenth to twentieth day added" in the simulator's notes, "The
      simulator after the second week" in the longitudinal notes, every moved number by grep.
- [ ] 6. The carry, from agents' maps: D4, D7, D8, D9, the catalog's stop notice, the answers
      that the second week makes stale; the week's words beside the first week's.
- [ ] 7. `/handoff`.

## Agents (Opus, read-only on tracked files, each writes its file under `workspace/audit/s56/` first)

- four mappers, one a file: D4, D7, D8, D9 against EV-0318 to EV-0325 and this decision;
- one mapper for the catalog, D3's generator text, the traffic notes' cross-references and the
  answers in `findings/questions.yaml`;
- one finder for the two weeks' words by day, and a checker that registers what holds.

## Done when

`make check` is green; the install's scenario runs to 2026-12-25 and the replay tests hold it
against the 54 pushes; D3 and the transcripts are regenerated; the simulator's notes say what was
built and what was not, each with its reason; D4, D7, D8 and D9 carry the second week; the commit
is pushed. Slice 2 is the audit of all of it, of Q-087's section and of the traffic section.
