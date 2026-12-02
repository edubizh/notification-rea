# Simulated longitudinal record (D6)

Questions: Q-050 to Q-055. The decision behind this file is `docs/adr/0004-simulation-and-test-accounts.md`.

This file answers one question: what does a user receive, day by day, as they go from new to active to lapsed and back? It answers it without a phone diary and without waiting on calendar time. The record has three parts, and each part can earn a different strength of evidence.

| Part | What it is | Strongest label it can earn |
|---|---|---|
| 1. Clock runs | `duo-root`, offline, with the clock fast-forwarded day by day. Every notification, alarm and job the client fires is captured. | `observed` and `confirmed`, for client behavior only |
| 2. Server reconstruction | What the servers would send over the same days, rebuilt from app code, resources, payload types, published sources and web traffic. | `inferred`, or `published` where Duolingo states the rule |
| 3. Simulator transcripts | `src/nrea/sim` replays the rules from parts 1 and 2 over synthetic user timelines. | Each event carries the label of the rule behind it |

A simulated event is never evidence. It cites the evidence behind its rule.

## Part 1: clock runs (pilot in Q-042, full run in Q-050)

Setup, on `duo-root`:
1. Install the verified APK fresh. Run onboarding logged out where the app allows it, and otherwise on a project test account. Allow notifications. Record the default reminder settings.
2. Do one real lesson with the real clock, online. This is day 0.
3. Save an emulator snapshot named `day0`.

Run:
1. Turn the network off. An advanced clock never talks to Duolingo's servers.
2. Take the baseline dumps: `dumpsys alarm`, `dumpsys jobscheduler` and `dumpsys notification --noredact`.
3. Step the clock through the timeline below. At each step, take all three dumps again and parse the notifications with `nrea notif-log`.
4. Wall-clock alarms should fire when the clock passes them. Work that waits on elapsed time (WorkManager delays) should not. For that work, read its scheduled time from the job dump, then force it with `cmd jobscheduler run`. The pilot (Q-042) checks both behaviors before the full run relies on them.
5. Restore the `day0` snapshot before turning the network back on, so that no clock-shifted state syncs.

Timeline:

| Sim days | Synthetic behavior | What it tests |
|---|---|---|
| 0 | Onboarding and the first lesson (real clock) | The asks, and what gets scheduled at the start |
| 1–4 | Active: open the app and practice at a consistent hour, if lessons work offline. If they don't, only open the app, and say so in the record. | Baseline reminders, and whether the schedule follows the habitual hour (H-01) |
| 5 | Practice at a different hour | How sensitive the local schedule is to practice time |
| 6 | Skip | The streak-at-risk sequence and its timing (H-04) |
| 7–8 | Practice again | Recovery and streak-repair messaging |
| 9–30 | No activity at all | Lapse cadence, copy escalation, any local stop rule (H-03) |

Anything that fires offline is scheduled by the client, by definition. That settles "local or server-sent" for each type the run produces (H-06).

Limits to state next to the results:
- The server's view of the user never advances, so server-driven changes are invisible in a clock run.
- Offline, the app cannot refresh its remote config or experiments.
- A forced job shows what the job posts. It does not show that the OS would have run it at that minute.

Raw dumps stay in `workspace/longitudinal/clock-runs/<run>/`. Register them as `notification-log` and `device-observation` evidence. Each summary states the clock offset and that the network was off.

## Part 2: server reconstruction (Q-051, Q-052, Q-053)

Inputs, strongest first:
1. **Client code and resources (P3).** The payload types the client can render, with their handlers, channels and copy keys, bound what the servers can send.
2. **Published rules (P1).** The KDD 2020 paper and any data released with it (Q-053), the Duolingo blog and the help center.
3. **Web traffic and settings (P2).** The preference fields show which sends can be configured, and their defaults.
4. **Real sends to our test installs (Q-055).** Whatever pushes and emails arrive while the project runs, with the real clock and the network on. Harvest them whenever the emulators are up. Nothing waits for them.
5. **Third-party timelines (P1, Q-012).** Dated logs of real sequences. These stay hypotheses unless something above supports them.

Output: the rules in `findings/sim/rules.yaml`. Each rule names what it emits (an `N-` or `A-` id), its trigger, its timing, its stop conditions, whether the client or the server decides, a confidence label and evidence ids. A server rule is `inferred` unless Duolingo states it (`published`) or we saw the send (`observed`). The reasoning is written next to the rule.

## Part 3: simulator transcripts (Q-054)

`src/nrea/sim` replays `findings/sim/rules.yaml` over the scenarios in `findings/sim/scenarios/`. It writes its transcripts to `findings/longitudinal/transcripts/`.

Scenarios, at least:
- `new-user`: onboarding and the first week
- `active`: a daily practice habit
- `at-risk`: late-day practice and one missed day
- `lapsed`: 30 days of silence after an active week
- `returning`: a lapsed user comes back

Every transcript line has: the sim day and local time, the surface, the `N-` or `A-` id, who decided (client or server), the rule id, the confidence label and the evidence ids.

Checks:
- Unit tests for the engine.
- A replay test. For the clock-run timeline, the simulator's client-side events must match what the clock run recorded. A mismatch is either a bug in the rules or a new unknown.
- `nrea validate` checks every rule's citations and its confidence label.

## Results

### Transcripts, version 0 (2026-11-30)

Eight transcripts are in `transcripts/`. They replay version 0 of the rules, which holds only public statements from 2020 to 2026 and readings of Duolingo's public 2020 dataset (`findings/sim/README.md`). So this table shows what those statements imply for each synthetic user. It is not yet a record of what the app does.

| Scenario | What the published rules imply | Rests on |
|---|---|---|
| `active`, 14 days | A reminder on 12 of the 13 days after the first, each half an hour before the user's usual time. The one day without a push follows a late lesson: the reminder has moved to the evening, and the user practices in the morning before it is due. | inferred from EV-0042, EV-0043 |
| `at-risk`, 12 days | The evening learner is reminded at 21:00 every day. A missed day adds the streak saver at 22:00, one hour after the reminder. The reminder moves with the time of the last lesson. | inferred from EV-0042, EV-0013 |
| `lapsed`, 40 days | A reminder a day during the active week. Then eight pushes in the first seven days of silence: six reminders, one streak saver and the stop notice. From then on the rules send nothing. | inferred from EV-0020, EV-0004, EV-0042 |
| `returning`, 30 days | Reminders start again the day after the user comes back, and run to a second stop notice. | inferred from EV-0042, EV-0020 |
| `new-user-ios`, 9 days | Six asks on the first evening, five of them before the first lesson. Then a reminder on most days and a streak saver on the two days without a lesson. | published in EV-0022 and EV-0023; the system dialog is inferred |
| `new-user-web`, 9 days | Three asks on the first visit, in the order seen on screen: the motivation question, the daily goal and the notification primer. The visitor declines, so the browser's dialog never appears and no push is sent on any day. | observed in EV-0039 and EV-0040 |
| `clock-run`, 31 days | The expected sends for the clock-run timeline. The clock run will be compared with it (Q-050). | inferred from the same sources |
| `fixed-time`, 16 days | With smart scheduling off, every reminder comes at the default time, 17:00. A lesson in the morning prevents it and a lesson in the evening does not, so an evening learner is reminded every day. The lapse ends the same way, with the stop notice at 17:00. | inferred from EV-0022, EV-0033 |

Four things stand out, and each is a question for the phases to come:
- **An active user is reminded every day.** The delay is 23.5 hours and not 24 [published: EV-0042, EV-0043], so the reminder lands half an hour before the time of yesterday's lesson. A learner with a steady hour therefore gets one push a day, just before they would have practiced anyway [inferred from EV-0042]. Version 0 of these transcripts used 24 hours, and showed such a user almost no pushes. The half hour changes the whole picture.
- **At most two pushes a day come from the streak.** The reminder, and at 22:00 the streak saver if the day has no lesson yet. Duolingo's retention PM describes exactly these two [published: EV-0042]. For an evening learner they arrive an hour apart.
- **The lapsed user's silence is a gap in the rules, not in the product.** After the stop notice the rules send nothing at all, from day 14 to day 39. Public sources now say what Duolingo does send: a weekly progress email in the first few weeks, reminder emails that by one log resume after their own stop, seasonal and year-end campaigns, and prompts that ask the user's friends to bring them back [published: EV-0050, EV-0052, EV-0053]. The table is in `flows/decision-logic.md` section 3.1. These are not rules yet, because their timing is known only as "weekly" and "every few weeks" (Q-051, Q-052).
- **The stop day is a parameter.** The transcripts use 7 days. With 5, the stop notice in `lapsed` moves from day 13 to day 11 (Q-051).

### Transcripts with the Android rules (2026-12-01, Q-056)

The Android scenarios now replay the rules read in the app's code as well (`findings/sim/README.md`, "What the Android rules model"). They are simulated events, not observations: none of these rules has been seen on a device yet (Q-040, Q-050). Every Android transcript now starts with the primer, and with the system dialog after a yes on Android 13 or later. On a day when a learner with a streak has not yet practiced by noon, the home-screen icon changes at 12:00, and again at 18:00 and 21:00 if the lesson is still to come [confirmed: EV-0102, EV-0103]. Two scenarios are new:

| Scenario | What the rules imply | Rests on |
|---|---|---|
| `android-everything-on`, 16 days | Every Android extra is on. One missed day brings ten events between 08:00 and 23:50: the server's reminder and the phone's copy an hour later, the icon at 12:00, 18:00 and 21:00, the phone's own reminder at 17:00, the streak saver and the streak alarm both at 22:00, the saver's copy at 23:00 and its last copy at 23:50. From the third day away the practice push moves to the channel that vibrates. The phone's own reminder stops on day 12, the day before the server's stop notice. | the code's rules [confirmed: EV-0078, EV-0085, EV-0099, EV-0102, EV-0109, EV-0110; the one-hour copy inferred from EV-0110] and the published reminder rules [published: EV-0042, EV-0020] |
| `android-notifications-off`, 61 days | The user says no on the primer, so no notification reaches the phone on any day. The SPREAD_OUT arm asks 8 times at the end of lessons, on days 0, 2, 4, 6, 13, 20, 34 and 48, and then stops. The icon still changes 66 times, mostly at 12:00 and 18:00 before the 19:00 lesson. | confirmed: EV-0094, EV-0102, EV-0109; the cap of 8 holds only if all four hooks apply to the user (inferred from EV-0095) |

Which of these settings change what a user gets, and when, is the question of the combination matrix (Q-056). `matrix.md` is generated: it replays six of these timelines as an Android user for each of the 114,688 combinations of settings, phone, experiment arms and per-user values that can exist, and groups the combinations that get the same transcript. Its reading is the next slice.

### Email, as far as public sources show (Q-052)

No email has reached an inbox of ours. Two third-party records of real inboxes exist, both of new signups who did no lessons.

- **A 2026 archive of one signup** holds eight emails in eight days: a verification and a welcome on day 0, a reminder on days 1, 2, 3, 5 and 6, each with a subject in the owl's voice, and on day 7 "Your last reminder from me", with the preview "At least for now" [published: EV-0052].
- **A 2024 log of 20 days** counts 24 emails, never more than two a day, 12 of them in the first six days. The stop email, "🔇 These reminders don't seem to be working", came on day 8. The reminders came back after three days. A second stop email came on day 18, and the reminders came back after one day [published: EV-0053].
- **A reminder email one hour after onboarding** is shown in a vendor's gallery from 2026, with the subject "Hi Alex! Got 5 minutes? Time for a tiny French lesson." [published: EV-0055]. The same words appear as a push in the same vendor's gallery [published: EV-0026].
- **The settings agree with a daily reminder email.** A new web user has the email reminder on, at 17:00, and the web settings page puts the reminder time under the email reminder [confirmed: EV-0047, EV-0049].
- **What the records cannot show:** the hour in the recipient's time zone, the pushes received in parallel, any user who was practicing, and anything after day 20.

So the reminder exists on two channels, and the email one has its own stop, which did not hold in the one log that ran long enough to tell [inferred from EV-0052, EV-0053].

### Still open

- The clock run and its comparison with the `clock-run` transcript (Q-050, Q-054). It needs the APK.
- Real sends to a browser or an install of ours (Q-055).
- Rules for what follows the stop (Q-051).
