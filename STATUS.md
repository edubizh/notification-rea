# STATUS

This is the live board. The chief engineer updates it at the end of every slice (`/handoff`). Keep each section short. History goes in the session log.

## Now / Next

- **Phase:** P1 has passed its gate. P0 has its toolchain and needs the device work. P5 has a working simulator (version 0, public statements only).
- **Plan (ADR 0004):** the chief completes the project end to end. P5 is a simulation track. There is no diary, no login by Eli and no waiting on calendar time.
- **In flight (2026-11-30):** three Opus agents. One boots `duo-root` and checks the notification parser on a real dump (Q-003, Q-004). One mines part of the public KDD dataset (Q-053). One analyzes duolingo.com logged out (Q-020, Q-023).
- **Next slices:**
  1. **P0.** Once the APK is in `workspace/android/download/` (see Waiting on Eli): verify its signing certificate against `assetlinks.json`, install it on `duo-root`, and register the version and hashes (Q-002, Q-003).
  2. **P3.** Run the `apk-topic-sweep` workflow as soon as `base.apk` is in `workspace/`.
  3. **P5.** Mine one part of the public KDD dataset for the gaps between reminders (Q-053). Mind the disk.
  4. **P5.** Next simulator steps (Q-054): generate D3's Mermaid diagrams from the rules; add the replay test once the clock run exists; replace the published rules with what P3 finds in the code.
- **Restart point.** rea is registered, but its MCP tools and the project PATH (`rea`, `adb`, `jadx`) only load when Claude Code starts from a shell that ran `source scripts/env.sh`. Until then the chief calls the tools as `source scripts/env.sh && <tool> …`. Slice 1 needs none of this.

## Waiting on Eli

Only install prompts were meant to appear here (ADR 0004). One decision had to be added, because a safety check in the harness took it out of the chief's hands.

- [ ] **How do we get the Duolingo APK? (Q-002)** The chief's plan was a public mirror plus a certificate check. The harness refused that download as unauthorized access, and the chief does not work around such a refusal. P3, P4 and the clock runs all need the APK. Pick one:
  1. **You put the file there.** Download the current Duolingo APK or XAPK yourself, from wherever you consider acceptable, and drop it in `workspace/android/download/`. The chief then checks its signing certificate against `https://www.duolingo.com/.well-known/assetlinks.json`, and refuses the file if it does not match. About 2 minutes. Recommended.
  2. **Google Play on an emulator.** The chief creates the `duo-play` AVD (about 8 GB of the 17 GiB left) and opens it with a window. You sign in to Play with any Google account and install Duolingo. The chief pulls the APK set. About 10 minutes, and the cleanest provenance.
  3. **Your own Android phone,** if Duolingo is on it: enable USB debugging and plug it in. The chief pulls the APK set with adb.
  4. **Say explicitly that the chief may download it from a mirror.** The harness may still refuse.
- (no install prompt pending) `scripts/bootstrap.sh traffic` (mitmproxy, frida-tools) will raise one when P4 starts.

## Blockers

- **Q-002, the APK.** Blocked on the decision above since 2026-11-30. Everything that does not need the app continues: the web track, the public dataset, the simulator, iOS from public sources.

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
| P5 | open (simulator v0 built; clock run, server reconstruction and dataset still to do) |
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
- **Simulator (Q-054, 1 of 4 slices spent):** version 0 works. `findings/sim/README.md` explains the rule language and lists what is not modeled. To change behavior: edit `findings/sim/rules.yaml`, run `uv run nrea sim run --all --write`, then `make check`. A rule is `published` when a source says the product does this; a value the source leaves open becomes a `$parameter` with its own label. Still to build: Mermaid diagrams for D3 from the same rules, the replay test against the clock run, a profile-driven fixed reminder time, email, streak freezes, and Android asks.
- **Workflow size:** `claim-audit` on three files ran 12 skeptics, over the limit of 10. Pass at most two files per run.
- **Housekeeping:** agents that browse with Playwright write into `.playwright-mcp/`, which is now gitignored. Raw sweep output is in `workspace/p1/`. Never `tail` a log that has progress bars without `tr '\r' '\n'` first.

## Session log

| Date | Slice | Questions | Outcome | Commit |
|---|---|---|---|---|
| 2026-11-30 | Repo setup | — | Engineering scaffold, docs, agents, workflows, tooling, CI | (initial) |
| 2026-11-30 | Plan change | Q-042, Q-050…Q-055 | ADR 0004: simulation replaces the phone diary and the chief completes everything. Mission, plan, P5 questions, protocol and scope rewritten. | 9b51375 |
| 2026-11-30 | P0 toolchain | Q-001 | Project-local toolchain installed without touching Homebrew's Node: Node 24.23.0, rea 7.0.0, JDK 21, jadx, apktool, Android SDK, `duo-root` AVD. rea registered with Claude Code. | 6465587 |
| 2026-11-30 | P1 prior art | Q-010, Q-011, Q-012 | Sweep of 4 lanes with verification: 30 sources registered, `findings/prior-art.md` written, 16 hypotheses, 9 notification types and 6 asks entered as `published`. | 588ef67 |
| 2026-11-30 | P1 gate | Q-010 | Audit of 65 claims: 41 upheld, 9 real fixes applied. Gate passed with gaps. | 5599c37 |
| 2026-11-30 | Simulator v0 | Q-054 | `src/nrea/sim` built test-first (93 tests in the suite): engine, lifecycle states, transcript renderer, `nrea sim`. Rules v0 from public statements, six scenarios, six generated transcripts, and `nrea validate` now checks the rules. | feat(sim): simulator v0 |
