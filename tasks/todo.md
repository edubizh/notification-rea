# Current slice

(no slice in progress)

Next, with no device: `/kickoff Q-081` (what the audits and gates of P5 to P8 left to apply; its item 8 is this gate's). On the device, plugged in and with room for a snapshot: the online block (Q-005, Q-040's second slice, Q-041), and Q-083, one short reconnect of the yes install. With no emulator: Q-084 (web push and a test inbox).

## Review of the last slice (fortieth session, 2026-12-13 from 18:09; the P5 gate)

- **Asked for:** `/phase-gate P5`.
- **Result:** P5 PASSED-WITH-GAPS. P4 and P8 are the phases still open.
- **The exit criteria** (`docs/01-plan.md`, P5):
  - [x] Every question of P5 answered: eleven of eleven.
  - [x] Every rule cites evidence and passes `nrea validate`: 46 rules, none without evidence.
  - [x] The simulator reproduces the clock-run observations: the replay and clock-run tests are green; 37 of the 38 icons shown, the other named.
  - [x] Transcripts for new user, active, at-risk, lapsed and returning: fifteen scenarios.
  - [x] The analysis of timing and of copy over the days is written, in the longitudinal notes.
  - [ ] The clock run covers the whole timeline: not an active day, because no lesson starts offline. A gap, held by Q-040.
- **Landed:**
  - [x] Four `claim-audit` runs side by side, aimed at the lines commit `a173df9` changed and at two sections never audited: 197 claims, three votes on every one, 124 upheld, 50 to fix, 23 to review.
  - [x] Three single auditors: three answers never audited (49 statements, 19 upheld); two answers and seven amended entries (144 rows, 131 upheld); the catalog, the rule notes, the scenario files, D3 and a sweep (65 rows, 52 upheld, 11 sweep hits).
  - [x] Fourteen rulings written (`workspace/audit/s40/rulings.md`), three of them correcting rulings of the afternoon. Applied by the chief: the longitudinal notes, the simulator's notes, the rule notes, the catalog, the observed and scenario files, D3's generator, five answers, five evidence entries. Applied by two Opus appliers, their logs read: the report, the psychology file, the playbook and D4.
  - [x] Two things checked at their source and registered or amended: the growth-model post's formulas (EV-0263), and the heads-up lines of the stop notice in the phone's log (EV-0260, EV-0262).
  - [x] Two questions registered for gaps that had none: Q-083 (the pause after the stop notice) and Q-084 (real sends by web push and email). Q-081 has an item 8.
  - [x] Transcripts and D3 regenerated; the matrix regenerated to the same file; `make check` green; STATUS, the session log, the handoff and eight lessons written; one commit, pushed.
- **Found, beyond wording:** a fourth reading of the stop day (five days that no freeze covered end on the same evening as seven days from the lesson); the stop notice was shown as a heads-up, twice; D3's transition from at-risk WAU straight to reactivated is not in Duolingo's own formulas.
- **Decided and not built:** a simulator setting for a stop that counts only days no freeze covered (it would move every timeline with a freeze; it needs a question first); the transcript's label for a value a scenario states.
- **Not done, and where it goes:** the audit of this gate's own corrections, the 32 items the appliers logged as not applied, and D3's day boundaries against the post's formulas (Q-081, item 8, and the P8 gate).
