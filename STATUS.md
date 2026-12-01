# STATUS

This is the live board. The chief engineer updates it at the end of every slice (`/handoff`). Keep each section short. History goes in the session log.

## Now / Next

- **Phase:** P1 is answered and waits for its gate. P0 has its toolchain and needs the device work. P5 (simulation) can start on the simulator.
- **Plan (ADR 0004):** the chief completes the project end to end. P5 is a simulation track. There is no diary, no login by Eli and no waiting on calendar time.
- **Next slices:**
  1. **P5.** Build the simulator skeleton in `src/nrea/sim` with tests, and load it with the starter rules from `findings/prior-art.md` section 5 (Q-054). It needs no tools, so it can start in any session.
  2. **P0.** Boot `duo-root`. Get the APK from a public mirror, verify its signing certificate against `assetlinks.json`, install it, and register the version and hashes (Q-002, Q-003). Then check the notification parser on a real dump (Q-004).
  3. **P3.** Run the `apk-topic-sweep` workflow as soon as `base.apk` is in `workspace/`.
  4. **P5.** Mine one part of the public KDD dataset for the gaps between reminders (Q-053). Mind the disk.
- **Restart point.** rea is registered, but its MCP tools and the project PATH (`rea`, `adb`, `jadx`) only load when Claude Code starts from a shell that ran `source scripts/env.sh`. Until then the chief calls the tools as `source scripts/env.sh && <tool> …`. Slice 1 needs none of this.

## Waiting on Eli

Only install prompts can appear here (ADR 0004).

- (nothing pending) The core and Android toolchain is installed. `scripts/bootstrap.sh traffic` (mitmproxy, frida-tools) will raise one more prompt when P4 starts.

## Blockers

- (none)

## Constraints to watch

- **Disk:** 18 GiB free on 2026-11-30, after the Android SDK and the `duo-root` image (9.6 GB). Still to fit: the AVD's data, the jadx tree, the APK set, and at most one or two parts of the 9.35 GB KDD dataset. Do not create `duo-play` unless a question needs it.
- **Power:** the Mac was on battery during the first session. The chief checks power and lid state before any long unattended run.

## Phase gates

| Phase | Gate |
|---|---|
| P0 | open (toolchain done; device, APK and parser checks remain) |
| P1 | PASSED-WITH-GAPS (2026-11-30). Audit: 65 claims, 41 upheld, 24 flagged, 9 real fixes applied. Gaps: the shareholder letters are unread (seed 5); EV-0004 has no saved transcript artifact; every iOS ask rests on Duolingo's own screenshots plus one third-party capture. |
| P2 | open |
| P3 | open |
| P4 | open |
| P5 | open (simulation track, not started) |
| P6 | open |
| P7 | open |
| P8 | open |

## Handoff

Written 2026-11-30, end of the first session's second slice.

- **Read first:** `docs/adr/0004-simulation-and-test-accounts.md`, then `findings/prior-art.md` sections 4 and 5.
- **Toolchain:** everything is project-local (`docs/03-environment.md`). `make doctor` is green except the optional traffic tools. Q-001 stays `in_progress` until one real call per surface has worked: an APK through `rea inspect-android-package`, a device through adb, and a tab through the CDP Chrome. EV-0031 holds the readiness reports.
- **Getting the APK (Q-002):** not started. The plan is a public mirror plus a certificate check against `https://www.duolingo.com/.well-known/assetlinks.json`. `apksigner` comes with the Android build-tools, which are not installed yet (`sdkmanager "build-tools;35.0.0"`), or use `rea inspect-apk-signature`.
- **Open threads from P1:**
  - The stop rule is 5 days (2022) or 7 days (2023). Treat it as a parameter until the APK strings or a real send settles it.
  - The KDD dataset exists (EV-0005). Its `history` column gives the gaps between a user's reminders. One part is enough for Q-053.
  - A paywalled day-by-day email log (uxdesign.cc) would bear on Q-052. It was not read.
  - The shareholder letters were not read (seed 5). Low value; pick them up only if P7 needs a number.
- **Simulator design intent (Q-054):** rules live in `findings/sim/rules.yaml` and are checked by `nrea validate` like the catalogs. The user state uses Duolingo's own seven growth-model states (prior-art section 1.7). Every open value (stop day, streak-saver hour, daily cap) is a named parameter with a default and a source. The Mermaid diagrams for D3 are generated from the same rules.
- **Workflow size:** `claim-audit` on three files ran 12 skeptics, over the limit of 10. Pass at most two files per run.
- **Housekeeping:** agents that browse with Playwright write into `.playwright-mcp/`, which is now gitignored. Raw sweep output is in `workspace/p1/`. Never `tail` a log that has progress bars without `tr '\r' '\n'` first.

## Session log

| Date | Slice | Questions | Outcome | Commit |
|---|---|---|---|---|
| 2026-11-30 | Repo setup | — | Engineering scaffold, docs, agents, workflows, tooling, CI | (initial) |
| 2026-11-30 | Plan change | Q-042, Q-050…Q-055 | ADR 0004: simulation replaces the phone diary and the chief completes everything. Mission, plan, P5 questions, protocol and scope rewritten. | 9b51375 |
| 2026-11-30 | P0 toolchain | Q-001 | Project-local toolchain installed without touching Homebrew's Node: Node 24.23.0, rea 7.0.0, JDK 21, jadx, apktool, Android SDK, `duo-root` AVD. rea registered with Claude Code. | env: project-local toolchain |
| 2026-11-30 | P1 prior art | Q-010, Q-011, Q-012 | Sweep of 4 lanes with verification: 30 sources registered, `findings/prior-art.md` written, 16 hypotheses, 9 notification types and 6 asks entered as `published`. | findings(prior-art): P1 synthesis |
