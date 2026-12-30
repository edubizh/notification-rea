# Current slice

**Q-097** (P5, should; slice 1 of 1), kicked off at 14:36 EST on 2026-12-30: what the reads of
2026-12-30 change in the simulator and in the deliverables. No device, no browser.

- **Deliverable:** `findings/sim/README.md` (D10), with the carry to the catalog (D1), the
  lifecycle model (D3), the decision logic (D4), the psychology file (D7), the playbook (D8) and
  the report (D9).
- **Agents:** Opus only, fewer than ten, no workflow: appliers on disjoint files under one
  rulings file, then one or two checkers on the carried lines. The chief writes the rule, the
  tests, the simulator's notes, the rulings and the answer.

## Steps

- [x] 0. Step 0 at the kickoff: the web watch up, its three event listings byte for byte those of
      00:27 (`workspace/web/q084/read-20261230-1438/`), no reboot since 12-17, AC power, 5.3 GiB
      free. Q-098 is outside its window.
- [x] 1. Tests first, seen to fail: a rule for the `reactivation` push on the thirteenth day after
      the last contact (inferred, a fit made after both pushes; EV-0368, EV-0372); `q055-install`
      to its twenty-eighth day with the seven deliveries of 12-30; the web account's push as data
      for the web; the no install's three reminders held against the fixed-time rule.
- [x] 2. The rule and the data. `ruff`, the simulator's tests green; transcripts, matrix and D3
      regenerated. `R-REACTIVATION-PUSH`, `reactivation_after_days`; a 41st catalog type,
      `N-CAMPAIGN-PUSH`; `observed/no-install-sends.yaml`. `make check` green (659 tests). A
      checkpoint commit. Still owed here: every number that moved, grepped in `findings/`
      after the appliers.
- [x] 3. One rulings file, `workspace/audit/s67/rulings.md`: the facts with their entries, the
      wording, what never to write. Each ruling read against its entries before it goes out.
- [ ] 4. The carry, by appliers on disjoint files: the catalog (a place for the campaign pushes
      `notify_promo` and `year_in_review`; the count of kinds received), D4, the report ("Read
      this first", unknowns rows 1, 17 and 31, section 11, the version line), the psychology file,
      the playbook, the Android notes, a fourth and a fifth capture section in the traffic notes.
      The chief: the simulator's notes and the answer of Q-097.
- [ ] 5. A checker on the lines the slice owns (`git blame`), its findings applied.
- [ ] 6. `make check` green, the Phase line, `/handoff`.

## Done when

The rule fires in the regenerated transcripts with its label and its entries; tests pin the counts
that moved; no deliverable still says that nothing is known after the stop notice, or speaks of
one install's real pushes where there are two; the checker's findings are applied or declined
with a reason; `make check` is green and the commit is pushed.
