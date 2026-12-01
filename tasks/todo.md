# Current slice

Started 2026-11-30 (second session). The APK decision (Q-002) is still open, so this session takes every track that does not need the app.

## Slice 1: the fixed reminder time (Q-054), with the web onboarding pass in the background (Q-022)

- [x] Fix the last session-log row in `STATUS.md` (commit `1c6a9d7`)
- [x] Bring `.claude/agents/web-analyst.md` in line with ADR 0004
- [x] Start CDP Chrome on a fresh throwaway profile; brief `web-analyst` for the logged-out onboarding click-through (Q-022), in the background
- [x] Simulator, test first: a `smart_scheduling` switch in every profile, `R-PRACTICE-REMINDER-FIXED` at `$reminder_time` (17:00, inferred), and the stop notice on that path
- [x] Scenario `fixed-time`; transcripts and the lifecycle file regenerated
- [x] `findings/sim/README.md`, `findings/flows/decision-logic.md` section 5 and `findings/longitudinal/README.md` updated
- [x] `make check` green, committed and pushed

## Slice 2: psychology and playbook, version 0 (Q-072, Q-073)

**Deliverables:** `findings/psychology.md` (D7), `findings/playbook.md` (D8).

- [x] Brief two `osint-researcher` agents, in the background: Duolingo's own stated rationale, and a verified bibliography for the mechanisms
- [ ] Draft `findings/psychology.md`: one section per lever with mechanism, where Duolingo uses it (ids), the rationale and its label, and what would change the reading
- [ ] Draft `findings/playbook.md`: transferable principles, each backed by findings, each with its limits
- [ ] Fold in the agents' sources: `published` where Duolingo states the reason, the bibliography id on mechanism lines
- [ ] `make check`, commit, push, progress note

**Done when:** both files exist, every sentence about Duolingo cites ids, each rationale carries a label, and the unknowns are listed.

## In flight: the web onboarding pass (Q-022)

- [ ] The `web-analyst` reports: step table, primer copy and controls, decline behavior, EV ids
- [ ] Review its evidence, then write it into `findings/web/README.md` and `findings/catalog/asks.yaml`
- [ ] `make check`, commit, push, progress note

**Done when:** the web README says whether the primer renders for a logged-out visitor, with its copy and what a decline does, each claim cited.
