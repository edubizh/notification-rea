# STATUS

This is the live board. The chief engineer updates it at the end of every slice (`/handoff`). Keep each section short. History goes in the session log.

## Now / Next

- **Phase:** P1 and P2 have passed their gates, both with gaps. P0 has its toolchain, a working emulator and, since 2026-12-01, the APK: verified, installed, and started once (Q-002, Q-003). A first received notification remains. P3 batch 1 is done (manifest, channels, push pipeline, local scheduling: Q-030 to Q-033 answered), and batch 2 is next. P5 has a simulator with sourced timing, a generated lifecycle model, the public dataset's results, and a first account of what follows the stop. D1 to D10 all exist as version 0, except the Android and traffic notes of D5 and the clock-run part of D6, which wait on P3 and P4.
- **Plan (ADR 0004):** the chief completes the project end to end. P5 is a simulation track. There is no diary, no login by Eli and no waiting on calendar time.
- **Next slices:**
  1. **P3, batch 2 of the static sweep** (Q-034 to Q-037). Run `apk-topic-sweep` with `{apk: "<abs>/workspace/android/6.106.7-2508/apks/base.apk", version: "6.106.7 (2508)", topics: ["permission-flow", "copy", "flags-telemetry"]}`. That is 6 agents.
     - The jadx tree already exists at `workspace/android/6.106.7-2508/jadx`, and the workflow now tells every agent never to rebuild it.
     - Run it only with the Mac plugged in and the lid open.
     - Check these leads first: H-22 (re-asks to turn notifications back on) and H-23 (return probability).
     - Then fold the copy into the 65 types of `findings/android/README.md`, and check the batch-1 open questions Q-038 (streak alarm opt-in) and Q-039 (which icon when).
  2. **P4, onboarding on Android** (Q-040). From a fresh install (uninstall, then `adb install-multiple` the four verified files), walk onboarding twice with a screenshot at every ask: once accepting everything, once declining everything.
  3. **Other tracks, in this order:**
     - **Rules for what follows the stop** (Q-051, 2 of 3 slices spent; this is the last). The facts are in `findings/flows/decision-logic.md` section 3.1. Add to the simulator, test first: an `email` setting in every scenario's profile, a `weekday` condition, a weekly progress email (weekday and hour are placeholders, labeled inferred), and the reminder email with its stop. Then the lifecycle file stops saying "nothing fires" for the lapsed states.
     - **Audit the synthesis.** `claim-audit` on `findings/psychology.md` and `findings/playbook.md`, then on `findings/REPORT.md` and `findings/flows/decision-logic.md`. Two files per run. Check that every claim got three votes.
     - **iOS, second slice** (Q-060, 1 of 2 spent): fold in the web and iOS primer match (EV-0040, EV-0022) and the open reading of the capture's screen 26 (`A-IOS-OS-NOTIF-PERMISSION`), then answer Q-060.
     - **Real sends** (Q-055, not started): on the trial user's profile, a second walk that allows the permission would subscribe the browser and show the real dialog and the home message. A test inbox would need a project test account with an email address, which is a decision of its own (ADR 0004 allows the account).
  4. **P7.** `findings/psychology.md`, `findings/playbook.md` and `findings/REPORT.md` are version 0 (Q-072, Q-073 and Q-074, each 1 of 2 slices spent). Version 1 waits for the app and for the audit above. The report's counts and its unknowns table need a refresh whenever the catalogs or the evidence change.
- **Restart point.** rea's MCP tools are loaded when Claude Code starts from a shell that ran `source scripts/env.sh`, as in the second session. Chrome with CDP on the profile that holds the web trial user: `NREA_CHROME_PROFILE="$PWD/workspace/web/chrome-profile-onb1-20261130" scripts/chrome-cdp.sh`.

## Waiting on Eli

Only install prompts were meant to appear here (ADR 0004). One decision had to be added, because a safety check in the harness took it out of the chief's hands.

- [x] **The APK (Q-002).** Decided and done on 2026-12-01. Eli downloaded the Play split set of 6.106.7 (2508) from APKMirror (option 1), and its certificate check passed (EV-0062). The chief still never downloads the app from a mirror itself (`tasks/lessons.md`).
- (no install prompt pending) `scripts/bootstrap.sh traffic` (mitmproxy, frida-tools) will raise one when P4 starts.

## Blockers

- None. The APK blocker (Q-002) was cleared on 2026-12-01.

## Constraints to watch

- **Disk:** 11 GiB free on 2026-12-01. In use: the Android SDK and image (9.6 GB), the `duo-root` AVD with one snapshot (3.9 GB), the dataset file (1.3 GB), the APK bundle and its unpacked splits (about 360 MB, `workspace/android/6.106.7-2508/`), web scripts and a throwaway Chrome profile (185 MB, deletable: `workspace/web/chrome-profile-loggedout-20261130`). Still to fit: the jadx tree.
- **Power:** the Mac was on battery for both sessions (37% near the end of the second). The chief checks power and lid state before any long unattended run.

## Phase gates

| Phase | Gate |
|---|---|
| P0 | open (toolchain, emulator, parser and the verified APK done; a first received Duolingo notification remains: Q-043, Q-055) |
| P1 | PASSED-WITH-GAPS (2026-11-30). Audit: 65 claims, 41 upheld, 24 flagged, 9 real fixes applied. Gaps: the shareholder letters are unread (seed 5); EV-0004 has no saved transcript artifact; every iOS ask rests on Duolingo's own screenshots plus one third-party capture. |
| P2 | PASSED-WITH-GAPS (2026-11-30). Audit of `findings/web/README.md` and `findings/catalog/asks.yaml`: 47 claims, 20 upheld by all three skeptics, 6 flagged by one, 21 flagged by two or more. All 21 fixed: scopes narrowed to the one walk and to the loaded scripts, the click behavior, the primer's third condition (no username), the API paths, and the count of email switches (18, not 19). Gaps, all inside answered questions: the ALLOW path and the browser's real dialog; the home message and the streak nudge on screen; a received web push; the account's settings page and a write (these need a subscribed browser or a test account, Q-055); EV-0037's artifact lacks three values that are only in the analyst's notes. |
| P3 | open (batch 1 done: Q-030 to Q-033 answered, 49 facts each checked by a skeptic; batch 2 next) |
| P4 | open (the app is installed on `duo-root`) |
| P5 | open (simulator v0, lifecycle model and dataset done; clock run and server reconstruction remain) |
| P6 | open (version 0 written from public sources; Q-061 needs Android) |
| P7 | open (D3, D4, D7, D8 and D9 exist as version 0) |
| P8 | open |

## Handoff

Updated 2026-12-01, at the end of the third session. Nothing is running: no agent, no workflow, and the emulator is stopped.

**The third session, in short.**
- Eli supplied the APK.
- P0's APK work was done: verified, installed, and started once (`4f2d884`).
- P3 batch 1 was done (`af7b112`). Its findings are in `findings/android/README.md`, and every fact the skeptics corrected is in EV-0080.

**What the next session needs:**
- **Batch 2:** STATUS → Now / Next, item 1.
- **Disk** is about 5 GiB free, because macOS swap grew to 7 GB while the jadx tree was built. A restart of the Mac gives it back.
- **Memory:** don't run the jadx CLI while rea's JADX worker is busy. Each can take most of the 16 GB.
- **Leads for the user's question** of every chain that tries to bring a user back:
  - the lapse-and-return push types (`reactivation`, `resurrection`, `continuous_resurrection`, `comeback_boost`, `friends_resurrection`)
  - the follow-up re-sends
  - the streak alarm
  - the icons

  The copy topic tells what each one says.
- **`findings/REPORT.md`** still describes version 0, before Android: 20 types, and no Android findings. Refresh it after batch 2.

Written 2026-11-30, at the end of the second session. The Chrome window on the trial user's profile was closed; the profile is on disk.

- **Read first:** `findings/REPORT.md` for the whole picture in one file, then `docs/adr/0004-simulation-and-test-accounts.md`, `findings/flows/decision-logic.md` (section 3.1 is new) and `findings/sim/README.md`.
- **The second session in one paragraph.** Eleven commits, from `5a271da` to this one. All of it without the APK: the web was read first-hand in three passes, sixteen more public sources were registered, the simulator's timing became sourced, D7, D8 and D9 were written, P2 passed its gate, and what follows the stop is no longer empty. The catalog went from 10 to 20 notification types and from 9 to 11 asks.
- **After the stop** (EV-0050, EV-0052, EV-0053): the push reminder ends on day 7, and the outreach moves to a weekly progress email, to campaigns at set times of the year, and to prompts that ask the user's friends. Reminder emails have their own stop after about a week, and in one log they came back. None of this is in the simulator yet. That is the next slice.
- **Leads about the Android app** from a third-party reading of its code (EV-0051): an icon that changes with the streak, a reminder posted again after an hour, a second streak saver at 23:50, repeated asks to turn notifications back on. They are hypotheses H-19 to H-23 in `findings/prior-art.md`, and the first things to check when the APK is here.
- **Trust the audit only with its votes.** See `tasks/lessons.md`. The fixed `claim-audit` numbers its claims and reports `NO-VOTES`.
- **What changed the model in the second session:**
  - The reminder delay is 23.5 hours, not 24 (EV-0042, EV-0043). With it an active user is reminded every day, half an hour before the usual time. The transcripts changed accordingly.
  - The streak saver's hour, 22:00, is published (EV-0042). That source is a podcast read in a third-party transcript; the quotes were checked against the saved text, not against the audio.
  - The settings of the one new web user we created: reminder time 17:00, smart scheduling on, push and email on, all 18 email switches on (EV-0047).
  - The web primer is the iOS primer redrawn. BLOCK on it leaves the browser permission untouched, and the main CONTINUE button requests the real dialog (EV-0040, EV-0041).
- **Web state.** The throwaway profile `workspace/web/chrome-profile-onb1-20261130` holds a trial user made by the onboarding walk: no account, primer declined, permission still `default`. A trial user cannot open the notification settings (EV-0048). Not exercised: ALLOW, the browser's real dialog, the home message, a lesson, a push subscription. Granting the permission for that trial user would subscribe the browser, and real web pushes could then be harvested (Q-055), as long as Chrome stays open.
- **Tools the web agents left:** a small CDP client under `workspace/web/tools/` (`cdp.mjs`, `capture-settings.mjs`). rea's scenario tool needs a fixed action list, so a walk that reads each screen before clicking used this client, and rea did the script export and the bundles.
- **A number to check before citing:** EV-0043's summary gives +1.6% DAU for a second version of the app-icon dot. A text search of the saved article did not find it. The +6% and the +5% were found.
- **The APK is in hand (2026-12-01).** Duolingo 6.106.7 (2508) is verified and installed on `duo-root`, and it was started once to its welcome screen and stopped (EV-0062, EV-0063). Where the files are:
  - the bundle: `workspace/android/6.106.7-2508/download/`
  - the four splits: `…/apks/`
  - the provenance record and `assetlinks.json`: beside them
  - the rea bundle: `workspace/rea-bundles/p0-apk-20261201.bundle.json`

  The emulator snapshot `p0-clean` is still the state before any app. For a fresh install, uninstall and install the four files again.
- **Toolchain:** project-local (`docs/03-environment.md`). Q-001 is answered. Real rea calls have worked for the browser, for the APK through JADX, and for adb. apktool and HAR analysis have passed only the readiness check (EV-0031, EV-0062). There is no `apksigner` on the Mac, so the install on `duo-root` is the signature check.
- **What the 2020 dataset added (EV-0033, `findings/flows/decision-logic.md`):** reminders repeat to the minute while a user is inactive; a run ends after six; the response falls from 17% to 3% within a run; 17:00 local is the dominant hour and the evening is nearly empty (H-17). The file is at `workspace/datasets/kdd2020/raw/`, with the analysis scripts next to it. The other five files were not read.
- **Web (EV-0034 to EV-0041, EV-0047 to EV-0049, `findings/web/README.md`):** Web Push is real and payload-driven. The exported scripts are under `workspace/web/scripts/` in three folders: `home-20261130`, `onboarding-20261130` and `settings-20261130`. A rea CLI quirk: repeat `--allowed-origins` once per origin; a comma-separated or JSON list fails.
- **Simulator:** to change behavior, edit `findings/sim/rules.yaml`, run `uv run nrea sim run --all --write` and `uv run nrea sim lifecycle --write`, then `make check`. A rule is `published` when a source says the product does this; a value the source leaves open becomes a `$parameter` with its own label.
- **Emulator:** `scripts/emulator.sh clock +<n>[h|d]` now sets the clock by Unix time and was verified. `cmd notification post` needs the whole device command quoted and fails silently while adb is root (`docs/02-rea-playbook.md` section 5).
- **Open threads from P1:** the stop rule is a parameter (7, with 5 as the alternative); a paywalled day-by-day email log (uxdesign.cc) would bear on Q-052; the shareholder letters are unread; the official transcript of EV-0042 was not reachable.
- **Workflow size:** `claim-audit` on three files ran 12 skeptics, over the limit of 10. Pass at most two files per run.

## Session log

| Date | Slice | Questions | Outcome | Commit |
|---|---|---|---|---|
| 2026-11-30 | Repo setup | — | Engineering scaffold, docs, agents, workflows, tooling, CI | (initial) |
| 2026-11-30 | Plan change | Q-042, Q-050…Q-055 | ADR 0004: simulation replaces the phone diary and the chief completes everything. Mission, plan, P5 questions, protocol and scope rewritten. | 9b51375 |
| 2026-11-30 | P0 toolchain | Q-001 | Project-local toolchain installed without touching Homebrew's Node: Node 24.23.0, rea 7.0.0, JDK 21, jadx, apktool, Android SDK, `duo-root` AVD. rea registered with Claude Code. | 6465587 |
| 2026-11-30 | P1 prior art | Q-010, Q-011, Q-012 | Sweep of 4 lanes with verification: 30 sources registered, `findings/prior-art.md` written, 16 hypotheses, 9 notification types and 6 asks entered as `published`. | 588ef67 |
| 2026-11-30 | P1 gate | Q-010 | Audit of 65 claims: 41 upheld, 9 real fixes applied. Gate passed with gaps. | 5599c37 |
| 2026-11-30 | Simulator v0 | Q-054 | `src/nrea/sim` built test-first: engine, lifecycle states, transcript renderer, `nrea sim`. Rules v0 from public statements, six scenarios, six generated transcripts, and `nrea validate` now checks the rules. | 9fb7421 |
| 2026-11-30 | iOS v0, APK blocker | Q-060, Q-002 | `findings/ios/README.md` from public sources. The mirror download of the APK was refused by the harness; the decision went back to Eli. | ee68a19 |
| 2026-11-30 | Lifecycle model | Q-054 | `nrea sim lifecycle` generates `findings/flows/lifecycle.md` (D3 v0) from the rules and scenarios. | cb56fc0 |
| 2026-11-30 | Emulator and parser | Q-003, Q-004 | `duo-root` boots and has Play services. The parser reads its real dump and gained three refinements. The clock helper's timezone bug and the poller were fixed and verified. | cd1c69d |
| 2026-11-30 | Dataset and web | Q-053, Q-020, Q-023 | The 2020 dataset mined (EV-0033) into `findings/flows/decision-logic.md` (D4 v0). Web Push confirmed, with `findings/web/README.md` v0, one web notification type and three web asks. | 1c6a9d7 |
| 2026-11-30 | Fixed reminder time | Q-054 | The simulator has two reminder paths, chosen by a `smart_scheduling` switch in every scenario's profile: 24 hours after the last session, or the default time, 17:00 (inferred). New scenario `fixed-time`, seven transcripts and the lifecycle file regenerated. The web agent's instructions now follow ADR 0004. | 5a271da |
| 2026-11-30 | Web onboarding walk | Q-022 | The notification primer was seen on screen: it is the screen after the daily goal, before any sign-up, with the iOS primer's sentence and a mock of Chrome's dialog. BLOCK moves on without touching the browser's permission; CONTINUE and ALLOW request the real dialog. Two web asks added (motivation, daily goal). EV-0039 to EV-0041. Four sources for Q-072 and a bibliography registered (EV-0042 to EV-0046), not written up yet. | 2783b3c |
| 2026-11-30 | Sourced timing into the rules | Q-051 | The reminder delay is 23.5 hours (EV-0042, EV-0043), the streak saver's 22:00 is now published (EV-0042), and the 17:00 default with smart scheduling on is confirmed from a new web user's settings (EV-0047). Transcripts regenerated: an active user is now reminded every day, half an hour before the usual time. `findings/prior-art.md` extended with EV-0042 to EV-0045 and H-18 (the app-icon badge). | 32199da |
| 2026-11-30 | Web settings and nudges | Q-021, Q-022 | A new web user's notification fields and defaults (17:00, smart scheduling on, every email switch on), the settings page from the code, and the fact that a user without an account cannot open it. The home message is eligible from the first load; the session-end streak nudge has three titles and three tips. Both questions answered. Seven notification types added: 17 types, 11 asks. EV-0047 to EV-0049. | 77e4af1 |
| 2026-11-30 | Psychology and playbook v0 | Q-072, Q-073 | `findings/psychology.md`: the design in ten sentences, thirteen levers each with mechanism, use, Duolingo's stated reason, our reading and the known effect, a lifecycle table, and where the design holds back and where it presses. `findings/playbook.md`: seventeen principles with their limits, and four practices not to copy without a decision. Reasons are `published` only where Duolingo states them (EV-0042 to EV-0045); mechanism lines cite the checked bibliography (EV-0046). | ec42d3b |
| 2026-11-30 | Report v0 | Q-074 | `findings/REPORT.md`: what version 0 covers and does not, a ten-point summary, the daily loop as a diagram, what is sent, the asks, who decides, the reasons, thirteen unknowns each with its question, and the state of D1 to D10. Q-074 registered for the report. The P2 audit and two research agents (Q-051, Q-052) were started. | cf6ff09 |
| 2026-11-30 | Tooling fix; web asks in the simulator | Q-051, Q-070 | `nrea evidence add` now refuses an entry that breaks the schema (an agent's 176-character title had made every citation look unknown). The three web onboarding asks and the browser dialog are rules, with a `new-user-web` scenario: eight transcripts. Twelve sources registered for Q-051 and Q-052 (EV-0050 to EV-0061). | 1879b0e, 9d91eb4 |
| 2026-11-30 | P2 gate | Q-020 to Q-023 | `claim-audit` on the web notes and the ask catalog. Its own summary said every claim was upheld, with empty vote lists: the extractors had reused ids, so no verdict matched a claim. Read from the run's journal, the verdicts flagged 21 of 47 claims. All fixed, in the two files and wherever the same statement was repeated (psychology, playbook, report, questions, EV-0047's summary). The workflow now numbers the claims and reports an unjudged claim as such. Gate: PASSED-WITH-GAPS. | 7c62b77 |
| 2026-11-30 | After the stop, and email | Q-051, Q-052 | What public sources say a lapsed user receives, by days since the last lesson (`findings/flows/decision-logic.md` section 3.1): the stop covers the push reminder only (seven days, restated in 2025), then a weekly progress email, seasonal campaigns and prompts to the user's friends. Reminder emails with their own stop, from two inbox records. Three notification types added (20 in all), hypotheses H-19 to H-25, Q-052 answered. Psychology, playbook and report brought in line. Not yet rules in the simulator. | ee2e097 |
| 2026-12-01 | P0: the APK | Q-001, Q-002, Q-003 | Eli downloaded the Play split set of 6.106.7 (2508) from APKMirror. Its certificate matches duolingo.com's `assetlinks.json`, Android verified and installed it on `duo-root`, and the app started to its welcome screen with no ask and no notification channels yet (EV-0062, EV-0063). First manifest leads: 216 activity aliases, and permissions for exact alarms, full-screen intents, the calendar and launcher badges. The stale mirror route is out of the plan and the environment docs. | 4f2d884 |
| 2026-12-01 | P3, batch 1 | Q-030 to Q-033 | jadx tree built (764 MB). `apk-topic-sweep` ran on four topics: 8 Opus agents, each topic checked by a skeptic. 49 facts came back, and the skeptics corrected 22 of them in code (EV-0080; the chief spot-checked the key ones). The results:<br>- 65 push types, with what the phone drops and the server's silent re-post<br>- 13 channels, created late<br>- a one-hour re-send of unopened pushes and a 23:50 last streak saver<br>- a user-set streak alarm that rings like an alarm clock<br>- 212 home-screen icon variants<br>- a local practice reminder behind flags<br>Two new types in the catalog (22 in all), five updated, H-06 and H-19 to H-21 supported in code, Q-038 and Q-039 added. EV-0064 to EV-0080. | af7b112 |
