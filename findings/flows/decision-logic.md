# Decision logic (D4)

Questions: Q-071, Q-053. Version 0, written 2026-11-30.

This file models who decides what is sent, and how: whether to send, when, which copy, and when to stop. Version 0 rests on public statements (P1, extended on 2026-11-30 by four more sources), on Duolingo's own public dataset (Q-053), on the web client's code (P2) and on the default settings of a new web user (Q-021). The Android code (P3) has not been read yet, so the client side of mobile is still open.

The dataset is the log behind Duolingo's 2020 bandit paper [published: EV-0005]. The numbers below come from one of its six files: 36.5 million practice reminders sent over 15 days in 2019 or 2020, about 42% of the training rows [published: EV-0033]. A number marked `published` is a count in that file. A reading marked `inferred` is ours. The file has no user id, no activity log and no timezone, so every reading about users is indirect.

## 1. Who decides: client or server

| Surface | Decision | Label |
|---|---|---|
| Practice reminder, 2020 | A server-side notification service builds the eligible templates and picks one. | published: EV-0003 |
| Web push | The server. The service worker shows the title, body and icon that the push payload carries, and only falls back to a fixed line when they are missing. | confirmed: EV-0034 |
| Android | Unknown until the code is read (Q-032, Q-033). Whatever fires in an offline clock run is the client's (Q-050). | open |

## 2. The practice reminder

The reminder is modeled as three stages: decide whether and when to send, build the set of eligible templates, pick one [inferred from EV-0003; H-09].

### 2.1 Whether and when to send

What Duolingo has said:
- A reminder goes out every day [published: EV-0020]. It is sent 23.5 hours after the user practiced the day before. Duolingo's retention PM said so in 2024, and its VP of Growth gave the same number in 2017 [published: EV-0042, EV-0043]. The CEO rounds it to 24 hours [published: EV-0004].
- The stated reason: the time of yesterday's practice is the best predictor of when the user can practice today. More complex timing logic was tried, and "what always wins is 23 and a half hours" [published: EV-0042].
- Duolingo used to let users set the reminder time, and moved to this rule [published: EV-0042]. The settings still hold a reminder time, and a "smart scheduling" switch overrides it [published: EV-0022]. The one new web user we created had that switch on and the time at 17:00 [confirmed: EV-0047].

What the 2020 data shows:
- **Reminders repeat at the same clock time.** 77.4% of reminders came within half an hour of exactly one day after the same user's previous reminder, and the middle of the distribution lies within 1.5 minutes of it [published: EV-0033].
- **The time moves for users who are active.** 16% of reminders came at a gap that is off the daily grid by more than that. Those reminders were followed by a lesson within two hours 22 to 23% of the time. For reminders exactly one day after the previous one, the rate was 5.9% [published: EV-0033]. So a fixed send time goes with a user who is ignoring reminders, and a moved send time goes with a user who is practicing. That is what a delay counted from the last practice predicts [inferred from EV-0033, EV-0042].
- **Days are skipped for users who practice.** 1.8% of reminders came exactly 2 to 6 days after the previous one, and 33 to 38% of those were followed by a lesson [published: EV-0033]. The likeliest reading is that no reminder was sent on the days in between, because the user had already practiced [inferred from EV-0033]. No source states that rule.
- **One hour of the day dominates.** For UI languages whose speakers sit mostly in one timezone without daylight saving, the 17:00 local hour holds 21.7% of reminders (Japanese) and 16.2% (Turkish). The hours from 18:00 to midnight together hold 8.1% and 10.5% [published: EV-0033]. This assumes that the dataset's day 0 starts at midnight UTC. The 2024 settings screenshot shows a reminder time of 5:00 PM [published: EV-0022], and the server gave the one new web user we created a reminder time of minute 1020 of the day, which is 17:00 [confirmed: EV-0047]. So the 2020 peak is most simply read as the users who were on the default time [inferred from EV-0033, EV-0047].
- **The evening was nearly empty.** Practice reminders after 18:00 local were rare in 2020 [published: EV-0033]. Either few users had a late send time, or reminders were confined to the day. The second reading would leave the late evening to the streak saver, which goes out at 22:00 [published: EV-0042; inferred; H-17, to test in Q-033 and Q-055].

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
- Whether today's Android push carries finished copy from the server, or a template id that the client fills in, is open (Q-032).

## 3. Other notification types

| Type | What is known about the decision | Label |
|---|---|---|
| Streak saver | Sent at 10 at night to users whose streak has not been extended that day. Where the decision is made is unknown. | published: EV-0042, EV-0013 |
| Stop notice | The last reminder before the stop (section 2.2). | published: EV-0004, EV-0020 |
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
- Duolingo's VP of Product says the company does not "send tons of push notifications to our users every day", and invests in the streak instead [published: EV-0045].
- No overall number per day is public.

## 5. What this changes in the simulator

| Parameter or rule | Value | Why |
|---|---|---|
| `reminder_delay_hours` | 23.5 | Stated in 2017 and 2024; the CEO's 24 hours is a rounding [published: EV-0042, EV-0043, EV-0004] |
| `stop_after_days` | 7 | Stated in 2023 and 2025, and runs of daily reminders end after six in 2020 [EV-0004, EV-0050, EV-0033] |
| After the stop | not modeled yet | The weekly progress email, the reminder emails and the friend prompt of section 3.1 are not rules yet (Q-051, Q-052) |
| `streak_saver_time` | 22:00 | Stated in 2024 [published: EV-0042] |
| `reminder_time` | 17:00 | The default reminder time, used by `R-PRACTICE-REMINDER-FIXED` when smart scheduling is off [confirmed: EV-0047] |
| Smart scheduling | a profile switch, on for a new user [confirmed: EV-0047] | On: the 23.5-hour rule. Off: the fixed time. That the switch is the 23.5-hour timing is our reading [inferred from EV-0022, EV-0042, EV-0047] |
| Skip when already practiced | follows from the timing rule | Supported by the exact multi-day gaps [inferred from EV-0033] |

## 6. Unknowns

- Everything about the Android client: which types it schedules itself, and what the payloads look like (Q-032, Q-033).
- Whether any of the 2020 behavior holds in 2026. The data is six years old.
- What restarts the push reminders after the stop, other than a lesson. Section 3.1 lists what public sources say is sent to a lapsed user; none of it has been received by us (Q-051, Q-052, Q-055).
- The cadence of everything in section 3.1 beyond "weekly" and "every few weeks".
- Why the evening was nearly empty in 2020 (H-17).
- What template C is.
- The other five files of the dataset were not read. One file covers all 15 training days, so they should not change the picture.
