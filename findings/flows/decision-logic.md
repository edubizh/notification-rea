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

## 4. Volume

- Raising the number of notifications needs strong justification and the CEO's approval [published: EV-0013].
- The streak sends two notifications a day at most: the practice reminder and the streak saver [published: EV-0042].
- Duolingo's VP of Product says the company does not "send tons of push notifications to our users every day", and invests in the streak instead [published: EV-0045].
- No overall number per day is public.

## 5. What this changes in the simulator

| Parameter or rule | Value | Why |
|---|---|---|
| `reminder_delay_hours` | 23.5 | Stated in 2017 and 2024; the CEO's 24 hours is a rounding [published: EV-0042, EV-0043, EV-0004] |
| `stop_after_days` | 7 | Stated in 2023, and runs of daily reminders end after six in 2020 [EV-0004, EV-0033] |
| `streak_saver_time` | 22:00 | Stated in 2024 [published: EV-0042] |
| `reminder_time` | 17:00 | The default reminder time, used by `R-PRACTICE-REMINDER-FIXED` when smart scheduling is off [confirmed: EV-0047] |
| Smart scheduling | a profile switch, on for a new user [confirmed: EV-0047] | On: the 23.5-hour rule. Off: the fixed time. That the switch is the 23.5-hour timing is our reading [inferred from EV-0022, EV-0042, EV-0047] |
| Skip when already practiced | follows from the timing rule | Supported by the exact multi-day gaps [inferred from EV-0033] |

## 6. Unknowns

- Everything about the Android client: which types it schedules itself, and what the payloads look like (Q-032, Q-033).
- Whether any of the 2020 behavior holds in 2026. The data is six years old.
- What restarts reminders after the stop, and what is sent to at-risk MAU and dormant users (Q-051, Q-052).
- Why the evening was nearly empty in 2020 (H-17).
- What template C is.
- The other five files of the dataset were not read. One file covers all 15 training days, so they should not change the picture.
