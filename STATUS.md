# STATUS

This is the live board. The chief engineer updates it at the end of every slice (`/handoff`). Keep each section short. History goes in the session log.

## Now / Next

- **Phase:** P0 (environment) and P1 (prior art) can start in parallel. P1 needs no tools beyond the web.
- **Next slices:**
  1. **P1.** Run the `prior-art-sweep` workflow, then write `findings/prior-art.md` (Q-010, Q-011, Q-012).
  2. **P0.** Run `make doctor`, then `make bootstrap` (Eli approves each install), then register rea and restart (Q-001).
  3. **P0.** Run `scripts/emulator.sh create`. Then Eli installs Duolingo on `duo-play`. Then pull the APK (Q-002, Q-003).
  4. **P0.** Hand Eli the P5 protocol so the 14-day clock starts as early as possible (`findings/longitudinal/README.md`).

## Waiting on Eli

- [ ] Approve the toolchain installs (`make bootstrap`). Node must go to ≥ 24.22.1 for rea, which also affects other projects.
- [ ] Sign in to Google Play on the `duo-play` emulator, install Duolingo, and log in with an account you own.
- [ ] Log in to Duolingo in the CDP Chrome window (`scripts/chrome-cdp.sh`).
- [ ] Start the 14-day P5 protocol on your phone. Tell the AI the phone OS and whether you'll use a fresh account.
- [ ] Decide ADR 0002 (TLS pinning policy), but only if pinning shows up (Q-005).

## Blockers

- (none yet)

## Phase gates

| Phase | Gate |
|---|---|
| P0 | open |
| P1 | open |
| P2 | open |
| P3 | open |
| P4 | open |
| P5 | open (not started) |
| P6 | open |
| P7 | open |
| P8 | open |

## Handoff

The repo was bootstrapped on 2026-11-30, with no investigation work done yet. Start with `/kickoff`.

## Session log

| Date | Slice | Questions | Outcome | Commit |
|---|---|---|---|---|
| 2026-11-30 | Repo setup | — | Engineering scaffold, docs, agents, workflows, tooling, CI | (initial) |
