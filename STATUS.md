# STATUS

This is the live board. The chief engineer updates it at the end of every slice (`/handoff`). Keep each section short. History goes in the session log.

## Now / Next

- **Phase:** P0 (environment) and P1 (prior art) are running in parallel.
- **Plan change (2026-11-30, ADR 0004):** the chief completes the project end to end. P5 is now a simulation track (clock runs, server reconstruction, a simulator in `src/nrea/sim`). There is no diary, no login by Eli and no waiting on calendar time.
- **In flight:** the `prior-art-sweep` workflow (4 lanes, 8 Opus agents), launched 2026-11-30.
- **Next slices:**
  1. **P1.** When the sweep returns, write `findings/prior-art.md` and enter the published facts in the catalogs (Q-010, Q-011, Q-012).
  2. **P0.** Install the toolchain (Eli approves each install prompt), register rea, run the readiness checks (Q-001).
  3. **P0.** Create the `duo-root` AVD. Get the APK from a public mirror, verify its signing certificate, install it, and register the version and hashes (Q-002, Q-003).
  4. **P0/P4.** Check the notification parser on a real dump (Q-004). Pilot the clock-run method (Q-042).
  5. **P5.** Build the simulator skeleton in `src/nrea/sim` with tests (Q-054), so that rules can be added as P1–P4 produce them.

## Waiting on Eli

Only install prompts can appear here (ADR 0004).

- [ ] Approve the install prompts as they come up: a project-local Node 24 LTS (the Homebrew Node 24.6.0 is left alone), Temurin 21, jadx, apktool, Android platform-tools and command-line tools, mitmproxy, frida-tools, the pinned JADX MCP jar, and rea.

## Blockers

- (none yet)

## Constraints to watch

- **Disk:** 29 GiB free on 2026-11-30. The Android SDK, one AVD, the jadx tree and any public dataset must fit. Create `duo-play` only if a question needs it.
- **Power:** the Mac was on battery at session start. The chief checks power and lid state before any long unattended run.

## Phase gates

| Phase | Gate |
|---|---|
| P0 | open |
| P1 | open |
| P2 | open |
| P3 | open |
| P4 | open |
| P5 | open (simulation track, not started) |
| P6 | open |
| P7 | open |
| P8 | open |

## Handoff

The plan changed on 2026-11-30 (ADR 0004). Read that ADR first. The `prior-art-sweep` run is `wf_dcb699b1-9cf`; if the session ended before it returned, re-run the workflow with the same four lanes (they are listed in `tasks/todo.md`).

## Session log

| Date | Slice | Questions | Outcome | Commit |
|---|---|---|---|---|
| 2026-11-30 | Repo setup | — | Engineering scaffold, docs, agents, workflows, tooling, CI | (initial) |
| 2026-11-30 | Plan change | Q-042, Q-050…Q-055 | ADR 0004: simulation replaces the phone diary and the chief completes everything. Mission, plan, P5 questions, protocol and scope rewritten. Prior-art sweep launched. | docs: simulation track |
