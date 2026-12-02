# STATUS

This is the live board. The chief engineer updates it at the end of every slice (`/handoff`). Keep each section short. History goes in the session log.

## Now / Next

- **Phase:** P1, P2 and P3 have passed their gates, all with gaps. P0 has its toolchain, a working emulator and, since 2026-12-01, the APK: verified, installed, and started once (Q-002, Q-003). A first received notification remains. The P3 static sweep is done: Q-030 to Q-039 are answered from the code, in two batches. Batch 2 covered the asks and re-asks, the copy, flags and telemetry, the streak alarm's opt-in, the icon, and the values the server computes per user. The P3 gate audit had three skeptics judge each of 50 claims. They flagged 37, and all 37 were fixed (EV-0110). P5 has a simulator with sourced timing, a generated lifecycle model, the public dataset's results, and a first account of what follows the stop. Since Q-056's first slice the simulator also replays the Android rules read in the code, checked by property tests over generated users. Its second slice added the combination matrix: six timelines replayed for all 114,688 possible combinations of settings, phone, experiment arms and per-user values, grouped exactly by transcript (`findings/longitudinal/matrix.md`). Its third slice read the matrix chain by chain and answered Q-056 as inferred (`findings/longitudinal/README.md`; D4 version 1 in `findings/flows/decision-logic.md` section 5). Q-057 added streak freezes. The simulator keeps the freezes a user holds, gives the free freeze at app open in each arm, and shows the frozen icon and a freeze-used push. The matrix now has 18 dimensions; the reading is in "What streak freezes change" in `findings/longitudinal/README.md`. D1 to D10 all exist as version 0. D5's Android part is now version 1, from the code. The traffic notes of D5 and the clock-run part of D6 wait on P4. P4 started on 2026-12-02: the Android sign-up was walked twice on `duo-root`, once saying no and once saying yes (Q-040, slice 1 of 2), and the experiment arms of both installs were read (Q-044, answered). The asks the walks met are in `findings/catalog/asks.yaml` (24 asks) and in "The sign-up on a device" in `findings/android/README.md`. Q-043's first slice built and tested the rig that will record a real push (a watcher with a battery guard, and observe-only Frida hooks that survive a process restart), and read the yes install nine hours after its sign-up: nothing had come (EV-0120). No push has been received yet. Since 12:34 local on 2026-12-02 the rig is running in the twelfth session, on AC power: the yes install is online on the real clock, and the first send the simulator expects is at 17:00 (Q-043 slice 2, Q-055 slice 1). While it waits, the report reached version 1 (Q-074): Android from the code, the two walks, the chains as a map, and the matrix; `claim-audit` judged 25 of its claims and 16 were corrected.
- **Plan (ADR 0004):** the chief completes the project end to end. P5 is a simulation track. There is no diary, no login by Eli and no waiting on calendar time.
- **Focus: mobile first** (Eli's call, 2026-12-01). The main work is the timing on Android across its many combinations: permission, experiment arm, phone maker, streak state, time of day, days away, and the values the server computes per user. Web and iOS stay at version 0 until a short finish at the end. Nothing in the Definition of Done is dropped.
- **Next slices:**
  1. **On the emulator, in this order** (the order matters, because one emulator holds one install):
     - **Harvest first** (Q-043 slice 2 of 2, with Q-055): **running since 2026-12-02 12:34 local** in the twelfth session, into `workspace/android/6.106.7-2508/q043-harvest-20261202b/` (see Handoff). If that session has ended, the rig ended with it: start it again as follows. It needs the Mac on AC power with the lid open. Boot `duo-root`, which holds the yes install (notifications allowed, widget added, a 1-day streak from 2026-12-02 about 03:07 local, no account), and start the rig with the six commands in `docs/03-environment.md` ("The harvest rig"). Leave it online on the real clock through 17:00, about 02:37 and, on a day without a lesson, 22:00. When the watcher ends with code 0: read the payload in `frida-events.jsonl`, the channel and the posted notification, take a screenshot of the shade, tap once and read the intent it opens. One received push closes the P0 gate. Do not open the app or do a lesson before the first push has come.
     - **Then the clock-run pilot** (Q-042, then Q-050), offline from a snapshot of that same install: the icon alarms that both walks armed (00:00:30, and 1, 3 and 7 days after the first launch), the widget, and whether the phone ever schedules a practice reminder of its own. Right after the sign-up it had not (EV-0117). For the re-asks, load the snapshot `q040-decline`: the control arm allows a "Turn on reminders" ask 3 days after the primer.
     - **Then Q-040's second slice,** which uninstalls: accept the primer and say no on Android's own dialog (once, then twice for the denial for good); the primer's `notification_re_opt_in` variant; a yes on the second ask at the first lesson's end (the dialog or the settings page?). And the simulator's rule for that second ask, with its tests and the matrix.
     - Disk decides how many snapshots fit (Constraints). The clock-run pilot needs a snapshot of the yes install, about 2 GiB. On 2026-12-02 at 12:43 there were 3.4 GiB free (macOS had freed space by itself since the morning's 1.1), so one snapshot fits now. Check again before saving it.
  2. **The report** (Q-074): version 1 is done (2026-12-02, `370cb5b`). Its counts, its unknowns table and section 3's timeline need a refresh after the first received push and after the clock run; that last refresh is the third slice (re-budgeted from 2 to 3: the report had to be rewritten once for Android before the device results exist, and must be brought up to date once more when they do).
  3. **Later, each short:**
     - **Who sends the streak saver:** done on 2026-12-02 (`370cb5b`): `R-STREAK-SAVER` is `decided_by: server`. The two stop-notice rules stay `unknown`; the lead is the push kind `passive_aggressive` (EV-0121, `findings/flows/decision-logic.md` section 3). A received `passive_aggressive` push on about the seventh day away would settle it (Q-055).
     - **The undecompiled timing code** (Q-045, new, budget 1): read as smali the one-hour follow-up workers, the free-freeze arm dispatch (`yp7.c`, which also says whether the model arms wait 7 days and whether a gift needs a streak) and the control-arm re-ask branch, to turn those simulator rules from inferred to confirmed. The clock run may settle the one-hour copy first.
     - **What follows the stop** (Q-051, 2 of 3 slices spent): the emails in `findings/flows/decision-logic.md` section 3.1, as rules (an `email` setting, a `weekday` condition, the weekly progress email with placeholder day and hour labeled inferred, the reminder email with its stop).
     - **Audit the synthesis:** `claim-audit` on `findings/psychology.md` and `findings/playbook.md`, then on `findings/REPORT.md` and `findings/flows/decision-logic.md`. Two files per run, three votes per claim.
     - **iOS, second slice** (Q-060, 1 of 2 spent): the web and iOS primer match (EV-0040, EV-0022) and the open reading of the capture's screen 26 (`A-IOS-OS-NOTIF-PERMISSION`).
     - **Real sends** (Q-055, not started): a walk that allows the web permission on the trial user's profile; a test inbox needs a project test account with an email address (ADR 0004 allows it).
     - **P7 version 1** of `findings/psychology.md`, `findings/playbook.md` and `findings/REPORT.md` (Q-072 to Q-074, each 1 of 2 slices spent), with the chains listed under Handoff.
- **Restart point.** rea's MCP tools are loaded when Claude Code starts from a shell that ran `source scripts/env.sh`, as in the second session. Chrome with CDP on the profile that holds the web trial user: `NREA_CHROME_PROFILE="$PWD/workspace/web/chrome-profile-onb1-20261130" scripts/chrome-cdp.sh`.

## Waiting on Eli

Only install prompts were meant to appear here (ADR 0004). One decision had to be added, because a safety check in the harness took it out of the chief's hands.

- [x] **The APK (Q-002).** Decided and done on 2026-12-01. Eli downloaded the Play split set of 6.106.7 (2508) from APKMirror (option 1), and its certificate check passed (EV-0062). The chief still never downloads the app from a mirror itself (`tasks/lessons.md`).
- (no install prompt pending) `scripts/bootstrap.sh traffic` ran on 2026-12-02: mitmproxy 12.3.1 and frida-tools 17.30.0 are installed.
- [x] **Power for the harvest (Q-043).** Done: on AC power with the lid open since before 12:32 on 2026-12-02, and the harvest is running. **Keep the Mac plugged in with the lid open** through 17:00, about 02:37 tonight and 22:00 tomorrow; on battery the watcher powers the emulator off at 25%.
- [ ] **Disk: 3.4 GiB free (2026-12-02, 12:43), no longer urgent.** In the morning it was 1.1 GiB, and macOS freed about 2 GiB by itself. One clock-run snapshot (about 2 GiB) fits now; a second would not. The harness refused the chief's delete of the emulator snapshot `p0-clean`, so freeing more is Eli's call. Any one of these gives room for a second snapshot:
  - the snapshot `p0-clean` (1.9 GiB, the emulator before any app; an uninstall gives the same state): with the emulator running, `adb emu avd snapshot delete p0-clean`
  - Eli's npm cache (3.3 GiB, `~/.npm/_cacache`, downloads again when needed): `npm cache clean --force`
  - the 2020 dataset file (1.3 GiB, `workspace/datasets/kdd2020/raw/`, already mined; EV-0033's artifact is the analysis result, which stays)

## Blockers

- None. The APK blocker (Q-002) was cleared on 2026-12-01.

## Constraints to watch

- **Disk: 3.4 GiB free on 2026-12-02 at 12:43** (2.9 at 12:33, 1.1 at the end of the eleventh session; nothing of ours was deleted, so the space is macOS's own to give and take back). The harvest watcher now powers the emulator off cleanly under 400 MB free. Earlier: 1.1 GiB free at the end of the eleventh session (2026-12-02). The traffic tools took about 330 MB (uv tools 222 MB, frida-server 85 MB) and the emulator's own files grew again. No snapshot fits (Waiting on Eli). Before that: 2.4 GiB free at the end of the tenth session. The snapshot `q040-decline` took 2.0 GiB and the emulator's own data grew by about 1 GiB. There is no room for another snapshot until something goes: `p0-clean` (1.9 GiB, the state before any app), the throwaway Chrome profile (185 MB) or the dataset file (1.3 GB, already mined). Before that: 6.0 GiB free at the end of the fifth session (2026-12-01), with the jadx tree (764 MB) and eleven P3 bundles (about 50 MB) in place. In use: the Android SDK and image (9.6 GB), the `duo-root` AVD with one snapshot (3.9 GB), the dataset file (1.3 GB), the APK bundle and its unpacked splits (about 360 MB, `workspace/android/6.106.7-2508/`), web scripts and a throwaway Chrome profile (185 MB, deletable: `workspace/web/chrome-profile-loggedout-20261130`). Still to fit: the jadx tree.
- **Power:** the Mac is often on battery (37% near the end of the second session; the fifth started at 93%, and the audit waited until it was plugged in; the eleventh ran at 60% and falling, and with the emulator up it lost 6% in twelve minutes). The chief checks power and lid state before any long unattended run.

## Phase gates

| Phase | Gate |
|---|---|
| P0 | open (toolchain, emulator, parser and the verified APK done; a first received Duolingo notification remains: Q-043, Q-055) |
| P1 | PASSED-WITH-GAPS (2026-11-30). Audit: 65 claims, 41 upheld, 24 flagged, 9 real fixes applied. Gaps: the shareholder letters are unread (seed 5); EV-0004 has no saved transcript artifact; every iOS ask rests on Duolingo's own screenshots plus one third-party capture. |
| P2 | PASSED-WITH-GAPS (2026-11-30). Audit of `findings/web/README.md` and `findings/catalog/asks.yaml`: 47 claims, 20 upheld by all three skeptics, 6 flagged by one, 21 flagged by two or more. All 21 fixed: scopes narrowed to the one walk and to the loaded scripts, the click behavior, the primer's third condition (no username), the API paths, and the count of email switches (18, not 19). Gaps, all inside answered questions: the ALLOW path and the browser's real dialog; the home message and the streak nudge on screen; a received web push; the account's settings page and a write (these need a subscribed browser or a test account, Q-055); EV-0037's artifact lacks three values that are only in the analyst's notes. |
| P3 | PASSED-WITH-GAPS (2026-12-01). Audit of `findings/android/README.md` and `copy-templates.md`: 50 claims, each with three votes, 13 upheld, 29 to fix and 8 to review. All 37 applied, in the two files and wherever the same statement was repeated (catalogs, questions, prior-art, lessons, STATUS). The main fixes: the one-hour re-send is probable for 15 types, not shown for every push; the streak alarm has no sound and vibrates; a swipe-away is logged; re-ask caps are 9 or 13 with the exception; and two of the four hook headlines are loss-framed, not three (EV-0110). Gaps: the timing methods that did not decompile (Q-045); the one-hour copy at work (Q-050); what a device shows: the button pair, the picker range, downloaded words and the arms (Q-040, Q-044); the catalog entries were corrected but not audited on their own (Q-080). |
| P4 | open (the sign-up walked twice and the arms read: Q-040 slice 1, Q-044; the rig for a received push built and tested: Q-043 slice 1; traffic, the clock-run pilot and the received push itself remain: Q-041 to Q-043) |
| P5 | open (simulator v0, lifecycle model and dataset done; clock run and server reconstruction remain) |
| P6 | open (version 0 written from public sources; Q-061 needs Android) |
| P7 | open (D3, D4, D7, D8 and D9 exist as version 0) |
| P8 | open |

## Handoff

Updated 2026-12-02, about 12:55 local, in the twelfth session, **mid-slice: the harvest is running.**

**What is running, and where.** Three background tasks of the twelfth session, started at 12:34 local, plus the emulator `duo-root` (emulator-5554, online, real clock) and frida-server on it:
- `scripts/frida/observe-spawn.py` → `workspace/android/6.106.7-2508/q043-harvest-20261202b/frida-events.jsonl`
- `scripts/notif-poller.sh emulator-5554 300` → `workspace/notif-dumps/emulator-5554/`
- `scripts/harvest-watch.sh … q043-harvest-20261202b/watch 36`: ends with code 0 at the app's first notification, 2 after 36 hours, 3 on low battery, 4 if adb loses the device, 5 under 400 MB of free disk (new, tested without a device).

They die with the session. If it has ended: check `adb devices`. If the emulator is still up, power it off cleanly (`adb shell reboot -p`), then `/kickoff Q-043` and start the rig again in a new folder (`…20261202c` or by date), noting the hours it was offline.

**The state at the start of this watch** (not yet registered as evidence; register it with the harvest's result): booted at 12:34:05; one alarm, `UNEXTENDED_STREAK_APP_ICON_UPDATE` at 00:00:30 on 2026-12-03 (the third value in three settings: 00:16:30, 00:43:30, 00:00:30, which fits a minute drawn anew each time); five WorkManager jobs; no channel; nothing posted. Read twice, at 12:34:58 and about 12:45 (`q043-harvest-20261202b/state/`).

**When the watcher ends with code 0** (unchanged from the eleventh session's notes below): the payload from `frida-events.jsonl`, the channel, the posted record, a screenshot of the shade, one tap, the intent from logcat. Then register the evidence, write "A received push" in `findings/android/README.md`, compare with the simulator's first event in `findings/longitudinal/README.md`, answer Q-043, and refresh the report's "Not observed at all" lines.

**If nothing comes** by 17:30 today, by 03:00 tonight and by 22:30 tomorrow: that is a finding for Q-055 (a user without an account, 1-day streak, notifications allowed, online: no push in N hours). Write it with the exact hours online, answer Q-043 as "not observed, the rig stands" or park it, and go to the clock-run pilot.

**The twelfth session so far, in short.**
- The report is version 1 (`findings/REPORT.md`, `370cb5b`). New in it: a map of the chains (section 2), the busiest missed day as a timeline (section 3), the 65 kinds by group, the Android sign-up, who decides, and what the matrix shows. `claim-audit` drew 25 claims, mostly from the summary: 5 upheld by all three skeptics, 16 corrected, 4 reviewed; all applied. The raw result is `workspace/audits/report-v1-claim-audit-20261202.json`.
- What the audit corrected, as a pattern for P7 version 1: a summary line dropped the qualifier of its source ("on timelines with a missed day"); "right after" where one screen sits between; one walk written as the rule; "published" on a number that is our own computation from Duolingo's dataset; "554 assignments" where 187 and 189 entries were eligible and 10 and 12 treated; the swipe-away event labeled confirmed though it rests on a fallback decompile.
- A new lead (EV-0121): the push kind `passive_aggressive` is a second practice reminder to the app (a set of two kinds with `practice`; a tap starts a practice session; one of the 15 re-send kinds), and the stop notice's words are not in the app's strings. So the stop notice is probably a server push of that kind. Inferred from a name.
- `psychology.md` and `playbook.md` still lack the Android chains. The report says so in sections 8 and 9, and section 8 lists six readings to carry over.

**Next command:** stay in this session while the rig runs. After `/clear` in the same session the background tasks keep running: `/kickoff Q-043` and read this section first. In a new session: `source scripts/env.sh`, then `/kickoff Q-043`.

Updated 2026-12-02, about 12:25 local, at the end of the eleventh session's slice. The emulator is powered off (cleanly; the yes install is on its disk, untouched: no app open, no lesson, no settings change). One background task may still run in that session: a waiter that ends when the Mac is on AC power. It dies with the session.

**The eleventh session, in short.** Q-043, slice 1 of 2. The Mac was on battery, and the first send was five hours off, so no push was caught. What landed: the rig, tested, and one observation of the yes install nine hours after its sign-up (EV-0120).

**What the next session needs:**
- **Next command:** `/kickoff Q-043` once the Mac is on AC power with the lid open; it needs rea's shell (`source scripts/env.sh`) for adb and the emulator. On battery, take `/kickoff Q-074` (the report) instead.
- **Starting the rig** is six commands, in `docs/03-environment.md` ("The harvest rig"). frida-server was pushed to `/data/local/tmp` and should still be there after a boot; it has to be started again each time, and pushed again only if `adb shell ls /data/local/tmp/frida-server` fails. Write to a new folder beside `workspace/android/6.106.7-2508/q043-harvest-20261202/`, which holds this session's state files, `observation.md` and the first `frida-events.jsonl`.
- **What to expect, and when.** The simulator has the first reminder at 17:00 (the stored default) or 23.5 hours after the lesson (about 02:37 on 2026-12-03), and a streak saver at 22:00 on 2026-12-03 if no lesson is done that day. Whether a user without an account gets any push is itself open. The phone drops a `practice` push meant for another day and a `streak_saver` before 20:00, so the emulator has to be online at the send. If the 17:00 and 02:37 windows of the first day were missed, say so in the findings: the first push seen will then not be the first one sent.
- **When the watcher ends with code 0:** the payload is in `frida-events.jsonl` (`fcm-broadcast` and `fcm-message` lines, then `channel` and `notify`). Check its keys against the list in `findings/android/README.md` ("Push pipeline"). Then a screenshot of the shade (a test notification from the shell, "nrea rig test", may still be there), one tap, and the intent from logcat (`ActivityTaskManager: START`). The watcher ends at the first notification and would end at once if started again while it is still up; for later pushes read the poller's dumps and the Frida log.
- **What this boot showed** (EV-0120), for Q-042 and the clock run:
  - After a power-off and boot the install had one alarm where it had seven: only `UNEXTENDED_STREAK_APP_ICON_UPDATE` was set again, at another minute (00:43:30 against 00:16:30). The five `UNHINGED_APP_ICON_UPDATE` alarms and the widget's alarm were not. So a clock run goes from a snapshot, never across a restart, and the minute after midnight looks drawn anew each time it is set.
  - Android starts the app at boot for the widget, so the process is alive without any app open.
  - A new process first hands its WorkManager work back to JobScheduler. The Frida `job` hook shows each one with its delay.
- **Gotchas:**
  - Frida 17 gives API-loaded scripts no `Java` object; the runner bundles the bridge (`docs/02-rea-playbook.md` section 6). rea's own Frida tools were not tried: they attach by pid, which misses a push that wakes a new process.
  - Read alarms only after `BOOT_COMPLETED` has finished (`tasks/lessons.md`).
  - `am kill` to test a fresh process; never `am force-stop`.
  - The watcher's battery guard and deadline were not exercised, only its notification path.

Updated 2026-12-02, at the end of the tenth session. Nothing is running: no agent, no workflow, and the emulator is stopped (shut down cleanly; the yes install is on its disk).

**The tenth session, in short.** Q-040's first slice and Q-044 landed. Two Opus device agents walked the Android sign-up on fresh installs of 6.106.7, one after the other: no to every ask (EV-0112 to EV-0114), then yes to every ask but the account (EV-0116 to EV-0118). The chief checked the key screenshots and the live device, read the code behind a screen the static sweep had missed (EV-0115), and read both installs' arms by name (EV-0119).

**What the next session needs:**
- **Next command:** `/kickoff Q-043`, the harvest. It needs rea and the emulator: start Claude Code from a shell that ran `source scripts/env.sh`, and check power and lid first.
- **What the walks found,** for the report (Q-074) and P7:
  - The primer is the 12th screen, about two minutes in, two screens after "I'M COMMITTED" on the daily goal (corrected by the report's audit: "That's 25 words in your first week!" sits between), before the first lesson and before any account.
  - It has one way to say no: the grey "Don't allow" on the imitation card. There was no "MAYBE LATER" on either install. A no leaves Android's own dialog unused; a yes brings it within a second.
  - A user who said no is asked again five minutes later, at the end of the first lesson: "Protect your 1 day streak with daily reminders!" (`NativeNotificationOptIn`, tied to the onboarding lesson, no experiment at its call site).
  - The widget is asked for right after the primer, with no "no" on the app's own screen, and again after the lesson if it was cancelled. The streak start and the streak goal have no "no" either.
  - No reminder time is asked for. The new user's stored settings are 17:00 with smart scheduling on, push and email on, as on the web.
  - After a yes: no channel yet, nothing posted, and no alarm or job for a reminder. Both walks armed the icon alarms.
- **Arms (Q-044):** both installs are control and not eligible for the contextual re-asks, the streak alarm and the targeted one-hour copy. So these installs sit at the quiet end of the matrix, and the clock run may not show the one-hour copy on them. `notif_port_android_remove_resend_to_backend_v2` (backend, backend_targeted) is a lead that the re-send is moving to the server.
- **The device:**
  - `duo-root` now holds the yes install. Its first launch was 02:57:44 local and its lesson ended about 03:07.
  - The snapshot `q040-decline` holds the no install at about 02:55 local, online, real clock. Loading it brings back an old clock: let the time sync before anything else, and never advance the clock online.
  - Both runs' raw material: `workspace/android/6.106.7-2508/q040-runB-decline-20261202/` and `q040-runA-accept-20261202/` (`observation.md`, `screens/`, `ui/`, `state/`, and `appdata/`, which holds the trial users' tokens: never print it). The arms of both: `q044-arms-both-installs-20261202.md` beside them.
- **Gotchas for device agents:**
  - Start the app with an `am start` launcher intent; `monkey` did not start it.
  - One decided tap per call. A scripted loop of taps is refused by the permission system.
  - `uiautomator dump` gives text, clickable and bounds cheaply; on an animated screen it can fail or return a stale dump, so check against a screenshot.
  - The agents' budgets held: 97 and 112 tool calls, about 15 minutes each.
  - WorkManager's database is in `no_backup/`; pull it to name the workers behind the job ids.
- **Not in the simulator yet:** the second ask at the first lesson's end, and whether it counts toward the control arm's two asks (the no install stored `notification_session_end_num_shows` = 1). Listed in `findings/sim/README.md`.

Updated 2026-12-02, at the end of the ninth session. Nothing is running: no agent, no workflow, and the emulator is stopped.

**The ninth session, in short.** Q-057 landed in one slice and is answered as inferred. The simulator keeps the streak freezes a user holds. A freeze covers a missed day while the streak is alive, and every rule that reads the streak runs through that day. Four rules give the free freeze at app open, one per arm. The frozen icon comes at 12:00 on the day after a covered day, and a freeze-used push on that day. The matrix gained four dimensions: 6,881,280 combinations that can exist. Four code facts were read and registered as EV-0111.

**What the next session needs:**
- **Next command:** `/kickoff Q-040`, the emulator slice. It needs rea: start Claude Code from a shell that ran `source scripts/env.sh`, and check power and lid before any clock run.
- **What freezes did to the outputs.** The default of two freezes at install (`streak_freezes`, inferred from EV-0042) changed every transcript with a missed day. Lapses now get the streak saver, its copies and the alarm for up to three nights. The freeze-used push sits at 00:00, which is a placeholder (`freeze_used_time`), not a finding. The Q-056 reading still holds exactly for a user without freezes; this was checked on that slice of the new matrix.
- **The pivot is H-14:** whether a freeze the user holds keeps the streak saver back. If it does, freezes take savers away instead of adding them. The phone's side is the follow-up worker's skip "on stale freeze data" (EV-0080). The server's side needs real sends (Q-055).
- **For the emulator:** freezes live on the server, so an offline clock run cannot make a frozen day, and the frozen icon cannot show offline.
- **Gotchas:**
  - Rule order now comes from `RuleSet.needs(rule)`, not `rule.needs`. A rule or channel that reads the streak or the count waits for every rule that `gives: streak_freeze`. A giver sees only the givers above it in the file.
  - The engine reads `streak_freezes` only when a missed day needs it, so the matrix branches on it only there.
  - `nrea sim matrix --write` went from 1 s to 58 s with the new dimensions, then to 7 s after a fix in `transcripts()`. It now intersects only on the dimensions a rule tells apart, and merges after each rule. A script showed that the old and new grouping give the same combinations on all six timelines. `make check` takes about 60 s.

Updated 2026-12-02, at the end of the eighth session.

**The eighth session, in short.** Q-056 slice 3 landed in `53f5bed`, and Q-056 is answered as inferred. The reading of the matrix is in `findings/longitudinal/README.md` ("What the combination matrix shows"). The Android decision table is section 5 of `findings/flows/decision-logic.md`, now version 1 of D4. Every number was checked again with plain runs of single combinations, outside the grouping code, including the split of 392 into 8 transcripts with notifications off and 384 with them on.

**What the next session needs:**
- **Next command:** `/kickoff Q-057`. It needs no rea. The seventh session's gotchas below still apply: change the rules, the matrix or a timeline, then `uv run nrea sim matrix --write`.
- **What the reading found,** for the report (Q-074) and P7:
  - The permission gates everything. With it off, only the re-asks and the icon remain, and once the streak is lost, nothing.
  - The server's two daily pushes are the floor. The phone's layer brings two to four times as many, and up to seven on a missed day, against the two a day that Duolingo describes (EV-0042).
  - Smart scheduling decides who is reminded daily (12 against 1 in 14 days for the morning learner), and how often the one-hour copy fires (22 against 50 in 61 days).
  - The streak alarm's time against the learner's hour decides whether it goes off daily or on missed days only.
- **The reading's biggest caveat,** for the clock run (Q-050): with smart scheduling off, the phone's own reminder lands at the same minute as the server's on every day it fires. If it is a stand-in and not an extra, the busiest combinations lose up to 50 notifications. The matrix also treats every arm and flag as independent (Q-044).
- **For Q-057:** the free freeze's arms and its threshold of 0.5 on the return probability are in EV-0108. A freeze changes the streak, so the streak saver, the alarm and the icon, which read the streak, may all move.

Updated 2026-12-02, at the end of the seventh session.

**The seventh session, in short.** Q-056 slice 2 landed in `7668e71`: the combination matrix. `findings/sim/matrix.yaml` holds 14 dimensions, the one combination that cannot exist, and six timelines taken from the scenarios. `uv run nrea sim matrix --write` writes `findings/longitudinal/matrix.md` in about a second. The counts are exact. Tests hold them to plain runs of every combination on small matrices. A property holds them to plain runs of random combinations on random timelines, and it caught both bugs planted to test it. A one-off run of all 114,688 combinations on two timelines gave the same groups.

**What the next session needs:**
- **Next command:** `/kickoff Q-056` for slice 3, the reading. It needs no rea.
- **Slice 3, concretely:** read `findings/longitudinal/matrix.md`. Write the reading chain by chain (`tasks/lessons.md`) into `findings/longitudinal/README.md` and `findings/flows/decision-logic.md`: the daily reminder, the streak saver and its copies, the streak alarm, the phone's own reminder, the icon and the re-asks. For each, say which dimensions change it and what they add. Then answer Q-056 as `inferred`. It is simulated from rules whose labels run from confirmed to inferred, so cite the rules' EV ids, never the matrix as evidence.
- **What the matrix already shows.** These are leads; check each in the file before writing it:
  - 392 distinct transcripts on five timelines, and 104 for the steady learner. Once every rule fires somewhere, the switches set the count, not the timeline.
  - With notifications off a user is shown nothing on any timeline. At most: 15 for the steady learner (14 days), 45 for the late-evening learner (12 days), 37 and 35 for the two lapses (16 and 40 days), 49 for the return (30 days), and 169 for the evening learner over 61 days.
  - The 169 needs smart scheduling off. Then the server's reminder at 17:00, the phone's own at 17:00 and its one-hour copy at 18:00 each fire on 50 days, because the lesson comes at 19:00, after all three. With smart scheduling on, the reminder moves to 18:30 and its copy to 19:30, after the lesson, so the copy fires on 22 days, not 50.
  - The late-evening learner (lessons at 21:30) gets the most with smart scheduling off and the streak alarm at 20:00 or 21:00, the two times before the lesson.
  - The re-ask arm changes only the re-asks, and no dimension changes the icon (tests hold both).
- **Caveats for the reading:** the counts weigh every value equally, so they are not shares of users. They inherit the open parameters: `local_reminder_time` 17:00 (inferred), `reminder_time` 17:00, `streak_saver_time` 22:00, the caps of 8 and 12 (inferred) and the stop at 7 days.
- **Gotchas:**
  - Change `rules.yaml`, `matrix.yaml` or a timeline's scenario, then run `uv run nrea sim matrix --write`; `make check` fails until you do.
  - A profile key that a rule's condition reads must be a dimension, and each dimension must be read by a rule or be a setting (tests). The property tests draw from the same list.
  - `excluded` holds only combinations that cannot exist, each with evidence (`tasks/lessons.md`).
  - The matrix's profile cannot be listed. If the engine ever lists the profile, the matrix raises `TypeError`, by design.

Updated 2026-12-01, at the end of the sixth session.

**The sixth session, in short.** Q-056 slice 1 landed in `9a255f0`. The simulator replays 15 Android rules and 2 channel rules from the code, and Hypothesis checks seven properties over generated users and timelines. The tests were checked against two bugs planted in a scratch copy of the rules: a reminder without the permission check, and a ladder of 1-day gaps. Both were caught.

**Still useful from it:**
- **What the engine can express** (`findings/sim/README.md`): timing at the end of each lesson and as the app opens for it; `follows`, minutes or a clock time after another rule's events; `after_rule`, which waits for another rule; `limit`, a cap and growing gaps; `streak_max`; `last_lesson_within_hours`; lists and bounds in profile conditions; parameters marked `setting: true`, which a profile may state; and `channels:`.
- **Deferred to Q-057** (new, budget 1): streak freezes and the free freeze at app open. They need a freeze inventory that changes the streak itself. Until then the matrix has no free-freeze or return-probability dimension.
- **Not modeled yet on Android** (README):
  - which hooks apply to a user, so the caps of 8 and 12 are parameters labeled inferred
  - the friend-streak asks
  - the home message and the home banner
  - the icon's check after midnight, and the zero-streak icons
  - taps and swipes on a notification
  - a second offer of the streak alarm after a no
- **Gotchas:**
  - `nrea guard` refuses any fenced block over 40 lines, generated ones too. The lifecycle diagram now keeps one note line per state, and a test holds it there.
  - The reachability tests in `tests/test_sim_properties.py` list every Android rule by id. Add each new rule's id there.
  - Hypothesis keeps its example database in `.hypothesis/`, which is gitignored.
- **For the reading in slice 3:** an evening learner's icon changes at 12:00 and 18:00 on nearly every day before the lesson, whether or not notifications are on. `android-notifications-off` has 66 icon changes in 61 days.

Updated 2026-12-01, at the end of the fifth session. Nothing is running: no agent, no workflow, and the emulator is stopped.

**The fifth session, in short.**
- Eli set the focus to mobile first: the timing on Android across its combinations (Now / Next).
- The P3 gate passed with gaps: three skeptics per claim, 37 of 50 claims fixed (EV-0110).
- Hypothesis was added as a dev-only dependency for property tests. Temporal and ARTEX were weighed and dropped (below).
- Q-045 and Q-056 were registered.

**What the next session needs:**
- **Next command:** `/kickoff Q-056`. Start Claude Code from a shell that ran `source scripts/env.sh`. The simulator work itself needs no rea, but the emulator slice after it does.
- **The model changed at the gate.** Use these numbers in the rules, not the older ones in the session log:
  - the one-hour re-send is probable only for the 15 types of the targeted re-send, under `notif_android_targeted_local_resend`
  - the re-ask caps are 9 or 13 with the friend-streak exception
  - the local practice reminder re-arms 24 hours after it fires, inexactly, so it drifts
  - the streak alarm vibrates and has no sound
- **Raw material of the gate:** `workspace/android/6.106.7-2508/p3-gate-20261201/` holds the audit output and the chief's spot checks.

**The plan for Q-056** (budget 3 slices, test first) was carried out in slices 1 and 2 (`9a255f0`, `7668e71`). The free streak freeze moved to Q-057. Two tools were weighed for it and dropped. Temporal would add a server and limits without solving anything, because the simulator computes the moments directly. ARTEX is a penetration-testing system, outside the scope rules. Slice 3, the reading, is under the seventh session's handoff. Timings the server decides stay `inferred` in it, every event keeps its rule's label, and the clock runs (Next, item 2) then check the phone-side rows.

Updated 2026-12-01, at the end of the fourth session. Nothing is running: no agent, no workflow, and the emulator is stopped.

**The fourth session, in short.** P3 batch 2 answered Q-034 to Q-039 from the code (`e8765e6`). It took two workflow runs with 14 Opus agents. The skeptics upheld 38 of 81 facts and corrected 43. The corrections and the chief's spot checks are EV-0109.

**What the next session needs:**
- **Next command:** done in the fifth session (the P3 gate).
- **The saved workflow changed.** `apk-topic-sweep` now takes `notes` (leads per topic), `extra` (one-off topics) and at most 4 topics. After editing a saved workflow in a session, run it by `scriptPath`: by name it runs the version cached when the session started (`tasks/lessons.md`).
- **Raw material.**
  - Both runs' results: `workspace/android/6.106.7-2508/p3-batch2-20261201/workflow-results.json`
  - The agents' excerpts: `workspace/android/6.106.7-2508/excerpts-*`
  - The bundles: `workspace/rea-bundles/p3-*-20261201.bundle.json`
- **The chains that try to bring a user back.** Batch 2 added these, and none is in the psychology, the playbook or the report yet (Q-072 to Q-074):
  - the re-ask ladder: up to 8 or 12 asks while notifications stay off (9 or 13 with a friend-streak exception), 2, then 7, then 14 days apart, with four hooks taking turns, in two arms of one experiment (H-22)
  - the icon ladder: on a day without a lesson, the icon grows more alarmed at 12:00, 18:00 and 21:00 (H-19)
  - the streak alarm: offered only to users who already allow notifications; it asks for exact alarms and full-screen alerts
  - values the server computes for each user (H-23): a low 2-hour response rate makes practice reminders vibrate, and the return probability or a predicted 7-day lift decides a free streak freeze at app open
  - the copy: the server writes every push's words, and the app holds none of them (`findings/android/copy-templates.md`)
  - the local practice reminder stops after 6 days without XP, a phone-side twin of the server's 7-day stop (Q-050 will show whether it runs)
- **Open threads from batch 2:**
  - where the control arm's "Turn on reminders" screen sends the user
  - what triggers the home banner and the widget promotion for users with notifications off
  - eight of the notifications team's 13 experiments, not traced
  - `notif_expire_pushes_after_streak_extension`, which has no reader in the app, so the server probably applies it
- **Memory:** don't run the jadx CLI while rea's JADX worker is busy. Each can take most of the 16 GB.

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
| 2026-12-01 | P3, batch 2 | Q-034 to Q-039 | Two `apk-topic-sweep` runs with 14 Opus agents. The first went by name and ran a stale script, so a second run covered the icons and the leads. The skeptics upheld 38 of 81 facts and corrected 43 (EV-0109). The results:<br>- the onboarding primer and the system dialog<br>- the re-asks: up to 8 or 12 at 2, 7 and 14 days in two experiment arms (H-22 supported)<br>- the streak alarm's opt-in, which needs notifications on and offers 20:00 to 23:00<br>- the icon ladder at 12:00, 18:00 and 21:00 (H-19 supported, with corrections)<br>- the server's per-user response rate and return probability (H-23 supported)<br>- all push words written by the server<br>`copy-templates.md` is new, with seven Android asks, two types updated, and Q-044 added. EV-0081 to EV-0109. | e8765e6 |
| 2026-12-01 | Mobile-first plan; P3 gate | Q-030 to Q-039, Q-045, Q-056 | Eli set the focus to mobile first: the timing on Android across its combinations. Q-056 was registered for the Android rules and a combination matrix in the simulator, with a three-slice plan under Handoff. Hypothesis was added for property tests; Temporal and ARTEX were weighed and dropped. The P3 gate audit had three skeptics judge each of 50 claims and flagged 37, all fixed (EV-0110). The main fixes:<br>- the one-hour re-send is probable for 15 types only<br>- the streak alarm vibrates with no sound<br>- a swipe-away is logged<br>- the re-ask caps are 9 or 13 with the exception<br>- two of the four hook headlines are loss-framed, not three<br>Gate: PASSED-WITH-GAPS. Q-045 added for the undecompiled timing code. | f3adb5c, 898c6e1 |
| 2026-12-01 | Q-056 slice 1: the Android rules in the simulator | Q-056, Q-057 | Property tests first: Hypothesis draws Android users (settings, phone, arms, per-user values) and timelines, and checks seven properties over the repo's rules; reachability tests make sure every Android rule and both re-ask caps are met. Then five engine features (timing at each lesson and app open, rules that follow or wait for another, a limit per rule, settings a profile may state, channel rules), and 15 Android rules and 2 channel rules with their EV ids. Two new scenarios: one missed day with every extra on brings ten events from 08:00 to 23:50, and a user who says no gets 8 re-asks between days 0 and 48 and no notification. The free freeze moved to Q-057 (new). 198 tests pass. | 9a255f0 |
| 2026-12-02 | Q-056 slice 2: the combination matrix | Q-056 | `findings/sim/matrix.yaml`: 14 dimensions (settings, phone, experiment arms, per-user values), one combination that cannot exist (Android 13 or later, a no on the primer, notifications on), six timelines. `nrea sim matrix --write` replays each for all 114,688 possible combinations and writes `findings/longitudinal/matrix.md`: distinct transcripts (392 on five timelines, 104 for the steady learner), which dimensions change which rules, each rule's variants with their conditions, and the most and fewest notifications (0 to 169 over 61 days). Exact without running each combination: a run stops when it reads a dimension with no value, and each rule runs alone. Tests first; the property tests now draw from the matrix's dimensions; plain runs of every combination on two timelines gave the same groups. 227 tests pass. | 7668e71 |
| 2026-12-02 | Q-056 slice 3: the reading of the matrix | Q-056 | The matrix read chain by chain into `findings/longitudinal/README.md`, and the Android decision table into `findings/flows/decision-logic.md` section 5 (D4 version 1). The permission gates everything. The server's two daily pushes are the floor, and the phone's layer brings two to four times as many, up to seven on a missed day. Smart scheduling decides who is reminded daily and how often the one-hour copy fires. The alarm's time against the learner's hour decides how often it goes off. 392 transcripts = 8 with notifications off + 384 with them on, checked by plain runs. Q-056 answered (inferred). | 53f5bed |
| 2026-12-02 | Q-057: streak freezes in the simulator | Q-057 | A freeze ledger, tests first: a freeze covers a missed day while the streak is alive, and every rule that reads the streak runs through it. Four free-freeze rules (one per arm), the frozen icon and a freeze-used push (time a placeholder). Four matrix dimensions (6,881,280 combinations); the grouping made 8 times faster with the same groups. Each covered day keeps the streak-saving chain going one more night, adding 5 with every extra on; the busiest day is now 8. The reading turns on H-14. EV-0111 registered; Q-057 answered (inferred). 257 tests pass. | dfe242a |
| 2026-12-02 | Q-043 slice 1: the rig for a received push | Q-043 | The Mac was on battery and the first send five hours off, so no push was caught. Built and tested instead: `scripts/harvest-watch.sh` (ends when the app posts a notification; powers the emulator off cleanly on low battery) and `scripts/frida/observe-spawn.py`, which keeps the observe-only hooks on every process of the app, also one that a push wakes. frida-tools 17.30.0 and mitmproxy installed. The yes install, online for 10 minutes nine hours after its sign-up: nothing posted, no channel, no reminder job, and one alarm where the walk had left seven (EV-0120). The harness refused deleting the snapshot `p0-clean`; disk is at 1.1 GiB (Waiting on Eli). | 3d3c030 |
| 2026-12-02 | Q-043 slice 2 (running): the harvest started | Q-043, Q-055 | On AC power with the lid open. The watcher got a disk guard (clean power-off under 400 MB free, exit 5, tested without a device). `duo-root` booted at 12:34 local with the yes install, online on the real clock; hooks, poller and watcher run with a 36-hour deadline. At the start: one icon alarm (00:00:30), five jobs, no channel, nothing posted. Waiting for the first send. | 0f0cf9a |
| 2026-12-02 | Q-074 slice 2: the report, version 1 | Q-074, Q-051 | `findings/REPORT.md` rewritten with Android: the chains as a map, the busiest missed day, the 65 kinds, the sign-up from the two walks, who decides, what the matrix shows, 15 unknowns. `claim-audit` on it: 25 claims, 5 upheld, 16 corrected, 4 reviewed, all applied (also in `findings/android/README.md` and `findings/psychology.md`). `R-STREAK-SAVER` is now `decided_by: server`. The push kind `passive_aggressive` read in the code: probably the stop notice, from the server (EV-0121, inferred). Q-074 re-budgeted to 3. | 370cb5b |
| 2026-12-02 | Q-040 slice 1: the Android sign-up walked twice | Q-040, Q-044 | Two fresh installs on `duo-root`, logged out: no to every ask, then yes. The primer is the 12th screen, two minutes in, after the daily goal; its only no is the grey "Don't allow" on the imitation card, which leaves Android's dialog unused. A yes brought the dialog within a second. A user who said no was asked again five minutes later, at the first lesson's end, by a screen the static sweep had missed (read in the code afterwards, EV-0115). The widget, the streak start and the streak goal had no "no". No reminder time is asked: 17:00 with smart scheduling is the stored default. After a yes: no channel, no alarm or job for a reminder; icon alarms in both. Both installs are control and not eligible for the contextual re-asks, the streak alarm and the targeted re-send (Q-044 answered, observed). Six Android asks added (24 in all). EV-0112 to EV-0119. Snapshot `q040-decline` saved. | 6cd398e |
