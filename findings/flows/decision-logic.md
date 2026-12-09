# Decision logic (D4)

Questions: Q-071, Q-053, Q-056. Version 1, 2026-12-02; version 0 was written 2026-11-30.

This file models who decides what is sent, and how: whether to send, when, which copy, and when to stop. Version 0 rests on public statements (P1, extended on 2026-11-30 by four more sources), on Duolingo's own public dataset (Q-053), on the web client's code (P2) and on the default settings of a new web user (Q-021). Version 1 adds the Android client: the code of 6.106.7 (P3, `findings/android/README.md`) and the simulator's combination matrix (Q-056, section 5). iOS is still read from public sources only (`findings/ios/README.md`).

The dataset is the log behind Duolingo's 2020 bandit paper [published: EV-0005]. The numbers below come from one of its six files: 36.5 million practice reminders sent over 15 days in 2019 or 2020, about 42% of the training rows [published: EV-0033]. A number marked `published` is a count in that file. A reading marked `inferred` is ours. The file has no user id, no activity log and no timezone, so every reading about users is indirect.

## 1. Who decides: client or server

| Surface | Decision | Label |
|---|---|---|
| Practice reminder, 2020 | A server-side notification service builds the eligible templates and picks one. | published: EV-0003 |
| Web push | The server. The service worker shows the title, body and icon that the push payload carries, and only falls back to a fixed line when they are missing. | confirmed: EV-0034 |
| Android | Both. The server sends each push and writes its words. The phone reads the push's type, holds some pushes back, and adds a layer of its own: copies an hour later, a last streak saver at 23:50, the streak alarm, the icon, and possibly a practice reminder of its own (section 5). | confirmed: EV-0066, EV-0067, EV-0068, EV-0069, EV-0078, EV-0080; the one-hour copy inferred from EV-0079, EV-0110 |
| Android, repeats of a push | The server, on the one install we watched. With the phone offline it sent each of two pushes six times in 80 minutes, and the payload names the backend as the driver of re-sends. The phone showed the first of each and nothing for the repeats, and set no copy of its own. Three later pushes that the phone confirmed within seconds were not repeated. | observed: EV-0126, EV-0129, EV-0131 |
| Android, the copy one hour later | The server, on that install. One hour after the phone reported a push as received, the server sent a silent push of the type `remove_and_resend_silent`; the phone took the showing reminder down and posted it again, with an alert. The code also holds a one-hour copy scheduled by the phone. Read as smali, the phone makes it only when the payload leaves the re-send to it; this install's payloads said `resend_driver: backend`, and with that the phone cancels its own. So a user gets the phone's copy or the server's, not both. | observed: EV-0119, EV-0126, EV-0129; the phone's own copy confirmed: EV-0155, EV-0156 |
| The user's timezone | The phone reports it. The app queues a change when the zone saved on the user differs from the phone's; on the one install we watched, the saved user followed the phone twice with the app never opened, and the pushes received carried the zone the phone had been on (`findings/android/README.md`, "What the phone tells the server about the user's day"). That the server times its sends by that zone is likely and not shown. | confirmed: EV-0125; observed: EV-0123, EV-0126, EV-0128 |

## 2. The practice reminder

The reminder is modeled as three stages: decide whether and when to send, build the set of eligible templates, pick one [inferred from EV-0003; H-09].

### 2.1 Whether and when to send

What Duolingo has said:
- A reminder goes out every day [published: EV-0020]. It is sent 23.5 hours after the user practiced the day before. Duolingo's retention PM said so in 2024, and its VP of Growth gave the same number in 2017 [published: EV-0042, EV-0043]. The CEO says 24 hours [published: EV-0004].
- The stated reason: the time of yesterday's practice is the best predictor of when the user can practice today. More complex timing logic was tried, and "what always wins is 23 and a half hours" [published: EV-0042].
- Duolingo used to let users set the reminder time, and moved to this rule [published: EV-0042]. The settings still hold a reminder time, and a "smart scheduling" switch overrides it [published: EV-0022]. The one new web user we created had that switch on and the time at 17:00 [confirmed: EV-0047].

What the 2020 data shows:
- **Reminders repeat at the same clock time.** 77.4% of reminders came within half an hour of exactly one day after the same user's previous reminder, and the middle of the distribution lies within 1.5 minutes of it [published: EV-0033].
- **The time moves for users who are active.** 16% of reminders came at a gap that is off the daily grid by more than that. Those reminders were followed by a lesson within two hours 22 to 23% of the time. For reminders exactly one day after the previous one, the rate was 5.9% [published: EV-0033]. So a fixed send time goes with a user who is ignoring reminders, and a moved send time goes with a user who is practicing. That is what a delay counted from the last practice predicts [inferred from EV-0033, EV-0042].
- **Days are skipped for users who practice.** 1.8% of reminders came exactly 2 to 6 days after the previous one, and 33 to 38% of those were followed by a lesson [published: EV-0033]. The likeliest reading is that no reminder was sent on the days in between, because the user had already practiced [inferred from EV-0033]. No source states that rule.
- **One hour of the day dominates.** For UI languages whose speakers sit mostly in one timezone without daylight saving, the 17:00 local hour holds 21.7% of reminders (Japanese) and 16.2% (Turkish). The hours from 18:00 to midnight together hold 8.1% and 10.5% [published: EV-0033]. This assumes that the dataset's day 0 starts at midnight UTC. The 2024 settings screenshot shows a reminder time of 5:00 PM [published: EV-0022], and the server gave the one new web user we created a reminder time of minute 1020 of the day, which is 17:00 [confirmed: EV-0047]. So the 2020 peak is most simply read as the users who were on the default time [inferred from EV-0033, EV-0047].
- **The evening was nearly empty.** Practice reminders after 18:00 local were rare in 2020 [published: EV-0033]. Either few users had a late send time, or reminders were confined to the day. The second reading would leave the late evening to the streak saver, which goes out at 22:00 [published: EV-0042; inferred; H-17, to test in Q-033 and Q-055].

What our own install shows (one new trial user on Android, one lesson, the day after it; `findings/android/README.md`, "A received push, end to end"):
- **The first reminder was sent 24 hours after the lesson, to within two seconds** [observed: EV-0127]. That is the CEO's number, not the 23.5 hours of the two other statements [published: EV-0004, EV-0042, EV-0043]. It is one reminder to one user with one lesson, so it cannot tell "24 hours after the last practice" from "at the clock time of yesterday's practice". Whether the half hour belongs to users with a history, or is no longer the rule, is open until more reminders of this install have been timed (Q-055).
- **A push the phone does not confirm is sent again; one it confirms is not.** With the phone offline, the server sent the same reminder again 5, 16, 17, 32 and 80 minutes after the first, with a retry count from 0 to 5 in its tracking fields, and a second push 13 hours 45 minutes later got the same six sends at the same gaps [observed: EV-0126]. The sends ended after the sixth without any receipt, so it is a schedule of up to five repeats. Three later pushes arrived while the phone was online and were confirmed within seconds, and none was repeated [observed: EV-0129, EV-0131]. That a receipt ends the repeats is the plain reading of the two cases [inferred from EV-0126, EV-0129, EV-0131].
- **A second practice push was sent that day,** flagged as a churn-prevention extra, at 16:52 EST, which is 21:52 in GMT, the zone the user record held [observed: EV-0126, EV-0127]. That is 7 minutes before 17:00 on the phone's own clock, the reminder time the install stores, and 7 minutes before 22:00 in the record's zone; one day cannot tell which hour it belongs to.
- **The streak saver came at 22:28:34 on the phone's clock,** on the first evening without a lesson, as a push of its own type [observed: EV-0131]. Duolingo names 22:00 [published: EV-0042]. The user held two freezes, so a held freeze did not keep it back that evening (H-14). No streak saver had been sent on the evening of GMT, while the user record said GMT: it would have been kept and delivered, since this one carries a lifetime of 28 days [observed: EV-0126, EV-0131]. The streak's own record named the phone's zone the whole time [observed: EV-0127]. So the streak saver's evening is probably counted in the streak's zone, not in the user record's; by the time it was due both were the same, so this is a reading [inferred from EV-0127, EV-0131].
- **One hour after a delivery the server posts the reminder again** (section 1), keyed to the phone's own receipt [observed: EV-0129].

### 2.2 When to stop

- The CEO said 5 days without practice in 2022 and 7 days in 2023 [published: EV-0020, EV-0004].
- **In 2025 the retention lead said seven.** "We send a series of seven notifications for each day that you don't use the app", and "at seven days, we turn off our practice reminder notifications", because the value of reaching out again is "significantly lower" by then, and "even by day seven, the efficacy has dropped significantly" [published: EV-0050]. That makes two statements for seven days against one for five. What is turned off is the practice reminder, which he calls "our most powerful notification". He does not say that everything stops [published: EV-0050].
- **In the 2020 data a run of daily reminders ends after six.** Count, for each reminder, how many earlier reminders precede it in an unbroken chain of exact one-day steps. Reminders with 5 earlier ones are 6.5% of the file. Reminders with 6 earlier ones are 1.1%, a drop of 83% [published: EV-0033]. Before that the count falls by 13 to 20% per step, except for one step, from 3 to 4 earlier reminders, where it halves [published: EV-0033].
- Six reminders followed by a stop notice on the seventh day would agree with "seven days", if the notice is not one of the bandit's templates and so is not in the file [inferred from EV-0033, EV-0004]. The simulator uses 7. The halving after the fourth reminder may be a group of users with a shorter limit. That is untested.
- **The response decays while a run lasts.** A lesson followed within two hours for 17.4% of the first reminders of a run, 9.4% of the second, 5.2% of the third, and 3.0 to 3.7% of the fourth to sixth [published: EV-0033]. By the fourth day of silence a reminder does a fifth of what the first did. That is the case for stopping [inferred from EV-0033].

### 2.3 Which templates are eligible

- Of 12 template codes, nine are eligible for 98.5% of reminders: these are the general-purpose templates [published: EV-0033].
- **Template A** is eligible for 34% of reminders. It is eligible for 91% of the first reminders of a run and for 3 to 12% of the later ones [published: EV-0033]. So its condition holds for users who were just active and is lost after a missed day, which fits a streak condition such as the published "streak of 3 or more days" [inferred from EV-0033, EV-0003].
- **Template C** is never eligible together with any other template. It makes up 1.45% of reminders, and 39% of them were followed by a lesson [published: EV-0033]. It behaves like a separate notification that is logged with the bandit's data, not like one of its arms [inferred from EV-0033].
- Template I never appears in this file, and no template is tied to a day of the week in it [published: EV-0033]. The "Mondays only" rule of the 2020 blog post is not visible here [published: EV-0006].

### 2.4 Which template is sent

- In 2020 a bandit chose among the eligible templates by softmax over a score, and lowered the score of a template sent recently to the same user [published: EV-0003]. The details and the parameters are in `findings/prior-art.md` section 1.1.
- Today's Android push carries its finished words. The app takes the title and body from the payload, and only a practice or resurrection push with an empty title gets a local one [confirmed: EV-0067, EV-0080]. So the choice of copy is the server's (`findings/android/copy-templates.md`).

## 3. Other notification types

| Type | What is known about the decision | Label |
|---|---|---|
| Streak saver | Sent at 10 at night to users whose streak has not been extended that day. On Android it arrives as a push of type `streak_saver`, which the phone ignores if it arrives before 20:00. | published: EV-0042, EV-0013; confirmed: EV-0068, EV-0069 |
| Stop notice | The last reminder before the stop (section 2.2). Who sends it is not stated. Our reading is the server: the Android app holds none of its words, and it knows a push kind named `passive_aggressive`, the word the CEO uses for this notice. The app treats that kind as a sibling of the practice reminder, and a tap on it starts a practice session. The reading rests on a name. | published: EV-0004, EV-0020; the sender inferred from EV-0020, EV-0121 |
| Web push | Payload-driven (section 1). Which types are sent over it is unknown. | confirmed: EV-0034 |
| Weekly progress email | A weekly comparison of this week with the last. It keeps going in the first few weeks after a user is lost, with copy written for a slow week. A learning system picks the copy, for email as for push. | published: EV-0050 |
| Practice-reminder email | Sent to a new signup who did no lessons on most days of the first week, in the owl's voice, then a "last reminder" email on day 7 or 8. | published: EV-0052, EV-0053 |
| Seasonal and year-end outreach | Campaigns at back-to-school time and at New Year, and a Year in Review that also reaches people who used the app for a few days. | published: EV-0050, EV-0058 |
| Friend win-back | An active user is prompted to bring back a friend who has been gone for months. Duolingo calls it one of its best-performing win-back campaigns. | published: EV-0050 |

### 3.1 After the practice reminders stop

Version 0 of this file had nothing here. Two research passes on 2026-11-30 changed that. None of it has been seen first-hand.

| Days since the last lesson | Channel | What | Label |
|---|---|---|---|
| 1 to 6 | push | One practice reminder a day | published: EV-0050, EV-0020 |
| 7 | push | The practice reminders are turned off, with a notice | published: EV-0050, EV-0004 |
| 1 to 7 or 8 | email | A reminder email on most days, then a "last reminder" email. Two logs of new signups who did no lessons, from 2024 and 2026 | published: EV-0052, EV-0053 |
| 9 to 20 | email | In the 2024 log the reminder emails came back three days after the stop email. A second stop email came on day 18, and the reminders came back after one day | published: EV-0053, one log |
| "the first few weeks" | email | The weekly progress email | published: EV-0050 |
| weeks to months | a prompt to the user's friends | "Get them to come back." One user reports such notifications every few weeks, about a friend who had been inactive for two and a half years | published: EV-0050; EV-0060 is one anecdote |
| set times of the year | not stated | Back to school, New Year, the Year in Review | published: EV-0050, EV-0058 |
| once, June 2026 | in the app; how users were told is not stated | Streak Revival: a lost long streak could be earned back with three lessons, and more than 15 million learners did | published: EV-0059 |

What this adds up to:
- **The stop is a stop of one type on one channel.** The push reminder ends on day 7. Email continues, and by one log even the reminder emails resume [inferred from EV-0050, EV-0053].
- **After the stop the sender changes.** First the owl by email, then the calendar, then the user's friends. The retention lead gives the reason for the last: "It's not Duolingo saying, 'Hey, David, come back.' It's Jackson saying, 'Hey, come back and learn with me.'" [published: EV-0050].
- **The channel changes for a stated reason.** An email has room for a progress report, and it reaches a user who may have uninstalled the app, which a push cannot [published: EV-0050].
- **Email has its own stop, and it is softer.** Both logs show a "last reminder" email after about a week. In the one log that runs longer, the reminders return after three days, and after a second stop after one [published: EV-0053]. Whether push reminders ever return without a lesson is not stated anywhere.

A third-party reading of the Android app's code, published on 2026-11-28, claims more: an app icon that changes after 1, 3 and 7 inactive days, a reminder that is posted again after an hour if it was not opened, and a second streak saver at 23:50 in an experiment [published: EV-0051]. The author tested nothing on a device and names no classes. These are leads for the static sweep (H-19 to H-23 in `prior-art.md`), and nothing in this file relies on them.

## 4. Volume

- Raising the number of notifications needs strong justification and the CEO's approval [published: EV-0013].
- The streak sends two notifications a day at most: the practice reminder and the streak saver [published: EV-0042].
- On Android the phone adds to those two. In the simulator, a day the streak is at risk can bring seven notifications, and every phone extra on at once brings two to four times what the server's rules send (section 5) [inferred from EV-0042, EV-0077, EV-0078, EV-0080, EV-0085].
- Duolingo's VP of Product says the company does not "send tons of push notifications to our users every day", and invests in the streak instead [published: EV-0045].
- No overall number per day is public.

## 5. Android: who decides each chain, and on what (Q-056, Q-057)

This section comes from the code of 6.106.7 (P3) and from the combination matrix (`findings/longitudinal/matrix.md`). The matrix replays the rules read in the code for every combination of 19 dimensions: settings, phone, experiment arms, per-user values, since Q-057 the streak freezes a user holds, and since Q-051's third slice whether the user can be reached by email. The email dimension changes only the email rules (section 6), so "the 18 dimensions" below are the others. Since 2026-12-06 the matrix has two more, read from the real sends to one install (the server's re-post after an hour, and the practice push flagged churn prevention): 21 in all. This section's numbers are for both switched off, as they were computed; what the two add is in `findings/longitudinal/README.md`, "The simulator after these sends". Its numbers, chain by chain, are in `findings/longitudinal/README.md`. The matrix is simulated, so the table cites the evidence of the rules.

| Chain | Who decides | What decides it | Label |
|---|---|---|---|
| Practice reminder | The server sends it as a push. The phone holds back a repeat, or a push meant for another day. | The permission. Smart scheduling sets the time: 23.5 hours after the last session, or 17:00. The 2-hour response rate sets only whether it vibrates (0.3 or less), as does a lost streak on the third to sixth day away. | published: EV-0042, EV-0043; confirmed: EV-0068, EV-0106, EV-0110 |
| Its one-hour copy | The phone, if the push is still showing and the payload leaves the re-send to the phone | The server's choice of driver (the `server_repost` dimension), then the targeted re-send arm: outside it every type, inside it 15 types once the account is over 14 days old. Smart scheduling moves it with the push. | confirmed: EV-0155, EV-0156; the link from the server's arm to the payload inferred |
| Stop notice | Probably the server, as a push of the kind `passive_aggressive` (section 3). The simulator keeps the sender as unknown. | The seventh day away. Smart scheduling sets its hour. | published: EV-0004, EV-0020; the sender inferred from EV-0020, EV-0121 |
| Streak saver | The server sends it as a push at 22:00. The phone ignores one that arrives before 20:00. | The permission, and a streak alive and not yet extended | published: EV-0042; confirmed: EV-0068, EV-0069 |
| Its copies | The phone | The driver and the targeted re-send arm (one hour later), and the saver-window arm (23:50, only after a one-hour copy that came before 23:00, so never for a streak saver at 22:00) | confirmed: EV-0078, EV-0155, EV-0156 |
| Streak alarm | The phone, at the time the user picks | The permission, the maker, the alarm arm, the user's yes and the exact-alarm permission. Then the time picked, against the learner's hour, sets how often it goes off. | confirmed: EV-0077, EV-0097, EV-0098 |
| The phone's own reminder | The phone, if it runs at all (Q-050) | The local flags, and a lesson within the last 6 days. Smart scheduling does not move it. | confirmed: EV-0085 |
| Icon | The phone | The streak and the learner's hour. Of the 18 dimensions, only the freezes: a frozen day shows the frozen icon at 12:00, then the streak-saver icon at 21:00. Since 2026-12-08 the frozen icon comes at the check after midnight, and once the streak is lost a streak-saver icon comes at 21:00 on the day of the last open and the six days after it; the freezes are still the one dimension. | confirmed: EV-0102, EV-0103, EV-0111; observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151 |
| Re-asks | The phone, in the arm the server assigns | Notifications off, the re-ask arm, and a lesson to follow | SPREAD_OUT and SHOW_MORE confirmed: EV-0094, EV-0095; CONTROL and PARITY inferred from EV-0081, EV-0083 |
| Streak freezes | The server's streak: a freeze covers a missed day while the streak is alive | The freezes held: two at install in the simulator, at most two. Each covered day keeps every rule that reads the streak going for one more day. | published: EV-0015; the two at install inferred from EV-0042 |
| The free freeze at app open | The phone, on the server's return probability or predicted lift | The free-freeze arm: OLD_CONTROL and COOLDOWN give one at a return probability of 0.5 or less, so to the users least likely to return, at least 8 or 4 days apart; the model arms on a lift of 0.0 or 0.01; CONTROL tests only a probability passed in, and the simulator gives it none | confirmed: EV-0152 (read as smali; the decompiled tree had the comparison reversed, EV-0108); what the callers do with a yes inferred |
| Streak freeze used | The server, as a push | The day after a covered day. Its time is a placeholder. | inferred from EV-0015, EV-0069, EV-0111 |

What this adds to the model:
- **The server decides the two pushes Duolingo talks about. The phone decides everything around them.** The practice reminder and the streak saver come from the server [published: EV-0042; confirmed: EV-0069]. The copies, the alarm, the icon, the phone's own reminder and the re-asks are the phone's [confirmed: EV-0077, EV-0078, EV-0085, EV-0094, EV-0102, EV-0156]. In the simulator, the phone's layer brings most of the volume (section 4).
- **The server steers the phone's layer through experiment arms and per-user values.** Five of the 18 dimensions are experiment arms: the re-asks, the streak alarm, the two copy arms and the free freeze [confirmed: EV-0078, EV-0094, EV-0097, EV-0108; inferred from EV-0110]. One is a value the server computes for each user, the 2-hour response rate, and it changes only whether a practice push vibrates [confirmed: EV-0106]. The others, the return probability and the predicted lift, decide the free streak freeze in the arm the server assigns [confirmed: EV-0107, EV-0108; the arms inferred from EV-0111].
- **A streak freeze forgives a missed day and keeps the pressure on.** In the simulator every rule that reads the streak runs through a covered day: the streak saver and its copies, the streak alarm and the 21:00 icon come again the next day, with a push saying a freeze was used [inferred from EV-0015, EV-0103, EV-0111]. After a stop, a learner with no freeze gets that chain for one night, and one with two freezes for three. The free freeze at app open refills them at a return, so the next stop is covered too. Whether a freeze the user holds keeps the streak saver back is not known (H-14). If it does, freezes take savers away instead of adding them.
- **The user's own choices count in three places: the permission, smart scheduling and the streak alarm.** The permission gates every notification. Smart scheduling decides whether the morning or the evening learner is reminded every day. The alarm's time, against the learner's hour, decides whether it goes off daily or only on missed days [inferred from EV-0042, EV-0047, EV-0077, EV-0098].
- **The simulator stacks the arms and flags; Duolingo may not.** It treats each as independent of the others. If Duolingo keeps some apart, for example with the phone's own reminder as a stand-in for the server's push, the busiest combinations do not exist (Q-044, Q-050).

## 6. What this changes in the simulator

| Parameter or rule | Value | Why |
|---|---|---|
| `reminder_delay_hours` | 23.5 | Stated in 2017 and 2024; the CEO's 24 hours is a rounding [published: EV-0042, EV-0043, EV-0004] |
| `stop_after_days` | 7 | Stated in 2023 and 2025, and runs of daily reminders end after six in 2020 [EV-0004, EV-0050, EV-0033] |
| Reminder email | 17:00 on a day without a lesson by then, on the first to sixth day since the last active day; a "last reminder" on the seventh | Two inbox records of signups who did no lessons [published: EV-0052, EV-0053]. Applied to any user with an email address, which is our reading; the hour is a placeholder [inferred from EV-0047, EV-0049] |
| Weekly progress email | Monday at 12:00, from a week after the install until 21 days after the last active day | Weekly, and "in the first few weeks" after a user is lost [published: EV-0050]. The day, the hour and the 21 days are placeholders [inferred] |
| The rest after the stop | not modeled | The reminder emails that returned in one log, the seasonal campaigns and the friend prompt of section 3.1: their timing is not known well enough for a rule (Q-055) |
| `streak_saver_time` | 22:00 | Stated in 2024 [published: EV-0042] |
| `reminder_time` | 17:00 | The default reminder time, used by `R-PRACTICE-REMINDER-FIXED` when smart scheduling is off [confirmed: EV-0047] |
| Smart scheduling | a profile switch, on for a new user [confirmed: EV-0047] | On: the 23.5-hour rule. Off: the fixed time. That the switch is the 23.5-hour timing is our reading [inferred from EV-0022, EV-0042, EV-0047] |
| Skip when already practiced | follows from the timing rule | Supported by the exact multi-day gaps [inferred from EV-0033] |

## 7. Unknowns

- On Android: which arms and flags real users get, and whether they ever all hold at once (two test installs were both control and not eligible for the contextual re-asks, the streak alarm and the targeted one-hour copy [EV-0119]; that is two draws, Q-044); whether the phone's own reminder runs, and beside the server's push or instead of it (Q-050); which value of `resend_driver` the server writes for which users, the one switch between the phone's copy and the server's (EV-0156).
- Whether any of the 2020 behavior holds in 2026. The data is six years old.
- What restarts the push reminders after the stop, other than a lesson. Section 3.1 lists what public sources say is sent to a lapsed user; none of it has been received by us (Q-051, Q-052, Q-055).
- The cadence of everything in section 3.1 beyond "weekly" and "every few weeks".
- Why the evening was nearly empty in 2020 (H-17).
- What template C is.
- The other five files of the dataset were not read. One file covers all 15 training days, so they should not change the picture.
