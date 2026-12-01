# Current slice

**Slice:** P1 prior art (Q-010, Q-011, Q-012) → `findings/prior-art.md`. Parallel track: P0 toolchain (Q-001).
**Agents:** the `prior-art-sweep` workflow, run `wf_dcb699b1-9cf`, with four lanes instead of the default three (8 Opus agents):
`primary-research` (seeds 1, 6, plus the KDD dataset), `duolingo-voice` (seeds 2–5), `official-user-facing` (seeds 7–9), `third-party-observations` (seeds 10–12, plus dated real-world notification timelines).

- [x] Apply Eli's plan change (ADR 0004): mission, plan, P5 questions, longitudinal protocol, scope, STATUS. Commit and push.
- [x] Launch `prior-art-sweep` in the background
- [ ] P0 in parallel: install the toolchain (Eli approves the prompts), register rea, run the readiness checks
- [ ] When the sweep returns: review each lane and apply the verifier verdicts
- [ ] Write `findings/prior-art.md`: verified claims, then hypotheses H-xx with the phase and method that will test each
- [ ] Enter the published facts in the catalogs as `published`
- [ ] `/handoff`: `make check`, questions, STATUS, commit, push, progress note

**Done when:** every seed in `docs/06-prior-art-seeds.md` is checked or marked unverifiable, `findings/prior-art.md` exists with cited claims, and Q-010 to Q-012 are answered or re-budgeted.
