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
1. Turn the network off. An advanced clock never talks to Duolingo's servers. `scripts/clock-run.sh guard` adds a block on every outgoing packet and turns automatic time off. `step` then refuses to move the clock unless airplane mode is on, the block is in place and a ping fails.
2. Take the baseline: `scripts/clock-run.sh dump <run> baseline`. It saves `dumpsys alarm`, `dumpsys jobscheduler`, `dumpsys notification --noredact`, the package's enabled components and WorkManager's unfinished work, and prints the app's part of each.
3. Step the clock through the timeline below with `scripts/clock-run.sh step <run> <label> '<local time>'`. Hop to one alarm at a time and never across two: a check that runs late decides by the hour it runs at. Since Q-050 the stepper finds the stop itself: `next <run>` hops to the end of the app's next alarm window or to its next job's due time, whichever comes first, and `until <run> '<local time>'` repeats that (`docs/03-environment.md`, "Clock runs").
4. What makes a schedule fire, as the pilot found on 2026-12-06 [observed: EV-0136]. The first version of this step expected alarms to fire on a hop and jobs to need a forced run. It was the other way round:
   - **A WorkManager job** runs by itself after a hop past its due time, because WorkManager schedules its work again, against the new clock, whenever a process of the app starts. The stepper drops the app's cached process before each hop (`am kill`), so that the time change starts a new one. No job had to be forced.
   - **An inexact alarm** does not fire on a hop past its time. It fires on a hop past the end of its window. Read `origWhen` and `window` from the dump and hop to their sum plus a second. Inside the window Android holds the alarm, as on a real phone, for up to the window's length of real time. In one control run, one alarm was still pending 8 minutes after its set time; after a hop to one minute before its window's end, Android delivered it at that end, and the app did the same as after a hop [observed: EV-0141]. A delivery inside the window was not seen in a clock run; the real evening had one, at 21:09 [observed: EV-0130].
   - **A count of time since boot** does not move with the clock. A notification's timeout is one [inferred from EV-0136].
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
- A forced job shows what the job posts. It does not show that the OS would have run it at that minute. The pilot forced none.
- Each hop is a time change, and the app has a receiver for it. Ten of the pilot's eleven hops started a process of the app, which a night on a real clock would not have done at that minute [observed: EV-0136].
- In a clock run an inexact alarm runs at the end of its window, because the hops go there: for the icon's alarms, one hour after the set time [observed: EV-0136]. A real phone may run it earlier in the window [observed: EV-0130].
- A job that a hop crosses runs at the hop's hour, not at its own. The pilot's third stale-push job ran at 22:00 instead of 04:00 [observed: EV-0137].
- A notification never leaves by its timeout in a clock run [inferred from EV-0136].
- Android's hourly update of a home-screen widget counts time since boot too, so it does not run with the hops. The streak widget is rebuilt only when something else starts its refresh, and a card can look frozen for weeks that a real phone would have rebuilt every hour. Give the update by hand where the card matters (`am broadcast -a android.appwidget.action.APPWIDGET_UPDATE` to the provider, as root, still offline) [observed: EV-0146].
- No lesson started offline on the yes install, in one try on the path's current node: the path said "Go online to take this lesson" [observed: EV-0148]. The no install and other entry points were not tried. So the practice days of the table above could not be run in a clock run from these snapshots, and neither could anything that shows at a lesson's end. An active day needs an install that is online, on the real clock.
- A snapshot that was saved online took the Mac's clock at a load, within the same second, and what fell due in between was delivered about 19 seconds later, all at once (one load; the 19 seconds are in the entry's artifact) [observed: EV-0150]. To keep such a snapshot's own clock, one root command right after the load turned automatic time off and airplane mode on and then set the clock back, before those alarms were delivered; the app's live process saw the jump of 2 seconds and the set-back (one run) [observed: EV-0151]. A snapshot for a clock run is best saved in airplane mode, which keeps its clock by itself.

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
- `q055-install`: our own install as it was for five days, with the spans in which its phone was off

Every transcript line has: the sim day and local time, the surface, the `N-` or `A-` id, who decided (client or server), the rule id, the confidence label and the evidence ids.

Checks:
- Unit tests for the engine.
- A replay test. For the clock-run timeline, the simulator's client-side events must match what the clock run recorded. A mismatch is either a bug in the rules or a new unknown. The clock run does not exist yet (Q-050).
- A replay test against real sends, which exists: `tests/test_sim_replay.py` holds the `q055-install` scenario against `findings/sim/observed/q055-install.yaml`, the sends read from one install (Q-055), and names each disagreement.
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
- **The lapsed user's silence is a gap in the rules, not in the product.** After the stop notice the rules send nothing at all, from day 14 to day 39. Public sources now say what Duolingo does send: a weekly progress email in the first few weeks, reminder emails that by one log resume after their own stop, seasonal and year-end campaigns, and prompts that ask the user's friends to bring them back [published: EV-0050, EV-0052, EV-0053]. The table is in `flows/decision-logic.md` section 3.1. These were not rules then, because their timing is known only as "weekly" and "every few weeks". Since 2026-12-02 the reminder emails and the weekly progress email are rules, with their open timing as parameters ("What email adds" below).
- **The stop day is a parameter.** The transcripts use 7 days. With 5, the stop notice in `lapsed` moves from day 13 to day 11 (Q-051).

### Transcripts with the Android rules (2026-12-01, Q-056)

The Android scenarios now replay the rules read in the app's code as well (`findings/sim/README.md`, "What the Android rules model"). They are simulated events, not observations: none of these rules has been seen on a device yet (Q-040, Q-050). Every Android transcript now starts with the primer, and with the system dialog after a yes on Android 13 or later. On a day when a learner with a streak has not yet practiced by noon, the home-screen icon changes at 12:00, and again at 18:00 and 21:00 if the lesson is still to come [confirmed: EV-0102, EV-0103]. Two scenarios are new:

| Scenario | What the rules imply | Rests on |
|---|---|---|
| `android-everything-on`, 16 days | Every Android extra is on. One missed day brings ten events between 08:00 and 23:50: the server's reminder and the phone's copy an hour later, the icon at 12:00, 18:00 and 21:00, the phone's own reminder at 17:00, the streak saver and the streak alarm both at 22:00, the saver's copy at 23:00 and its last copy at 23:50. From the third day away the practice push moves to the channel that vibrates. The phone's own reminder stops on day 12, the day before the server's stop notice. | the code's rules [confirmed: EV-0078, EV-0085, EV-0099, EV-0102, EV-0109, EV-0110; the one-hour copy inferred from EV-0110] and the published reminder rules [published: EV-0042, EV-0020] |
| `android-notifications-off`, 61 days | The user says no on the primer, so no notification reaches the phone on any day. The SPREAD_OUT arm asks 8 times at the end of lessons, on days 0, 2, 4, 6, 13, 20, 34 and 48, and then stops. The icon still changes 66 times, mostly at 12:00 and 18:00 before the 19:00 lesson. (Since the freeze and icon rules of 2026-12-02 and 2026-12-08 the scenario, which holds two freezes, gives 86: 31 at 12:00, 31 at 18:00, 6 at 21:00, 2 frozen and 16 lost-streak evenings; `nrea sim run android-notifications-off`, counted 2026-12-08.) | confirmed: EV-0094, EV-0102, EV-0109; the cap of 8 holds only if all four hooks apply to the user (inferred from EV-0095) |

Which of these settings change what a user gets, and when, is the question of the combination matrix (Q-056). `matrix.md` is generated: it replays six of these timelines as an Android user for each of the 114,688 combinations of settings, phone, experiment arms and per-user values that can exist (55,050,240 since the dimensions for freezes, email and the server's two rules; 21 dimensions in `matrix.md`), and groups the combinations that get the same transcript. The next section reads it.

### What the combination matrix shows (2026-12-02, Q-056)

This is the reading of `matrix.md`, chain by chain. Every number in it is simulated, and each was checked again with plain runs of single combinations. Each event keeps the label and the evidence of its rule, so the reading as a whole is inferred. Its rules range from `confirmed` (read in the code) to `inferred`, and none has been seen on a device yet (Q-040, Q-050).

Since Q-057 the matrix also varies the streak freezes a user holds. The numbers in this section are those of a user without any (`streak_freezes` 0, `free_freeze_arm` CONTROL). For that user the matrix gives exactly what it gave before, which was checked. What freezes change is in the next section. Since Q-051's third slice the matrix also varies whether the user can be reached by email. The numbers here are those of a user who cannot (`email` false), and the counts of notifications shown never include emails. What email adds is in the section after that.

Five things to keep in mind:
- **Combinations, not users.** Every value weighs the same. Nothing here says how many users are in an arm, or whether two arms ever hold for the same user. Two test installs were read since: both are control and not eligible for the contextual re-asks, the streak alarm and the targeted one-hour copy [EV-0119]. That is two draws, not a rate, but it points to the quiet end of the matrix for a new user today (Q-044).
- **Open parameters.** The phone's reminder minute at 17:00 [inferred from EV-0085, EV-0047], the default reminder time at 17:00 [confirmed: EV-0047], the streak saver at 22:00 [published: EV-0042], the stop after 7 days [published: EV-0050, EV-0004] and the re-ask caps of 8 and 12 [inferred from EV-0094, EV-0095].
- **No taps, no swipes.** A notification that is tapped or swiped away gets no copy [inferred from EV-0080, EV-0110]. The simulated user does neither, so the copies are counted at their most.
- **Alerts, not notifications showing at once.** The counts are of each time the phone posts. The app's own events for the copies are named `notification_removed_and_resent` and `remove_and_resend_skipped` [confirmed: EV-0091], so a copy may take the place of the first notification and not stand beside it [inferred from EV-0091]. Read "six on a missed day" as six alerts (seven until the recount after Q-045). Added on 2026-12-02 after the audit of the playbook.
- **No cap across rules.** Strings in the follow-up worker, which did not decompile, name a limit on follow-up requests [inferred from EV-0080, EV-0110]. Its size is unknown, so the simulator applies no cap (Q-045).

#### The server sends a floor, and the phone multiplies it

"Notifications" here are what the phone posts: the server's pushes and the phone's own local notifications. The icon and the asks are counted apart.

| Timeline | Days | The server's rules alone, smart scheduling on / off | With every phone extra, on / off | Most in one day |
|---|---|---|---|---|
| Steady morning learner (`active`) | 14 | 12 / 1 | 15 / 4 | 4 |
| Late-evening learner with one missed day (`at-risk`) | 12 | 12 / 12 | 37 / 43 | 6 |
| Morning learner who lapses (`android-everything-on`) | 16 | 15 / 11 | 35 / 31 | 6 |
| Evening learner who lapses (`lapsed`) | 40 | 14 / 14 | 34 / 34 | 6 |
| Midday learner who comes back (`returning`) | 30 | 21 / 16 | 47 / 42 | 6 |
| Evening learner in five runs (`android-notifications-off`) | 61 | 57 / 57 | 137 / 165 | 6 |

The phone's extras are its own practice reminder, the one-hour copies (for pushes that leave the re-send to the phone), the arm of the 23:50 copy and a streak alarm at 20:00, with the server's re-post and the churn-prevention push off. "Most in one day" is the highest over every combination. Recomputed on 2026-12-08 with the rules after Q-045 (Q-080); until then the table had 39 / 45, 37 / 33, 35 / 35, 49 / 44 and 141 / 169, and seven a day, from a 23:50 copy on every missed day [inferred from EV-0155, EV-0156]. `matrix.md` gives the counts over every combination; these, for one user with the other dimensions free, come from its code with the dimensions above pinned (`read` and `_summary` in `src/nrea/sim/matrix.py` over a matrix cut to those values), since the command has no option for it. The six a day hold at the stated 22:00 streak saver; at an earlier hour the 23:50 copy would add one (next paragraph).

- **On every timeline with a missed day, the phone's layer brings two to four times what the server's rules send.** Most of it comes from two flags: the phone's own reminder (up to 50 on the 61-day timeline) and the one-hour copies (up to 54 for a user without freezes, with the targeted re-send off: 50 of the practice push and 4 of the streak saver). By the path read, the 23:50 copy follows only the phone's one-hour copy posted before 23:00 [confirmed: EV-0155]. So it adds nothing at the stated 22:00 [published: EV-0042], because the phone's one-hour copy then comes at 23:00 [inferred from EV-0155 and the stated hour]. At the 20:03 of two of our install's three streak savers a phone's copy would come at 21:03 and the 23:50 copy would follow it [inferred from EV-0155, EV-0134]; the counts keep the stated hour. The streak alarm adds one per missed day, unless it is set before the learner's usual hour; then it goes off nearly every day.
- **A missed day can bring six.** Duolingo describes two streak notifications a day: the practice reminder, and the streak saver at 22:00 if the streak is not yet extended [published: EV-0042]. On Android the phone can add four: a copy of each an hour later, its own reminder at 17:00 and the streak alarm. Six need the permission, the local flags, the untargeted copy arm with pushes that leave the re-send to the phone, and a streak alarm all at once, and a user who never taps or swipes. On the late-evening learner's day 6 they come between 17:00 and 23:00.

#### The count comes from independent switches

On each of the five timelines with a missed day, for a user without freezes (`streak_freezes` 0 and `free_freeze_arm` CONTROL) and without email and with the server's two rules off, the matrix finds 200 distinct transcripts. The steady learner gets 104. Both numbers break down exactly:
- **Notifications off: 8.** The four re-ask arms, times whether the system's dialog came on day 0.
- **Notifications on: 192.** Whether the dialog came (2), the practice reminder's time, vibration and copy (8), the phone's own reminder (2), and the streak alarm (6: not offered, offered with none set, or set at one of the four times). The 23:50 copy no longer splits them. By the path read it follows only the phone's one-hour copy posted before 23:00 [confirmed: EV-0155], so at the stated 22:00 [published: EV-0042] it adds nothing [inferred from EV-0155 and the stated hour]. At the 20:03 of two of our install's three streak savers a phone's copy would come at 21:03 and the 23:50 copy would follow it and split them again [inferred from EV-0155, EV-0134]. Until the recount of 2026-12-08 (Q-080) the simulator had a 23:50 copy on every missed day, and the count was 392.
- **The steady learner: 104.** With no missed day there is no saver to copy, and of the four alarm times only 20:00 ever goes off, before the one late lesson. So the alarm gives 3: 8 + 2 × 8 × 2 × 3.

So once every rule fires on a timeline, the switches set the count, not the timeline. The Android layer is a set of add-ons, each behind its own flag or arm, and their variants multiply.

#### Chain by chain

**The daily practice reminder.** A push from the server, 23.5 hours after the last session [published: EV-0042, EV-0043], or at the reminder time when smart scheduling is off [inferred from EV-0047, EV-0022, EV-0033].
- Changed by the permission, smart scheduling and the 2-hour response rate.
- **Smart scheduling decides who is reminded every day.** On, the push comes 23.5 hours after the last session: half an hour before a steady learner's usual time, on lesson days too. That is 12 in 14 days for the steady morning learner. Off, it comes at 17:00 on a day without a lesson by then. That reminds the morning learner once in 14 days, on the day of the one late lesson. It reminds learners who practice after 17:00 on nearly every day: 10 times in 12 days at 21:30, 50 in 61 days at 19:00.
- **The response rate changes only the vibration,** never the time or the count. At 0.2 every practice push vibrates. At 0.8 only the pushes of the third to sixth day away do, once the streak is lost [confirmed: EV-0106, EV-0109, EV-0110]. With smart scheduling on, that is none for the steady and the late-evening learner, 4 of 12 in each lapse, 8 of 17 for the return and 15 of 50 for the 61-day learner.
- The stop notice comes on the seventh day away. Smart scheduling moves only its hour [published: EV-0004, EV-0020].

**Its one-hour copy.** Posted by the phone [inferred from EV-0078, EV-0079, EV-0080, EV-0110].
- Changed by the permission, the targeted re-send arm, and smart scheduling through the reminder's time.
- It comes only if no lesson came by then. With smart scheduling on it lands half an hour after the learner's usual time, so for a learner with a steady hour it comes on missed days only: 22 in 61 days for the 19:00 learner. Off, it lands at 18:00, before an evening learner's lesson, and comes every day the reminder does: 50 in 61 days.
- This is why the busiest combination of all, 165 notifications in 61 days, has smart scheduling off. With it on, the most is 137 (recounted 2026-12-08, Q-080; until then 169 and 141).

**The streak saver and its copies.**
- The server sends it at 22:00 on a day when the streak is alive and not yet extended [published: EV-0042, EV-0013]. The phone skips one that arrives before 20:00 [confirmed: EV-0068]. Only the permission changes it.
- Two experiment arms each add a copy. The targeted re-send arm adds one at 23:00 [inferred from EV-0078, EV-0079, EV-0080, EV-0110]. The saver-window arm adds one at 23:50 [confirmed: EV-0078, EV-0080, EV-0110].
- So a missed day ends with one, two or three streak savers between 22:00 and 23:50, and only the two arms decide which. The steady learner misses no day and gets none.

**The streak alarm.** Set by the phone, at the time the user picks [confirmed: EV-0077, EV-0097, EV-0098, EV-0099, EV-0100, EV-0109, EV-0110].
- Changed by the permission and five more dimensions, more than any other chain. The offer needs notifications on, a Samsung, Google or Motorola phone and the experiment arm. The alarm then needs the user's yes and the exact-alarm permission. Without that permission the app sets nothing [confirmed: EV-0077, EV-0080, EV-0110], so a yes then looks the same as a no.
- **The time picked, against the learner's usual hour, decides how often it goes off.** Picked before the lesson, it goes off nearly every day: at 20:00 or 21:00, 9 times in 12 days for the 21:30 learner, which is why that timeline's busiest combinations have one of those two times. Picked after the usual hour, it goes off on missed days only: twice in 12 days at 22:00 or 23:00. For the steady morning learner only a 20:00 alarm ever goes off, once, on the day of the late lesson.

**The phone's own practice reminder.** In the code [confirmed: EV-0080, EV-0085, EV-0109, EV-0110]; whether it runs for ordinary users is open (Q-050).
- Changed by the permission and the local flags only. Smart scheduling does not move it.
- It fires at the phone's stored minute, 17:00 here, on each day without a lesson by then, within 6 days of the last lesson. So it stops within a day of the server's last reminder. In both lapses its last day is day 12, the day before the server's stop notice.
- **With smart scheduling off, it lands at the same minute as the server's reminder** on every day it fires, on all six timelines. Its fixed words, its own 6-day stop and that minute make it look like a stand-in for the server's push rather than an extra [inferred from EV-0085, EV-0047]. Nothing read so far says which it is. If it is a stand-in, no user gets both, and the busiest combinations lose up to 50 notifications.

**The icon.** Changed by the phone [confirmed: EV-0102, EV-0103, EV-0104, EV-0109, EV-0110].
- No dimension changes it, not even the permission. Besides the re-asks, it is the one chain that still reaches a user with notifications off. (Since Q-057 the freeze dimensions change it, and only they: "What streak freezes change", below.)
- **The learner's hour sets its pace.** It changes at 12:00, 18:00 and 21:00 on a day still without a lesson. That is twice in 14 days for the morning learner, 27 times in 12 days for the 21:30 learner, and 66 times in 61 days for the 19:00 learner, whose lessons come after noon and 18:00 nearly every day. (Counted on 2026-12-02. With the rules of 2026-12-08, for this section's user without freezes, it is 2, 28 and 84: the lost-streak evenings add 1 and 18. Counted with `simulate` on each scenario with `streak_freezes` 0 and `free_freeze_arm` CONTROL.)
- In the rules as of 2026-12-02, it stopped with the streak: nothing changed the icon once the streak was 0. Since 2026-12-08 the lost-streak evenings are a rule, which ends six days after the last open ("The clock runs in the simulator", below); the zero-streak icons of a user without a lost streak are still not modeled (`findings/sim/README.md`).

**The re-asks.** In the app, at the end of a lesson: SPREAD_OUT and SHOW_MORE [confirmed: EV-0086, EV-0094, EV-0095, EV-0109, EV-0110], CONTROL and PARITY [inferred from EV-0081, EV-0083, EV-0094, EV-0095, EV-0109, EV-0110].
- Changed by the permission, while notifications are off, and the re-ask arm. Nothing else changes them.
- **The arm decides how many.** CONTROL and PARITY ask twice. Over 61 days SPREAD_OUT asks 8 times, its cap, and SHOW_MORE 9 times, on its way to 12. The two ask on the same days up to the sixth ask (days 0, 2, 4, 6, 13 and 20 there), and part from the seventh.
- **Each ask follows a lesson, so a user who stops practicing stops being asked.** In SPREAD_OUT and SHOW_MORE the returning learner is asked on days 0 and 2, then not until the return on day 20.

**Put together: from the day the streak is lost, none of these rules reaches a user who has notifications off and stops practicing.** No push, no ask, no change of the icon. (Since 2026-12-08 the icon goes on for six days after the last open, as the clock runs showed: "The clock runs in the simulator", below.) What can still reach them is email, if they have an account ("What email adds" below), and the prompts sent to their friends, which are not a rule. Of the Android paths not modeled yet, the zero-streak icons and the widget could (`findings/sim/README.md`).

#### What the matrix leaves open

- How many users are in each arm, and whether the arms and flags ever all hold for one user (Q-044).
- Whether the phone's own reminder runs, and whether beside the server's push or instead of it (Q-050).
- The limit on copies. Which pushes get the one-hour copy was read on 2026-12-08 (Q-045): every type, when the payload leaves the re-send to the phone, or 15 types for accounts over 14 days old in the targeted treatment [EV-0156].
- Whether a streak freeze the user holds keeps the streak saver back (H-14). The next section says what turns on it.

### What streak freezes change (2026-12-02, Q-057)

The simulator now keeps the streak freezes a user holds. A freeze covers one missed day while the streak is alive, and the streak lives on without growing. A user holds at most two [published: EV-0015]. A new user starts with two in the simulator. The one new trial user we watched held two on the day of its first lesson [observed: EV-0123], which fits an experiment that Duolingo says won [published: EV-0042]; whether they are there from the install or come with the first lesson was not seen. The app can give one more as it opens, in four of the five arms of its free-freeze decision [inferred from EV-0108, EV-0110, EV-0111]. On the day after a covered day, the home-screen icon shows a frozen icon at 12:00 [confirmed: EV-0103, EV-0111] (since 2026-12-08 at the check after midnight, as the clock runs showed it; below), and a push says that a freeze was used, at a placeholder time [inferred from EV-0015, EV-0069, EV-0111]. The matrix has four more dimensions for this: the freezes at install (0 or 2), the free-freeze arm, the return probability and the predicted lift. Every number below was checked again with plain runs of single combinations.

- **A covered day keeps the whole streak chain going for one more day.** Every rule that reads the streak runs through it: the streak saver at 22:00, its copy at 23:00, the streak alarm and the 21:00 icon. So after a stop, a learner with no freeze gets that chain for one night, with one freeze for two nights, and with two for three. With every phone extra on, each covered day adds four notifications: the freeze-used push, the alarm, the streak saver and its copy. The evening learner who lapses gets 34, 38 or 42 with no, one or two freezes.
- **The day after a covered day is now the busiest: seven.** On that learner's day 8, with two freezes and every extra on, the phone posts:
  - the freeze-used push at 00:00
  - the phone's own reminder at 17:00, then the server's at 17:30 and its copy at 18:30
  - the alarm at 21:00
  - the streak saver at 22:00 and its copy at 23:00

  The first missed day brings six. (Recounted on 2026-12-08, Q-080: until then eight and seven, with a 23:50 copy after every streak saver; the 23:50 copy follows only the phone's one-hour copy posted before 23:00 [confirmed: EV-0155], so none at the stated 22:00 [inferred from EV-0155 and the stated hour].)

  The seventh, and one of the four that each covered day adds, is the freeze-used push, whose hour is a placeholder [inferred from EV-0015, EV-0069, EV-0111]. The one real install with covered days was sent no such push: the phone was watched at the first of those midnights, and none was in Firebase's queue [observed: EV-0132, EV-0134]. Without it the busiest day has six. So these counts are inferred, and rest on a push not seen on a device.
- **A freeze before a lesson adds only its push.** When the day after the covered one has a lesson, the streak keeps going and nothing else changes that day. The late-evening learner's missed day 6 is like this.
- **The free freeze refills at a return.** In the arms that give one, the app gives a freeze at app open once the wait is over, while the user holds fewer than two.
  - COOLDOWN gave the evening learner two freezes by day 4, so that learner's lapse starts as if they held two.
  - On the 61-day timeline of runs and gaps, with none at install, COOLDOWN covered 8 days and OLD_CONTROL 5. A user who holds two at install and is given none gets 2.
  - In OLD_CONTROL and COOLDOWN the decision returns no above a return probability of 0.5 [confirmed: EV-0152], the model arms nothing below their lift, and the simulator gives CONTROL none. That a yes means a freeze is given is inferred: what the callers do with it was not read [EV-0152]. (Until 2026-12-08 this read "below": the decompiled tree printed the comparison reversed, and the smali gives 0.5 or less [EV-0152]. The counts in this section were first computed with the reversed rule; the matrix's values 0.3 and 0.7 trade places, so the counts of transcripts are the same and the users behind them swap. The matrix has since been regenerated with the corrected rule, and the counts did not change.)
- **The icon now changes with the freezes, and only with them.** On a frozen day the frozen icon at 12:00 takes the place of the 12:00 and 18:00 icons. The 21:00 icon comes as on any other day. Since 2026-12-08 the frozen icon comes at the check after midnight, as the clock runs showed it, and still in place of the 12:00 and 18:00 icons ("The clock runs in the simulator", below).
- **The count rises.**
  - The busiest combinations: 43 to 48 for the late-evening learner, 35 to 44 for the morning learner who lapses, 34 to 42 for the evening one, 47 to 59 for the return, and 165 to 197 over 61 days (recounted on 2026-12-08 with the server's two rules off; until then 45 to 51, 37 to 48, 35 to 45, 49 to 64 and 169 to 209).
  - Distinct transcripts, without email: from 200 to 2,000 on four timelines, and to 1,200 for the evening lapse (until the recount 392, 3,920 and 2,352). The steady learner misses no day and goes from 104 to 520, told apart only by the gifts at app open.

**So the forgiveness is also a longer push.** A freeze spares the streak, and in the simulator it also gives the streak-saving chain one more night. Two things this rests on are not known:
- **Whether a freeze the user holds keeps the streak saver back,** on the missed day or on the covered ones (H-14). If it does, freezes take streak savers away instead of adding them, and this reading turns over. The clock run can settle the phone's side (Q-050). Only a real send can settle the server's (Q-055).
- **How many freezes users hold.** Two at install is our reading [inferred from EV-0042]. Freezes bought with gems, and freezes given when a later streak starts, are not modeled.

Also open: the freeze-used push's hour (only its day is modeled), what the callers do with a decision in CONTROL (the arms' thresholds and waits were read on 2026-12-08, EV-0152), and whether the app gives a freeze to a user who has no streak yet. The simulator gives it at the first app open.

### What email adds (2026-12-02, Q-051)

Three email rules are in the simulator since Q-051's third slice. All three are simulated from public sources: no email has reached an inbox of ours, and none of our test installs has an account to write to.

| Rule | When, in the simulator | Label |
|---|---|---|
| Reminder email | 17:00 on a day without a lesson by then, on the first to sixth day since the last active day | inferred from EV-0052, EV-0053, EV-0047, EV-0049 |
| "Last reminder" email | 17:00 on the seventh such day | inferred from EV-0052, EV-0053 |
| Weekly progress email | Monday at 12:00, from a week after the install, until 21 days after the last active day | published: EV-0050; the day, the hour and the 21 days are placeholders, inferred |

The hours, the weekday and the three weeks are parameters that no source gives. The two inbox records behind the reminder emails are of signups who did no lessons at all [published: EV-0052, EV-0053], so applying their pattern to a learner who stops is our reading.

What the rules imply, with those caveats:

- **Email is the one chain that needs neither the permission nor a streak.** In the matrix the new dimension `email` changes these three rules and nothing else, and no other dimension changes them: not the permission, not smart scheduling, not an arm. So the user of the paragraph above, who has notifications off and stops practicing, is still written to for three weeks if they have an account.
- **Email outlasts the pushes by about a week.** For the evening learner who stops after day 6 (`lapsed`), the last push is the stop notice on day 13. The "last reminder" email comes the same day, and the weekly email comes again on days 14 and 21. After day 21 the rules send nothing. Over the 40 days that learner gets 16 emails: 12 reminders, the last reminder and 3 weekly ones.
- **A lapse doubles the daily reminder.** On each of the six days after a stop, the push reminder and the reminder email both come, half an hour apart for this learner (17:00 and 17:30), and both end with a stop message on the seventh day.
- **A learner who practices after the email's hour gets it every day.** The rule sends the email at 17:00 on any day without a lesson by then, so the 18:00 learner gets one on each active day too (days 1 to 6). The steady morning learner gets one in 14 days, on the day of the late lesson. No record covers a user who practices, so this is the weakest part of the rule.
- **The count of distinct transcripts doubles** on every timeline: from 2,000 to 4,000 on four of them, from 1,200 to 2,400 for the evening lapse, and from 520 to 1,040 for the steady learner (with the server's two rules off; until the recount of 2026-12-08, 3,920 to 7,840 and 2,352 to 4,704). The email rules are independent of everything else. The notifications shown do not change: emails are counted apart.

Not modeled: the reminder emails that came back three days after the stop email in the one log that ran 20 days [published: EV-0053], the email one hour after onboarding from a vendor's gallery [published: EV-0055], the seasonal campaigns, the Year in Review, and the prompts to a lapsed user's friends [published: EV-0050, EV-0058]. Their timing is not known well enough to write a rule.

### Email, as far as public sources show (Q-052)

No email has reached an inbox of ours. Two third-party records of real inboxes exist, both of new signups who did no lessons.

- **A 2026 archive of one signup** holds eight emails in eight days: a verification and a welcome on day 0, a reminder on days 1, 2, 3, 5 and 6, each with a subject in the owl's voice, and on day 7 "Your last reminder from me", with the preview "At least for now" [published: EV-0052].
- **A 2024 log of 20 days** counts 24 emails, never more than two a day, 12 of them in the first six days. The stop email, "🔇 These reminders don't seem to be working", came on day 8. The reminders came back after three days. A second stop email came on day 18, and the reminders came back after one day [published: EV-0053].
- **A reminder email one hour after onboarding** is shown in a vendor's gallery from 2026, with the subject "Hi Alex! Got 5 minutes? Time for a tiny French lesson." [published: EV-0055]. The same words appear as a push in the same vendor's gallery [published: EV-0026].
- **The settings agree with a daily reminder email.** A new web user has the email reminder on, at 17:00, and the web settings page puts the reminder time under the email reminder [confirmed: EV-0047, EV-0049].
- **What the records cannot show:** the hour in the recipient's time zone, the pushes received in parallel, any user who was practicing, and anything after day 20.

So the reminder exists on two channels, and the email one has its own stop, which did not hold in the one log that ran long enough to tell [inferred from EV-0052, EV-0053].

### Real sends to our own install (2026-12-02 to 2026-12-06, Q-055)

One install: the yes install of the sign-up walk. It is a trial user without an account, with notifications allowed, the widget added and smart scheduling on. It did one lesson, at 03:07 on 2026-12-02, and was never opened again [observed: EV-0117, EV-0118, EV-0127]. What arrived is taken apart in `findings/android/README.md` ("A received push, end to end" and "Three more days, read in one reconnect"). Here it is set against the simulator, run for the same settings and the same one lesson. The simulator's column is simulated from its rules and is not evidence. The two tables show the simulator as it was while the sends were read, before it had a rule for any of them. What it gives since is in "The simulator after these sends", below.

**How five days were read.** The phone was online and watched on two evenings: from 12:34 to 23:24 on 2026-12-02, and from 20:01 on 2026-12-03 to 00:28 the next morning [observed: EV-0122, EV-0123, EV-0126, EV-0132]. The rest was read after the fact. Firebase keeps what the server sends to a phone that is off and hands it over when the phone connects, each message with the time it was sent [observed: EV-0126, EV-0134]. A second reconnect, from 21:10 to 21:23 on 2026-12-06, brought the three days between: 53 messages, with no sign that anything had been dropped [observed: EV-0134]. Firebase's documentation puts the limit at 100 waiting messages, after which a device's whole queue is discarded [published: EV-0133]. So for 2026-12-04 to 2026-12-06 the server's sends are known to the second, and what the phone would have shown at each hour is not. Every time below is on the phone's clock.

**The first day without a lesson, 2026-12-03:**

| | The simulator | The install |
|---|---|---|
| The day of the lesson, after it | nothing | nothing, watched from 12:34 to 23:24 [observed: EV-0122, EV-0123] |
| The first reminder | 23.5 hours after the lesson, at about 02:37 | sent at 03:07:12, which is 24 hours after it [observed: EV-0127] |
| The icon on the day without a lesson | changes at 12:00, 18:00 and 21:00 | at 19:26 the icon of the 18:00 step was on [observed: EV-0124]; the 21:00 check ran at 21:09:01, inside its one-hour window, and set the streak-saver icon with an alarm clock in its name [observed: EV-0130] |
| The streak saver | at 22:00 | sent and received at 22:28:34 on the phone's clock, to a user holding two freezes [observed: EV-0131] |
| Anything else from the server that day | nothing | a second practice push, flagged churn prevention, sent at 16:52 US Eastern, the Mac's zone (the phone was off), which was 21:52 in the zone the user record then held [observed: EV-0126; the phone off: EV-0123, EV-0124] |
| The copy an hour after a reminder | none for an install that is control for the phone's re-send | none from the phone [observed: EV-0126]; one from the server: a silent push one hour after the phone's receipt, and the showing reminder was posted again with an alert [observed: EV-0129] |
| Streak freezes held | two | two [observed: EV-0123, EV-0126] |
| After the streak saver | nothing more from the server; nothing from a control phone | one hour after its delivery the server had the phone post it again, at 23:28:35: by Android's log a cancel by the app and a new post that buzzed and beeped; nothing at 23:50; both of its entries were out of the shade at midnight, when its timeout ran out: by Android's log the group summary was cancelled by its timeout at 00:00:00 and the child with it, with no cancel by the app [observed: EV-0132, EV-0159] |

**The second to fourth day without a lesson, 2026-12-04 to 2026-12-06,** read from Firebase's queue:

| | The simulator | The install |
|---|---|---|
| The daily reminder | at 02:37 each day, 23.5 hours after the one lesson | first sent at 20:01:35, 20:01:35 and 20:01:34. Nothing was sent near 03:07, the first reminder's time [observed: EV-0134] |
| The streak saver | at 22:00 on 12-04 and 12-05; none on 12-06, because the two freezes cover 12-03 and 12-04 and the streak ends with 12-05 | first sent at 20:03:33 on 12-04 and on 12-05, two minutes after that day's reminder; none on 12-06 up to 21:23, when the phone went offline again [observed: EV-0134] |
| A push for a used freeze | at 00:00 on 12-04 and on 12-05 (the time is a placeholder) | none arrived [observed: EV-0134] |
| Freezes held, by the server's own payloads | 2, then 1 from the start of 12-04, then 0 from the start of 12-05 | 2 on 12-03; 1 in the three pushes of 12-04 and still 1 at 16:21 on 12-05; 0 from 20:01 on 12-05 [observed: EV-0126, EV-0131, EV-0134] |
| Anything else from the server | nothing | a practice push flagged churn prevention on every day: at 17:31 on 12-04, at 16:21 on 12-05, and two on 12-06, at 16:59 and at 18:02 [observed: EV-0134] |
| Sends of one push to a phone that is off | one | six, at about 5, 16, 17, 32 and 80 minutes after the first, for the streak savers too: 53 messages for 9 notifications [observed: EV-0134] |
| From the phone itself | nothing on a control install | nothing: its follow-up worker ran for the posts and set no job and no alarm of its own [observed: EV-0135] |

- **What the watch covered.** For the 20 hours between the two watched evenings the emulator was down, and from 00:28 on 2026-12-04 to 21:10 on 2026-12-06 it was off [observed: EV-0126, EV-0132, EV-0134]. Firebase's queue gives the server's side of both gaps. The evening of 2026-12-06 after 21:23 was not read.
- **A fault that changed the zone the server holds for this user.** From about 19:07 on 2026-12-02 the test phone was on GMT, by a fault of the emulator. The app's saved user followed 2 hours 23 minutes later, and both reminders carry GMT [observed: EV-0123, EV-0126, EV-0128]. From 20:01 on 2026-12-03 the app's saved user holds the phone's zone again, and the streak saver's payload names it [observed: EV-0126, EV-0131]. Whether the fault moved a send is not known: the first reminder does not depend on the zone, the second fits a round hour in both, and the streak saver came on the evening of the phone's zone, which the streak's own record had kept [observed: EV-0127, EV-0131]. The three days after it speak against the second push having been moved: with the user record back on the phone's zone, that push stayed near 17:00 on the phone's clock, where it had been on 2026-12-03 while the record said GMT [observed: EV-0126, EV-0134].
- **What agrees.** A first reminder about a day after the lesson, sent by the server, and one reminder a day after it; the icon's steps on the day without a lesson, the 21:00 one seen as it ran; nothing posted by the phone itself on a control install; two freezes held. And the streak saver's evenings: one on each of the three evenings on which this streak could still be kept (12-03, 12-04, 12-05), and none on 12-06 by 21:23, which is what the simulator's count of two freezes gives [observed: EV-0131, EV-0134]. The evening of 12-06 was not over at 21:23, and the first streak saver had come at 22:28, so "none on 12-06" rests on the two before it having come at 20:03 and on that day's payloads, which say no freeze is left and the streak is not frozen [inferred from EV-0134].
- **The reminder did not keep the lesson's hour.** The first one came 24 hours after the lesson, at 03:07:12 [observed: EV-0127]. The next three came at 20:01:35, 20:01:35 and 20:01:34 [observed: EV-0134]. That is 24, 48 and 72 hours, to within a second, after 20:01:34 on 2026-12-03, when the app, woken by the first reconnect, reported the phone's zone and last wrote its own copy of the user [observed: EV-0126, EV-0134]. Our reading is that the server moved its 24 hours to a contact with the app that was no lesson [inferred from EV-0127, EV-0134]. What kind of contact does that is open, and our own data narrows it: an earlier report of the zone, written at 21:30:36 on 2026-12-02, did not move the first reminder off the lesson's time [observed: EV-0128, EV-0127]. On 2026-12-06 the phone confirmed 53 pushes and wrote no user in 13 minutes online [observed: EV-0135], so the reminder of 2026-12-07 would tell a receipt from a write (Q-058). The simulator counts from the last lesson and has 02:37 for all three days. One install.
- **The streak saver did not keep one hour either.** 22:28:34 on the first evening, then 20:03:33 on the next two, each 1 minute 58 seconds after that day's reminder [observed: EV-0131, EV-0134]. Duolingo's stated hour is 22:00 [published: EV-0042]. Three evenings of one install do not give the rule. They do show that the hour is not fixed per user: it moved by two hours and 25 minutes from one evening to the next.
- **The freezes.** The streak saver went to a user holding freezes on all three evenings: with two, with one ("Don't use your last Streak Freeze") and with none ("0 Streak Freezes left") [observed: EV-0131, EV-0134]. That is the rule behind "What streak freezes change" (H-14), now seen three times on one install. No push told the user that a freeze had been used, and none that the streak had ended; every push that did arrive had a lifetime of 28 days, so one with a lifetime shorter than the gap could have expired unseen [observed: EV-0134]. And the server's count of freezes took its second step late: still 1 at 16:21 on 12-05, sixteen hours after the missed 12-04 had ended, and 0 by 20:01 [observed: EV-0134]. When the server books a freeze as used is not known; the simulator books it at midnight.
- **The one-hour copy.** The simulator posts it only for a phone in the arm of the phone's own re-send, while this install, control for that arm, got it from the server: for the two reminders, and for the streak saver as well [observed: EV-0119, EV-0129, EV-0132].
- **What the simulator does not have.**
  - *The repeats.* The server sent each push six times in 80 minutes while the phone was offline: ten notifications by now, the two streak savers of 12-04 and 12-05 among them [observed: EV-0126, EV-0134]. It did not repeat the five pushes the phone confirmed, in the time watched after each: four were received at their first send (two silent re-posts, to 80 minutes; the streak saver of 22:28, for two hours; its re-post, for one hour), so they test only that nothing is re-sent after a receipt [observed: EV-0129, EV-0131, EV-0132]. The fifth is the one real case: the 20:01:34 reminder of 12-06 had been sent five times, the phone confirmed it at 21:10:53, and the sixth send, due at about 21:21:45, did not come while the phone stayed online to 21:23:39 [observed: EV-0134].
  - *A second practice push a day, flagged churn prevention.* On each of the four days, first sent at 16:52, 17:31, 16:21 and 16:59, and on the fourth day a second one at 18:02 [observed: EV-0126, EV-0134]. Four of the five lie within 40 minutes of 17:00, the reminder time this install stores [observed: EV-0118]; whether that is why is not known. With it the server sent two practice pushes on each of the first three days and three on the fourth, each up to six times.
  - *Words that change by the day.* The titles, in the order sent: "Don't skip a day" and "Ready to practice?" (12-03); "READY?" and "Brain break time" (12-04); "I miss you!" twice (12-05); then, on the day after the streak's last evening, a squinting face with "I see you. Do your lesson.", "I'm not above begging" with "Please, please, please do a Spanish lesson", and a push shaped as a message from the character Lily: "You still doing this?" [observed: EV-0126, EV-0134]. Four of them carry a sender's name and avatar: the first "I miss you!" and the three of 12-06 [observed: EV-0134]. That the tone hardens once the streak is gone is our reading of four days on one install [inferred from EV-0126, EV-0134].
  - *What a phone shows when it comes back.* All 53 arrived within five seconds. The phone posted 27 notifications, and what stayed in the shade was the last reminder and the streak saver of the evening before, counting down in red to a midnight a day late, while the app's own copy of the user was three days old and still said a streak of 1 with two freezes [observed: EV-0135].
  - *The zone.* The app queues a change of the user's timezone when the saved one differs from the phone's [confirmed: EV-0125], and the saved user followed the phone twice without the app being opened [observed: EV-0123, EV-0126, EV-0128].

  The repeats, the second practice push and the returning phone are rules since 2026-12-06; the words and the zone are not (next section).

### The simulator after these sends (2026-12-06, Q-054)

The install is now a scenario, `q055-install`: its settings, its one lesson, the two spans in which the phone was off, and the one contact [observed: EV-0118, EV-0119, EV-0126, EV-0127, EV-0134]. The sends themselves are in `findings/sim/observed/q055-install.yaml`, and a test sets the two side by side (`tests/test_sim_replay.py`). Everything in the column "The simulator now" is simulated from the rules named, and is not evidence.

| | The simulator now | The install | |
|---|---|---|---|
| The four reminders | 03:07, then 20:01 on three days (`R-PRACTICE-REMINDER`, with the delay stated as 24 hours and the contact counted) | 03:07:12, then 20:01:35, 20:01:35 and 20:01:34 [observed: EV-0127, EV-0134] | within a minute |
| The churn-prevention push | 17:00 on each of the four days (`R-CHURN-PREVENTION-PUSH`) | 16:52, 17:31, 16:21 and 16:59 [observed: EV-0126, EV-0134] | within 40 minutes; the hour is a stand-in |
| A second one on the fourth day | none | 18:02 [observed: EV-0134] | no rule: one day, cause unknown |
| The re-posts of the first evening | 21:01 twice (`R-SERVER-REPOST-PRACTICE`) | 21:01:18 and 21:01:20 [observed: EV-0129] | within a minute |
| The streak saver | 22:00 on three evenings, none on the fourth (`R-STREAK-SAVER`) | 22:28:34, 20:03:33 and 20:03:33, none by 21:23 on the fourth [observed: EV-0131, EV-0134] | the evenings agree, the hour does not |
| The streak saver's re-post | 23:00 (`R-SERVER-REPOST-STREAK-SAVER`) | 23:28:35 [observed: EV-0132] | off by what the streak saver is off |
| Sends of each push that waited | six, and five for the last reminder | six, and five for the last reminder [observed: EV-0126, EV-0134] | the same |
| The first return of the phone | 12 messages, 2 posts | 12 messages, 2 posts [observed: EV-0126] | the same |
| The second return | 53 messages, 9 posts | 53 messages, 27 posts [observed: EV-0134, EV-0135] | see below |
| A push for a used freeze | 00:00 on 12-04 and on 12-05 (`R-STREAK-FREEZE-USED`) | none; the phone was on and watched at the first of those minutes [observed: EV-0132, EV-0134] | the rule is kept: its time is a placeholder, and a short-lived push could have expired |
| The icon | the 21:00 step on the first evening; nothing while the phone was off | the 21:00 check ran at 21:09:01 [observed: EV-0130] | within ten minutes; the catch-up at boot is not modeled [observed: EV-0124] |

- **The delivery rules reproduce the phone's counts exactly, when fed the send times that were observed.** The ladder of 5, 16, 17, 32 and 80 minutes, ended by the receipt, gives each of the eleven pushes that waited its number of sends, and so 12 messages at the first return and 53 at the second. The posting rule, a delivery is posted unless the one before it was the same notification, gives 2 posts and 27 [inferred from EV-0126, EV-0134, EV-0135; the counts themselves are observed]. That is the strongest agreement in this file: two rules read from one burst each also account for the other.
- **Why the scenario's own run posts 9 at the second return, not 27.** The 27 came from interleaving. On two days the reminder and the streak saver were first sent two minutes apart, so their repeats alternated and each was posted five times; on the last day the two churn-prevention pushes overlapped the same way [observed: EV-0134, EV-0135]. The simulator's streak savers go out at 22:00, after the reminder's last repeat, and it has no second churn-prevention push. Its 53 messages are a coincidence: six sends of the push for a used freeze stand where the six of that second push were.
- **What was left without a rule, and why.**
  - *The streak saver's hour.* 22:28, then 20:03 twice, each of those 1 minute 58 seconds after that day's reminder [observed: EV-0131, EV-0134]. Two readings fit the last two evenings equally: the streak saver follows the reminder, or both count from the same contact. This install's streak has ended, so it will send no fourth. The rule keeps Duolingo's stated 22:00 [published: EV-0042], and the test records the three evenings as disagreements.
  - *The second churn-prevention push.* One day, the day after the streak's last evening [observed: EV-0134]. The next reconnect may show whether it came again (Q-058).
  - *Which contact counts.* The scenario lists the one contact that fits, at 20:01 on 2026-12-03 [inferred from EV-0126, EV-0134]. An earlier report of the zone did not move the reminder [observed: EV-0128].
- **What the rules add for other users.** The churn-prevention push and the server's re-post are behind two new profile keys, which are dimensions of the matrix, because who gets them is not known. With both on, the largest number of notifications a combination is shown rises on every timeline, for example from 51 to 84 on the 12 days of the at-risk timeline, and the distinct transcripts go from 7,840 to 30,880 on four of the six timelines (`findings/longitudinal/matrix.md`, now 21 dimensions; the numbers of 2026-12-06, superseded in the next point). That is what the rules imply if every user is treated as this install was, which nothing shows. The numbers in the earlier sections of this file are those of the matrix with both keys off, and they still hold for those combinations.
  - **Since Q-045 (2026-12-08) those numbers are 48 to 68 and 4,000 to 11,680.** Read as raw instructions, the phone makes its own one-hour copy only when the payload leaves the re-send to it, and cancels it when the payload says `backend` [confirmed: EV-0156]. The simulator ties the server's re-post to a payload that says `backend`, as on our one install, so in it the re-post and the phone's copy no longer add up for one user; that the server never re-posts a push it left to the phone is not known [inferred from EV-0126, EV-0129, EV-0156]. Outside the targeted treatment the phone's copy now covers every account from the first day [confirmed: EV-0156]. The 23:50 copy follows only the phone's one-hour copy posted before 23:00 [confirmed: EV-0155], so it adds nothing at the stated 22:00 [inferred from EV-0155 and the stated hour]; at the 20:03 of two of our install's three streak savers it would follow [inferred from EV-0155, EV-0134]. Both counts come from `findings/longitudinal/matrix.md` as regenerated, the 48 and the 4,000 from the same code with the two keys pinned off.
- **What the rules expect of the days not yet read** (simulated, for the reconnect of Q-058; written before it):
  - at 22:10 on 2026-12-06, one hour after the second return, a silent re-post for each practice push and streak saver that had arrived, each sent six times to the phone that was off again (`R-SERVER-REPOST-PRACTICE`, `R-SERVER-REPOST-STREAK-SAVER`). That the server repeats a silent push is assumed, not seen
  - on 2026-12-07 and 2026-12-08, a churn-prevention push at about 17:00 and a reminder at 20:01, or at 21:10 if the second return counted as a contact
  - on 2026-12-09, the seventh day without a lesson, the stop notice at the reminder's minute and no churn-prevention push (`R-REMINDER-STOP-NOTICE`); nothing after it; no streak saver
  - in all 78 messages by 2026-12-09. If the second churn-prevention push of 2026-12-06 repeats daily it is about 100, which is Firebase's limit [published: EV-0133]. So the queue may be dropped a day or two earlier than the estimate of 2026-12-11 that was made without the re-posts.

### The clock-run pilot (2026-12-06, Q-042)

One run on the yes install, from the snapshot of 22:07 on 2026-12-03, with the network off and the clock moved forward through three days in 14 minutes of real time. The method's findings are in Part 1 above; the full account is in `findings/android/README.md` ("The phone by itself, three days offline").

- **The phone posted nothing by itself** in three days without a network: no notification, no channel [observed: EV-0137]. On this install every notification so far followed a push.
- **It changed the icon six times, and the widget with it,** by its own count of the streak: frozen on the first night, a streak-saver icon at 21:00 on each evening, the streak dropped on the third night, with the widget saying "Ignoring me?" [observed: EV-0137]. The server's pushes to the same install kept the streak frozen through the same two days [observed: EV-0134].
- **It removed the old reminder itself,** at its third 04:00 clean-up [observed: EV-0137]. The code's rule is 48 hours since the post, for any notification of the app [confirmed: EV-0138].
- **The control.** The same icon alarm, after a hop to five seconds past its time, was still pending 8 minutes later; after a second hop to one minute before its window's end, Android delivered it at that end, and the app did what it had done after a hop: a frozen icon again (another draw from the same family), the same next check, the same workers [observed: EV-0141]. One alarm, one run.

For the simulator this gives three things to hold against a `clock-run` scenario (Q-050): what the phone shows on its icon by day, no post without a push, and a notification leaving at the first 04:00 that comes 48 hours after its post. The first of the three is not a rule yet: how the phone knew of the freezes was not read (Q-045). (As of 2026-12-06; the icon rules changed on 2026-12-08, "The clock runs in the simulator", below.)

### The simulator beside the pilot (2026-12-07, Q-050)

The pilot's install is a scenario now, `clock-run-pilot`, and what the phone did in the pilot is data, `findings/sim/observed/clock-run-pilot.yaml`. `tests/test_sim_clock_run.py` sets one beside the other, as `tests/test_sim_replay.py` does for the real sends. For this the simulator learned a second kind of span, `no_network`: the phone is on and decides for itself, and a push waits as it does for a phone that is off. No rule was changed.

- **Where the two agree.** The pilot's phone posted nothing [observed: EV-0137]. The simulated phone posts nothing in the three days, and nothing the server sends arrives; that follows from the scenario's profile, which sets the streak alarm's arm to control, as the install stores it, and the phone's own reminder off, a flag not found on the install, so it tests little [inferred from EV-0119]. The simulator's 21:00 rule gives the streak-saver icon on the second and the third evening [confirmed: EV-0102, EV-0103], and the phone showed one on both, at the end of the alarm's window [observed: EV-0137]. That the two match is simulator output, so it is inferred, not observed [inferred from EV-0137].
- **Where they disagree** (as of 2026-12-07; the first and third changed on 2026-12-08, "The clock runs in the simulator", below). Each of these is written into the observed file with its reason, and a rule change that removes one fails the test until the file is brought along.
  - The frozen icon came at the check after the first midnight [observed: EV-0137]. The simulator has it at 12:00.
  - On the second morning the phone showed an icon for an inactive user [observed: EV-0137]. The simulator keeps one count of the streak, which a freeze holds at 1 that day, and has the frozen icon again. The phone's own streak method reads 0 from the first night and has no term for freezes [confirmed: EV-0139]. Yet the frozen icon of the first night is drawn only on the path for a live streak, where a repaired-streak record can stand in for the count [confirmed: EV-0157], so something kept that path that night which was not read [inferred from EV-0139, EV-0157].
  - On the fourth day the phone set every launcher alias back to default after midnight and ran a lost-streak check at 21:00 [observed: EV-0137]. The simulator has no rule for the icon of a streak of 0.
  - The reminder left the shade at the app's third daily clean-up [observed: EV-0137], which cancels what was posted more than 48 hours before [confirmed: EV-0138]. That the clean-up made this cancel is read from its timing, since no cancel call was hooked [inferred from EV-0137, EV-0138]. The simulator keeps no shade, so this has no rule.
- **Not built, on purpose.** A rule for the check after midnight, a count of the streak that is the phone's own, and a shade would each be drawn from three days of one install. The lapse to day 30 comes first (Q-050's next slice), and the method that picks the icon is unread (Q-045).

### The lapse to day 30, and one open (2026-12-07, Q-050)

One run on the yes install, from the same snapshot as the pilot, with the network off: 30 days in 41 hops and 17 minutes, every stop named by the stepper; then one open of the app on day 31 and eight more days in 23 hops. The full account is in `findings/android/README.md` ("The phone by itself, a month offline").

- **The phone posted nothing by itself in 30 days,** and nothing after the open either [observed: EV-0145, EV-0147]. Offline no push came for a copy to follow and no streak alarm was set, so this says only that the phone's own reminder did not fire [inferred from EV-0119, EV-0155, EV-0156].
- **The icon has a week.** A frozen icon on the first night, streak-saver icons at 21:00 while the streak could still be saved, then three evenings of the same icons for a streak that was gone, each undone after midnight. The check after the seventh midnight set no alarm, and the app held none for the 24 days that followed [observed: EV-0145]. The condition is in code that did not decompile [confirmed: EV-0144]. (Read on 2026-12-08 in jadx's fallback mode: six days after the app last came to the foreground [confirmed: EV-0157].)
- **An open starts the week again.** One open on day 31, with no lesson and no tap, brought the screen "Am I dreaming? You came back!", a lost-streak alarm for that evening and seven more evenings of icons, and then silence again [observed: EV-0147].
- **The widget counts the days away, offline, to day 37 in what was seen.** "5 days abandoned", "1 week without you", and with an open later "33 days without you" and "37 days waiting for you" [observed: EV-0146, EV-0147]. On day 31, an odd day on which the rule below gives a count, the card showed no words [observed: EV-0146]. The card builder that was read shows the count in weeks on every seventh day and in days on 3, every fifth and odd days above 3, with words drawn from six ("waiting for you" comes from another), and has no last step [confirmed: EV-0142]; whether that builder decides the card is open (next sentences), so "without an end" holds for that builder only. Who decides the card is open: the app had saved a timeline of cards from the server, with an expiry stamp that has no zone (read as UTC it ran out before the run began, read as local time after the first night), and no reader of it was found; the card builder that could be read takes only what the phone has saved [observed: EV-0146; confirmed: EV-0143]. So the phone may build every card itself, or play the server's timeline until it runs out (`findings/android/README.md`, "Who decides the card").
- **The phone used up the freezes by its own count:** "Unfreeze your streak!" on the first night, "No streak freezes!" on the second, no streak from the third, while its saved user said two freezes throughout [observed: EV-0146]. The server's pushes went from two freezes to one to none over the same days, but said none only from 20:01 on 12-05, after the card had said none at 01:36, and one at 16:21 that day [observed: EV-0126, EV-0134]. Where the card's count comes from was not found (Q-045).
- **The 48-hour clean-up ran at its own hour:** the reminder left at 04:00 on the third morning, 55 hours after its last post [observed: EV-0145], by the code's rule [confirmed: EV-0138].
- **A limit found in the run.** The widget's hourly update from Android does not move with a hop, so the card stood still from day 7 to day 30 in the screenshots. One update given by hand on day 31 produced a new card with the count at 31 [observed: EV-0146]. The limit is now in Part 1.

For the simulator this run speaks to the three rules the pilot left undecided, and they are still not built (Q-050's last slice):
- The icon's check after midnight is read in the code [confirmed: EV-0102] and now seen in two runs, with the frozen icon at that check and not at 12:00 [observed: EV-0137, EV-0145].
- The phone's own count of the streak is the freezes held set against the days missed [inferred from EV-0146]. The simulator's freeze ledger covers the same two days, so its one count agrees with the phone on these days; what differs is the icon of the second morning, an inactive one on the phone in both runs [observed: EV-0137, EV-0145].
- A shade with the 48-hour clean-up has a clean observation now, at 04:00 [observed: EV-0145]. A rule for the icon's week (seven days from the last lesson or open) and for the widget's count would be new.

### A tap, and the install that said no (2026-12-08, Q-050)

Three runs with the network off (the third from 0.5 seconds after the load, while the clock was still the real one [observed: EV-0150]), on two installs of one build on one emulator, the clock moved in hops: the yes install after one tap on its reminder, 8 days and 6 hours of clock in 23 hops; the no install's first week untouched, 18 hops; and the no install opened 6.7 and 14.7 days after its two asks, with 16 hops between. The full account is in `findings/android/README.md` ("A tap on the reminder, made offline", "The phone by itself after a tap, and on the install that said no").

- **A tap on the reminder starts the lesson screen, in one tap offline.** Android started the app's launch activity with a small trampoline on top, and two seconds later the app started `SessionActivity` by itself. Offline that screen closed at once and left the home path under "YOU ARE OFFLINE" [observed: EV-0148]. That it is the lesson screen is read from its name; its extras were not read, and what it would show online was not seen [inferred from EV-0148]. The shade emptied at the click, and the streak-saver icon stayed on [observed: EV-0148].
- **The icon's week counts from the last open.** After the tap the icon went on one day longer than in the run without it: the last evening icon on 12-09 and no alarm from the midnight of 12-10, where the lapse had 12-08 and 12-09 [observed: EV-0145, EV-0149]. In five legs on two installs, once the streak was lost, the icon ran through the sixth day after the last open, and the next check set no alarm; where the last open was the lesson's, the lesson day itself had none [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. That the count starts at the last open is our reading of five legs; read as raw instructions, the code counts from the last time the app came to the foreground, with a second path from the last day the streak was extended [confirmed: EV-0157]. Whether the tap is the only cause of the extra day is inferred: one tap, against one run without it.
- **The icon needs no permission.** The install that declined both asks had nearly the same week as the one that accepted (the second morning differed, an inactive icon on one and a frozen one on the other): the three steps at 12:00, 18:00 and 21:00 on the day after its lesson, frozen icons after the first two midnights, three evenings of streak-saver icons for a streak that was gone, then no alarm [observed: EV-0151; the yes install: EV-0145]. It posted nothing, and Android's permission stayed not granted [observed: EV-0151].
- **The sign-up's five "unhinged" timers fired and showed nothing** on that install, at the next two midnights and 1, 3 and 7 days after the first launch [observed: EV-0150, EV-0151].
- **Two opens of the no install, offline, brought no ask for notifications.** At 6.7 days: the plain home path. At 14.7 days: "Welcome back! It’s so good to see you again!" with a mini review, then the profile ask of the sign-up again, then the home path [observed: EV-0150]. The code's home message for notifications that are off may have been due at both: its lambda needs more than 5 days since the last such dialog and a 3-day cooldown, which the opens, 6.7 and 14.7 days after the asks, met if no such dialog came after them; the stored instant was not read [confirmed: EV-0109, EV-0158 for the gates]. Its first test is that Android reports notifications as off (`cit.d.a()` is `areNotificationsEnabled`), which held on this install, where the permission was never granted [confirmed: EV-0158; observed: EV-0112]. Its other terms were not read on the install (`user.P0`, the dialog's hidden flag, the cooldown's record, the add-phone clause). So "due" is inferred [inferred from EV-0109, EV-0158]. It did not show; two opens offline cannot say whether it needs the server, whether an unread gate failed, or what happens online.
- **Two limits found in the runs,** both now in Part 1: no lesson started offline on the yes install, in one try (the no install was not tried) [observed: EV-0148], and a snapshot saved online takes the present clock at a load [observed: EV-0150].

For the simulator (Q-050's last slice):
- The icon's week has five legs now and one reading that fits them all: the day of the last open and six more. An open is an event the simulator already has (a contact without a lesson is another); the rule would count from it.
- The icon chain runs with notifications off. In the rules it must not hang on the permission.
- The day after a lesson has its 12:00 and 18:00 steps on a device now, as the rules have them from the code [confirmed: EV-0102]; the frozen icon came at the check after midnight in all four runs that had a freeze [observed: EV-0137, EV-0145, EV-0149, EV-0151].
- An active day was not seen and cannot be in a clock run. The simulator's rules for the days with a lesson stay on the code and on the sign-up's one lesson.

### The clock runs in the simulator (2026-12-08, Q-050)

The five runs are three scenarios and three observed files, and `tests/test_sim_clock_run.py` sets each scenario beside its file, as `tests/test_sim_replay.py` does for the real sends (`findings/sim/README.md`, "What the clock runs added"). No device was used for this.

- **Where the simulator and the phones agree.** Neither install posted anything without a network [observed: EV-0137, EV-0145, EV-0147, EV-0149, EV-0150, EV-0151], and neither does the simulated phone, which follows from the scenarios' profiles (the phone's own reminder off, the streak alarm's arm control). Of the 38 icon checks in the observed files (the pilot's days counted once with the month's run), 37 have their simulated event: within 61 minutes for a check at a full hour, which the runs delivered at the end of its window, and within 90 minutes for a check after midnight, where the phone draws a minute in the hour after midnight and the runs hopped to the window's end. Where a phone held no alarm, the simulated phone does nothing. A match between the simulator and a device is simulator output, so it is inferred, not observed; and the two changed rules below were written from these same runs, so this agreement is a fit, not a test [inferred from EV-0137, EV-0145, EV-0149, EV-0151].
- **Two rules changed, each tested first:**
  - The frozen icon comes at the check after midnight, at a stand-in minute of 00:30, and no longer at 12:00 [observed: EV-0137, EV-0145, EV-0149, EV-0151]. In the code the frozen icon is drawn before 21:00 when yesterday's day summary is frozen and not extended [confirmed: EV-0157].
  - Once the streak is lost, a streak-saver icon comes at 21:00 through the sixth day after the last open of the app, then nothing until the next open [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151; the rule inferred from them]. In the code the week ends six days after the app last came to the foreground [confirmed: EV-0157]. An open with no lesson counts as much as a lesson, so a scenario now lists its opens, and a tap on a notification is one.
- **What the change does to the outputs.** Every Android scenario with a lapse gains the lost-streak evenings. In the rules the frozen icon now also reaches a learner who practices later that day, since it comes before any lesson. The lifecycle model's dormant state is no longer empty: an open after 31 days brings seven evenings of icons (`findings/flows/lifecycle.md`). The matrix's counts of distinct transcripts and of notifications shown did not change, because the new rule reads only the freeze dimensions, which already split the groups, and an icon is not a notification shown. The numbers the report cites stand.
- **One disagreement is named in the file.** After the second midnight without a lesson, the yes install without the tap showed an icon for an inactive user in both its runs, which are one state twice, from one snapshot [observed: EV-0137, EV-0145]. The simulator's second freeze keeps the frozen icon, as the two other runs showed it: the same snapshot after the tap, and the no install, which was not opened either [observed: EV-0149, EV-0151]. The method that picks the icon was read on 2026-12-08 in jadx's fallback mode: the frozen icon needs a live streak, by the saved end date or a repaired-streak record, and yesterday's day summary frozen and not extended [confirmed: EV-0157]. Which of those records differed on that snapshot was not read; the tap is the one visible difference between its runs [inferred from EV-0145, EV-0149, EV-0157].
- **Kept as data, not as rules:** the widget's count of days away, the shade's clean-up after 48 hours, the screens at an open and the sign-up's timers for a streak of 0. Each is in the observed files with the reason it has no rule (`findings/sim/README.md`).

### Still open

- Two readings the clock runs left to the code, read on 2026-12-08 (Q-045). The icon's week counts from the last time the app came to the foreground; the one writer of that time found is a task that runs when the app comes to the foreground [confirmed: EV-0157]. That a push that wakes the app in the background does not restart it is inferred: other writers were not searched, and a second path counts from the last day the streak was extended [inferred from EV-0157; not tested]. The second morning's icon reads the streak's end date, with a repaired-streak record that can stand in for it, and yesterday's day summary, and no count of freezes [confirmed: EV-0157]; which of them differed on the install that showed an inactive icon was not read, so that disagreement stays.
- What a clock run could not reach: an active day, and the control arm's ask at a lesson's end. Both need a lesson on an install that is online on the real clock. The no install's asks are more than three days old by now, so one lesson on it would test for that ask (Q-040).
- The fifth to eighth day without a lesson on the same install (Q-058): whether the pushes stop after the seventh day, as Duolingo says; whether the daily reminder stays at 20:01:34 or moves to 21:10, the minute of the second reconnect; and whether a streak saver came later on 2026-12-06. One more short reconnect reads it from Firebase's queue. No slice waits for it.
- What moves the reminder's and the streak saver's hour, when the server books a freeze as used, and what picks the day's words: the server's own rules, seen only from outside. What could be made a rule from one install is one, labelled inferred; the rest is recorded as a disagreement (the section above).
- A browser's web pushes and a test inbox for email have not been started.
- What follows the stop beyond three weeks of email: the seasonal campaigns, the prompts to friends, and whatever restarts the reminders (Q-055).
