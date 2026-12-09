# Report (D9): how Duolingo's notification system works, and why

Question: Q-074. Version 1, written 2026-12-02. It replaces version 0 of 2026-11-30, which had no Android. The audit of the whole (Q-080) has not run.

This report can be read on its own. It says what Duolingo sends and asks, when and why, what that shows about how it designs for retention, and what is still unknown. Every statement names its evidence, and the detail is in the files it points to.

**Read this first: what version 1 covers.**
- **Android, from the code.** One build, 6.106.7 (2508), read statically in full, checked by a second reader and then by an audit [confirmed: EV-0062, EV-0080, EV-0109, EV-0110]. For Android, `confirmed` means read in the decompiled code. It does not mean seen on a device.
- **Android, on a device.** The sign-up walked twice on one emulator, once saying no and once saying yes, and the experiment arms of those two installs [observed: EV-0112, EV-0116, EV-0119].
- **The web, first-hand.** Three passes on 2026-11-30 without an account: the scripts, the service worker, a walk through onboarding, and a new user's default settings.
- **Public sources.** What Duolingo's own people have said and published between 2017 and 2026, and the data Duolingo released with its 2020 paper.
- **Simulated.** The rules from all of the above, replayed day by day for every combination of settings, phone, experiment arms and per-user values (`longitudinal/matrix.md`). A simulated number is never evidence. It carries the labels of the rules behind it.
- **iOS** is known from public sources only.
- **Observed since version 1, and not yet worked into the sections below:** delivered pushes, on Android, on one install, on one evening (2026-12-03). Two practice reminders that the server had sent while the test phone was offline; one hour after their delivery, the server's silent re-post of each; and a streak saver at 22:28, received as it was sent [observed: EV-0126, EV-0129, EV-0131]. On the same evening the home-screen icon's 21:00 step was seen as it ran [observed: EV-0130]. What they add is in `findings/android/README.md` ("A received push, end to end").
- **Not observed at all:** a delivered email, a web push, or any push other than those five.

So the timing of the server's pushes is what Duolingo says it does. The phone's layer is what the code says it can do. Which of the phone's paths run for an ordinary user, and what really arrives, is not known yet.

## Confidence labels

| Label | Meaning |
|---|---|
| confirmed | Seen in code, resources or traffic |
| observed | Seen in the product's behavior |
| published | Stated by Duolingo, or in a credible source about Duolingo |
| inferred | Reasoned from the above, with the reasoning written down |

## 1. Summary

1. **Duolingo describes two streak pushes a day.** A practice reminder, and a streak saver at 22:00 if the streak is not yet extended that day [published: EV-0042]. That the server sends both is our reading of the Android code: its push handler reads a `type` from each data push (`default` when absent), knows 65 kinds, and takes title and body from the payload, with a local fallback title for two kinds [confirmed: EV-0066, EV-0067, EV-0069, EV-0080]. This is what the parser reads. No real payload has been captured.
2. **The reminder follows the user's behavior, not the user's plan.** It goes out 23.5 hours after the previous day's practice. Duolingo made this the default in place of a time picked by the user, and says nothing more complex has beaten it [published: EV-0042, EV-0043]. The CEO says 24 hours [published: EV-0004]. The first reminder to the one Android install we watched was sent 24 hours after its one lesson, to within two seconds, and not half an hour earlier [observed: EV-0127]. The one new web user we created and both Android installs stored smart scheduling on and a time of 17:00 [confirmed: EV-0047; observed: EV-0118]. That 17:00 is the time used with smart scheduling off is our reading of the settings [inferred from EV-0022, EV-0047].
3. **The Android phone wraps a layer of its own around those pushes.** In the code it can:
   - post a push again an hour later, probably for 15 kinds only [inferred from EV-0079, EV-0110]
   - add a last streak saver at 23:50, under an experiment; whether the push or its one-hour copy triggers it was not resolved [confirmed: EV-0078; the trigger inferred from EV-0080]
   - go off as a streak alarm at a time the user picks, in one experiment arm [confirmed: EV-0077, EV-0097, EV-0099]
   - change the home-screen icon and the app's name through a day without a lesson; no gate was found on this path [confirmed: EV-0102, EV-0103]
   - post a practice reminder of its own, behind local flags [confirmed: EV-0080, EV-0085]
4. **In the simulator, on every timeline with a missed day, that layer brings two to four times what the server's rules send** [inferred, section 7, from rules that rest on EV-0042, EV-0078, EV-0079, EV-0085, EV-0099, EV-0110]. A missed day can bring seven notifications, against the two that Duolingo describes [published: EV-0042 for the two]. Seven need every arm at once and a user who never taps, and they count each time the phone posts: a copy may replace the first notification and not stand beside it. The day after a day covered by a streak freeze can bring eight, which also needs two freezes and one open question to fall one way (H-14). The two installs we read, at the end of their onboarding, were control and not eligible for three of the experiments behind these numbers: the contextual re-asks, the streak alarm and the targeted one-hour copy. One of them was in the experiment arm of the 23:50 copy [observed: EV-0119].
5. **The permission gates every notification, but not every chain.** In the no walk the icon alarms were armed all the same, and we found no check of the notification permission on the icon's path [observed: EV-0113; inferred from EV-0102, EV-0103]. The asks go on up to the cap of the user's arm [confirmed: EV-0094, EV-0109]. In the rules, a user with notifications off who stops practicing is reached by nothing on the phone once the streak is lost, and for three weeks by email if they have an account [inferred, section 7].
6. **The permission is asked on Duolingo's own screen first, just after a commitment.** In the two Android walks the primer was the 12th screen, about two minutes in. It came two screens after the daily goal with its button "I'M COMMITTED", with "That's 25 words in your first week!" between them, and before the first lesson and any account [observed: EV-0112, EV-0116]. Its sentence is "I'll remind you to practice so it becomes a habit!". The same sentence is in the Android app's resources [confirmed: EV-0083], was on the web primer in our one walk [observed: EV-0040], and is in Duolingo's 2024 walkthrough of iOS [published: EV-0022].
7. **A no on that screen did not spend the system's dialog, and it was not the last ask.** In the one no walk, after "Don't allow" on the card, Android's own dialog never came, and the app asked again 5 minutes 12 seconds later, at the end of the first lesson [observed: EV-0112; confirmed: EV-0115]. After that the code has four arms of one experiment [confirmed: EV-0094, EV-0095, EV-0109; the control arm's cap inferred from EV-0109, EV-0110]:
   - control: 2 asks at the end of lessons
   - one arm that picks a single hook, with caps of 1 or 2 per hook
   - two arms with up to 8 or 12 asks, 2, then 7, then 14 days apart, or 9 or 13 with an exception for a friend streak

   Outside those two arms a friend-streak ask stays, at most 3 times. A home message and a banner come on top.
8. **Some asks have no "no".** In both walks the widget screen, "A streak is born!" and the streak goal had no button that refused. The widget's no was Cancel in the launcher's own dialog [observed: EV-0112, EV-0116].
9. **Everything else starts switched on, and no reminder time is asked for.** Both Android installs held a reminder time of 17:00, smart scheduling on, and practice reminders by push and by email on, before any account existed [observed: EV-0118]. These are the settings of the one new web user we created, who also had 18 email switches on [confirmed: EV-0047].
10. **The push reminders stop.** After five days without practice (2022) or seven (2023, 2025), a last message says they will stop for now [published: EV-0020, EV-0004, EV-0050]. In our analysis of the data Duolingo released in 2020, runs of daily reminders thin out sharply after the sixth, and the share followed by a lesson within two hours falls from 17% for the first reminder of a run to 3 to 4% for the fourth to sixth [inferred from EV-0033]. That fall may also be the more responsive users leaving the run. In the code, the phone's own reminder has a stop too, 6 days after the last XP; whether that reminder runs at all is open (Q-050) [confirmed: EV-0080, EV-0085].
11. **After the stop the channel and the sender change:** a weekly progress email, campaigns at set times of the year, and prompts that ask the user's friends to bring them back [published: EV-0050]. Two third-party inbox records show reminder emails with a stop of their own, which in one record did not hold [published: EV-0052, EV-0053].
12. **The server steers the phone user by user.** Each install stored 554 experiment entries, which by their fields are the server's assignments; 187 and 189 of them were marked eligible, and 10 and 12 treated [observed: EV-0119]. The app also fetches two values the server computes for each user [confirmed: EV-0106, EV-0107, EV-0108, EV-0109]:
    - a 2-hour response rate, fetched for practice pushes on phones with haptics; at 0.3 or less the push goes to a channel that vibrates
    - a probability of returning tomorrow, fetched outside the control arm, which feeds the decision to give a free streak freeze
13. **The pushes and the asks are measured step by step.** The app reports each push when it arrives and when it is tapped, and each ask when it is shown and answered [confirmed: EV-0088, EV-0089, EV-0090, EV-0091]. A swipe-away is reported too, by a reading of the push builder that needed jadx's fallback mode [inferred from EV-0110]. A channel the user turned off is found at the app's next check [confirmed: EV-0090].
14. **Volume is governed, by Duolingo's account.** In 2023 a former product chief wrote that the retention team could not raise the number of push notifications without strong justification and the CEO's approval [published: EV-0013]. Whether the phone's copies count toward that number is not known.
15. **The design in one line:** build something the user owns in the first week, then remind them at their own hour not to lose it, in the voice of a character who can be disappointed, and stop before the channel is worn out [inferred; `psychology.md` section 1]. Around that line, the Android app adds surfaces that do not need the user's yes, and asks again for the yes it did not get.
16. **The largest gaps:** any delivered message on any channel, and which of the phone's own paths run for an ordinary user.

## 2. The chains that try to bring a user back

The system is not one loop. It is a set of chains, each with its own trigger, sender and stop. This is the map, with Android first.

| Chain | What the user gets | Who decides | When | Label |
|---|---|---|---|---|
| Daily practice reminder | A push, and an email | The server | 23.5 hours after the last practice, or at the reminder time (17:00 by default) with smart scheduling off | published: EV-0042, EV-0043; confirmed: EV-0047 |
| Its one-hour copy | The same push posted again | The phone, under an experiment. Another experiment's name suggests the copy is moving to the server (EV-0119) | An hour later, if the push is still showing and no lesson came. Probably for 15 kinds only. "Still showing" rests on strings in code that did not decompile | inferred from EV-0079, EV-0110 |
| Streak saver | A push | The server. The phone ignores one that arrives before 20:00 | 22:00, with the streak alive and not yet extended that day | published: EV-0042; confirmed: EV-0068 |
| Its last call | A copy of the streak saver | The phone, under an experiment | 23:50. Whether the push or its one-hour copy triggers it was not resolved | confirmed: EV-0078; the trigger inferred from EV-0080 |
| Streak alarm | An alarm over the lock screen, vibrating, without sound | The phone, at a time the user picks. Offered only to users who allow notifications, on Samsung, Google and Motorola phones, in one experiment arm | Daily at that time, if the streak is not yet extended | confirmed: EV-0077, EV-0097, EV-0099 |
| The phone's own reminder | A local practice notification | The phone, behind local flags. Whether it runs for ordinary users is open (Q-050) | Once a day without XP, within 6 days of the last XP | confirmed: EV-0080, EV-0085 |
| Icon and name | Another home-screen icon, and on some phones an emoji after "Duolingo" | The phone. No check of the notification permission was found on this path | 12:00, 18:00 and 21:00 on a day without a lesson while a streak is alive; back after midnight. In offline clock runs on two installs: a frozen icon after the midnight that ends a covered day, and once the streak was lost a streak-saver icon at 21:00 on the day of the last open of the app and the six days after it, then nothing until the next open | confirmed: EV-0102, EV-0103; observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151 |
| Widget | The streak on the home screen | Asked for in onboarding, and again after the first lesson if refused | On the home screen once added | observed: EV-0112, EV-0116; published: EV-0010 |
| Streak freeze | A missed day forgiven, and a push that says so | The server keeps the streak. The phone can give a free freeze at app open, on the server's return probability | The day after a missed day | published: EV-0015; confirmed: EV-0069, EV-0108 |
| Stop notice | A last reminder that says the reminders will stop | Not stated; probably the server (section 6) | The fifth or seventh day without practice | published: EV-0020, EV-0004 |
| After the stop | A weekly progress email, seasonal campaigns, a prompt to the user's friends | The server | Weekly, and at set times of the year | published: EV-0050 |
| Reminder emails | A daily email in the owl's voice, then "Your last reminder from me" | The server | Most days of a new signup's first week, in two inbox records | published: EV-0052, EV-0053 |
| Lapse and return | Pushes of six kinds: `reactivation`, `resurrection`, `resurrected_quest`, `continuous_resurrection`, `comeback_boost`, `friends_resurrection` | The server | Not known. The app holds only their names | confirmed: EV-0069 |
| Friends, quests, leagues, sales | Pushes of 40 more kinds, among them friend-streak nudges, quest deadlines, league standings and abandoned carts | The server | Not known | confirmed: EV-0069 |
| Asks while notifications are off | A screen at the end of a lesson, a home message, a banner | The phone, in the arm the server assigns | 2 asks in the control arm, up to 8 or 12 in two others (9 or 13 with a friend streak), and up to 3 friend-streak asks outside those two | confirmed: EV-0094, EV-0095, EV-0109; the control arm's cap inferred from EV-0109, EV-0110 |
| Web push | Whatever title and body the payload carries | The server | Not known | confirmed: EV-0034 |
| Streak nudge on the web | Three titles and three tips about tomorrow, in the page | The page | When it is shown is inferred | confirmed: EV-0049 |

The first seven chains all work on one day without a lesson. They are why a single missed day is the busiest moment in the system.

## 3. One day, and one lapse

The diagram shows the server's rules for a user with a streak, smart scheduling on and pushes allowed. The delay and the 22:00 are published [EV-0042]. The stop day is published as five or seven and drawn as seven [EV-0020, EV-0004].

```mermaid
flowchart TD
    L["Lesson at time T"] --> Q1{"Next day: a lesson before T minus 30 min?"}
    Q1 -- yes --> L
    Q1 -- no --> R["Practice reminder at T minus 30 min"]
    R --> Q2{"A lesson by 22:00?"}
    Q2 -- yes --> L
    Q2 -- "no, and the streak is alive" --> S["Streak saver at 22:00"]
    S --> Q3{"A lesson before midnight?"}
    Q3 -- yes --> L
    Q3 -- no --> M["Day missed: a freeze is used, or the streak ends"]
    M --> Q4{"Days in a row without practice"}
    Q4 -- "1 to 6" --> R2["Reminder again at the same time"]
    R2 --> Q4
    Q4 -- "7" --> N["Stop notice, then no practice reminders"]
    N --> Z["Weekly progress email, seasonal campaigns, prompts to friends"]
```

**The same missed day on Android, with every extra on.** This is the simulator's scenario `android-everything-on`, so it is the most the rules allow, not a day anyone was seen to have. The learner usually practices at 08:30 and today does not:

| Time | Event | Sender | Label of the rule |
|---|---|---|---|
| 08:00 | Practice reminder | server | published: EV-0042 |
| 09:00 | Its copy | phone | inferred from EV-0079, EV-0110 |
| 12:00 | Icon changes | phone | confirmed: EV-0102, EV-0103 |
| 17:00 | The phone's own reminder | phone | confirmed: EV-0085 for the code; the hour inferred |
| 18:00 | Icon changes again | phone | confirmed: EV-0102, EV-0103 |
| 21:00 | Icon and name change to a streak-saver variant | phone | confirmed: EV-0103 |
| 22:00 | Streak saver | server | published: EV-0042; confirmed: EV-0069 |
| 22:00 | Streak alarm | phone | confirmed: EV-0099 |
| 23:00 | The streak saver's copy | phone | inferred from EV-0079, EV-0110 |
| 23:50 | Its last call | phone | confirmed: EV-0078 |

The user's whole lifecycle, with what fires in each of Duolingo's own growth states, is generated from the same rules in `flows/lifecycle.md`. Ten day-by-day transcripts are in `longitudinal/transcripts/`.

What the transcripts show for the server's rules alone:
- A learner with a steady hour is reminded every day, half an hour before that hour [inferred from EV-0042].
- A missed day brings two pushes, the reminder and the streak saver [inferred from EV-0042].
- A user who goes silent gets six more reminders and the stop notice. With an account they also get a reminder email on each of those days, and a weekly progress email for three weeks (section 7).

## 4. What is sent

The catalog (`catalog/notifications.yaml`) has 23 types: 11 confirmed in code or settings, 12 published. None has been received by us.

**The Android build knows 65 kinds of push** [confirmed: EV-0069, EV-0080]. The grouping is ours, from the names:

| Group | Count | Examples |
|---|---|---|
| Reminders and the streak | 14 | `practice`, `passive_aggressive`, `streak_saver`, `streak_freeze_used`, `early_bird`, `night_owl`, `app_icon_update` |
| Lapse and return | 6 | `reactivation`, `resurrection`, `comeback_boost` |
| Friends | 16 | `follow`, `kudos_receive`, `friend_streak_nudge`, `daily_friends_gift` |
| Quests and events | 13 | `friends_quest_nudge`, `friends_quest_end_reminder`, `family_quest_nudge` |
| Leagues | 5 | `leaderboards`, `passed`, `tournament` |
| Sales | 6 | `abandoned_cart_basics`, `new_year_promo`, `max_fp_upgrade` |
| Energy | 2 | `energy_full`, `health_full` |
| Technical | 3 | `preload`, `prefetch`, `remove_and_resend_silent` |

What each kind says and when the server sends it is not in the app. The words come from the server; the app holds only a fallback title and some button labels [confirmed: EV-0067, EV-0080].

**What the phone does with a push** [confirmed: EV-0068, EV-0072, EV-0073, EV-0080, EV-0110]:
- It ignores a streak saver that arrives before 20:00, and any push whose intended date is not today.
- It shows nothing for a repeat, or for most kinds while the app is open.
- It picks the channel, and so the sound, from the type and from flags in the payload. A practice push that flags churn prevention or a frozen streak gets another sound than an ordinary one.
- It creates each channel only when the first notification on it is built. After the yes walk the app still had no channel [observed: EV-0117]. So a new user cannot switch a category off before receiving one [inferred from EV-0072].
- On the server's order (`remove_and_resend_silent`) it cancels a notification that is still showing and posts it again as new.

**Beyond pushes on Android:** the streak alarm, the icon with its 212 alternative launcher entries (each an icon with a name), the widget, and the phone's own reminder (section 2) [confirmed: EV-0065, EV-0077, EV-0080].

**On the web:** a web push whose payload decides everything, and a streak nudge in the page [confirmed: EV-0034, EV-0049]. **By email:** the practice reminder, the weekly progress email and six more kinds known as settings switches, all on for the one new web user we created [confirmed: EV-0047, EV-0049]. What follows the stop is laid out by days in `flows/decision-logic.md` section 3.1.

## 5. When the user is asked

The catalog (`catalog/asks.yaml`) has 24 asks: 13 on Android, 6 on iOS from public sources, 5 on the web.

**Android: the sign-up, walked twice on 2026-12-02** [observed: EV-0112, EV-0116]. Two fresh installs on one emulator (Android 13), logged out. Both met the same screens in the same order:

1. Welcome, then questions about the course and the learner, announced as "9 quick questions".
2. The daily goal, with the button "I'M COMMITTED", then "That's 25 words in your first week!".
3. **The notification primer,** about two minutes after the first launch. Duo's sentence stands over a card that copies Android's dialog word for word, with an arrow at "Allow". The yes is a full-width green button. The only no was the grey "Don't allow" on the card.
4. **Android's own dialog,** 0.6 seconds after a yes. After a no it never came.
5. **The widget:** "And I'll cheer you on from your home screen!", with one button. The no is Cancel in the launcher's own dialog.
6. The first lesson, then "A streak is born!" with the one button "I'M COMMITTED".
7. **Only after a no: "Protect your 1 day streak with daily reminders!"**, with the same imitation card, 5 minutes 12 seconds after the no.
8. **The streak goal:** 7, 14, 30 or 50 days. In the no walk, Back did nothing.
9. **Only after a refused widget:** the widget again, this time with "MAYBE LATER".
10. **The account,** last, with an X that leads to the home screen.

No screen asked for a reminder time, and the streak alarm was not offered [observed: EV-0112, EV-0116]. A user without an account ended with a streak, settings on the server and, in the yes walk, a granted permission.

**Android: after the sign-up, while notifications stay off** [confirmed: EV-0081, EV-0094, EV-0095, EV-0109, unless marked]:
- **Control arm:** "Turn on reminders for when your streak is in danger!" at the end of a lesson, at most twice, at least 3 days after the primer and after the last ask [inferred from EV-0109, EV-0110 for the cap].
- **Two other arms:** a screen with a mock push for one of four hooks, which take turns: the friend streak, running out of streak freezes, the habit, and the leaderboard ("You fell to #5!", a fixed text). Up to 8 asks in one arm and 12 in the other, 2, then 7, then 14 days apart; one more with a friend streak.
- **A fourth arm** shows the one hook that the user's state picks, with a cap of 1 or 2 per hook.
- **Outside the two arms of 8 and 12,** a friend-streak ask stays: at most 3, at least 7 days apart.
- **On the home screen:** a home message and a banner, "You're missing out on Duo's reminders!".
- **Another way in:** "Don't like notifications? Try our widget instead!" [confirmed: EV-0086, EV-0096].
- Each of these asks follows a lesson or an app open. A user who stops opening the app stops being asked [inferred, section 7].

**Android: the streak alarm** [confirmed: EV-0097, EV-0098, EV-0101]. Offered at the end of a lesson to users who already allow notifications. Five steps: the offer, a time (20:00 to 23:00 in the default picker), the system page for exact alarms, the system page for full-screen alerts, and a confirmation.

**The web, as served to one new visitor on 2026-11-30** [observed: EV-0039, EV-0040]: the same order in short. Course, motivation, the daily goal, then the primer over an imitation of the browser's dialog. BLOCK moves on and leaves the browser's permission undecided. ALLOW and the main button request the real dialog [confirmed: EV-0041].

**iOS, from Duolingo's own walkthrough and one third-party capture** [published: EV-0022, EV-0023]: the motivation question, a goal commitment, the same primer sentence above a mock of the iOS dialog, a widget promotion right after, and a 7-day streak goal after the first lesson. No public source shows the real system dialog or a refusal.

So the three platforms share one design: the ask follows a commitment, it comes on Duolingo's own screen in the user's terms, and a no there costs Duolingo nothing, because the system's one real ask stays unused.

## 6. Who decides

| Decision | Where | Label |
|---|---|---|
| That a practice reminder or a streak saver is sent, and when | The server, by our reading: Duolingo gives the timing, and the app handles both as kinds of push | published: EV-0042 for the timing; the sender inferred from EV-0068, EV-0069 |
| What a push says | The server: title and body come in the payload, on Android and on the web | confirmed: EV-0067, EV-0034 |
| Which reminder template, 2020 | A learning system on the server | published: EV-0003 |
| The default reminder time and mode | The server sets them on the new user | confirmed: EV-0047; observed: EV-0118 |
| Whether a push is shown, on which channel, with which sound | The phone, from the type and the payload's flags | confirmed: EV-0068, EV-0072, EV-0073 |
| Copies of a push: an hour later, and at 23:50 | The phone, in arms the server assigns | confirmed: EV-0078; the one-hour copy inferred from EV-0110 |
| The streak alarm, the icon, the widget, the phone's own reminder | The phone | confirmed: EV-0077, EV-0085, EV-0102 |
| When to ask for the permission again | The phone, in the arm the server assigns | confirmed: EV-0094 |
| Whether a practice push vibrates | The phone, on the server's 2-hour response rate for that user (0.3 or less) | confirmed: EV-0106 |
| A free streak freeze at app open | The phone, on the server's return probability or predicted lift, in the arm the server assigns | confirmed: EV-0107, EV-0108; the arms inferred from EV-0111 |
| Whether the web asks for permission | The page: one call site in the loaded scripts, reached from the primer | confirmed: EV-0036, EV-0041 |
| Who sends the stop notice | Not stated. Probably the server: the app holds none of its words, and it knows a push kind named `passive_aggressive`, the CEO's word for this notice, which it treats as a sibling of the practice reminder | inferred from EV-0020, EV-0121 |

In short: the server decides the two pushes Duolingo talks about, and writes every word. The phone decides everything around them, and the server steers the phone through experiment arms and per-user values. The fuller model is `flows/decision-logic.md`, with the Android table in its section 5.

## 7. What the combinations show

The simulator replays six timelines for every combination of 19 dimensions that can exist: settings, phone, experiment arms, per-user values, the streak freezes held, and whether the user can be reached by email. That is 13,762,560 combinations, grouped exactly by the transcript they give (`longitudinal/matrix.md`; the reading is in `longitudinal/README.md`). Everything in this section is inferred: it is computed from rules whose own labels run from confirmed to inferred, and none of the phone's rules has been seen at work on a device. Since 2026-12-06 the matrix has two more dimensions, both read from the real sends to one install: the server's re-post an hour after a delivery, and a second practice push flagged churn prevention. That makes 21 dimensions and 55,050,240 combinations. The numbers in this section are for both switched off, as they were computed; what the two add is in `longitudinal/README.md`, "The simulator after these sends".

- **On a timeline with a missed day, the phone multiplies what the server sends.** For a steady learner who misses none it adds little. For a user without freezes:

  | Timeline | Days | The server's rules alone | With every phone extra | Most in one day |
  |---|---|---|---|---|
  | Steady morning learner | 14 | 12 / 1 | 15 / 4 | 4 |
  | Late-evening learner with one missed day | 12 | 12 / 12 | 39 / 45 | 7 |
  | Evening learner who lapses | 40 | 14 / 14 | 35 / 35 | 7 |
  | Evening learner in five runs | 61 | 57 / 57 | 141 / 169 | 7 |

  Each pair is with smart scheduling on, then off. The phone's extras are its own reminder, the one-hour copies, the 23:50 copy and a streak alarm at 20:00.
- **The count comes from independent switches.** Once every rule fires on a timeline, the switches set the number of distinct transcripts, not the timeline: 392 on each timeline with a missed day, for a user without freezes and without email. The Android layer is a set of add-ons, each behind its own flag or arm.
- **Smart scheduling decides who is reminded every day.** On, a steady learner is reminded half an hour before the usual time, on lesson days too. Off, the reminder comes at 17:00 on a day without a lesson by then: once in 14 days for a morning learner, nearly every day for an evening learner.
- **The streak alarm's time, against the learner's hour, decides how often it goes off.** Picked before the usual lesson, nearly every day. Picked after, on missed days only.
- **A streak freeze forgives the day and extends the chain.** A covered day keeps the streak alive, so the streak saver, its copies, the alarm and the 21:00 icon all come again the next night. After a stop, a learner with no freeze gets that chain for one night, and one with two freezes for three. This turns on one unknown: whether a freeze the user holds keeps the streak saver back (H-14). If it does, freezes take streak savers away instead of adding them.
- **With notifications off, the chains thin out to two:** the asks and the icon. The asks need a lesson. The icon needs a live streak, or, since the clock runs of 2026-12-08, an open of the app within the last six days: on two installs it ran on the day of the last open and the six days after it, the one that declined the permission included [observed: EV-0145, EV-0150, EV-0151]. From the seventh day after the last open, no rule on the phone reaches the user.
- **Email needs neither the permission nor a streak.** For a user with an account, the rules send a reminder email on each of the first six days away, a "last reminder" on the seventh, and a weekly progress email for three weeks. So email outlasts the last push by about a week, and it is the one chain that still reaches a user who said no to notifications and stopped. These rules come from two inbox records of signups who did no lessons and from one statement by Duolingo; the hours, the weekday and the three weeks are placeholders [inferred from EV-0050, EV-0052, EV-0053]. After that the rules send nothing: the seasonal campaigns and the prompts to friends are not rules.

**What limits this reading.** The counts weigh every value equally, so they are not shares of users. The simulated user never taps or swipes, so copies are counted at their most. The simulator stacks every arm and flag, and Duolingo may keep some apart: with smart scheduling off, the phone's own reminder lands at the same minute as the server's, which looks like a stand-in and not an extra. The two installs we read were control and not eligible for the contextual re-asks, the streak alarm and the targeted one-hour copy [observed: EV-0119]. That is two draws, not a rate.

## 8. Why it is built this way

`psychology.md` takes the levers one by one. Since its version 1 (2026-12-02) it has the Android chains: twelve levers from public sources and the web, each with what Android adds, and seven more that come from the Android work (its sections 2.13 to 2.19). Reasons are marked `published` only where Duolingo states them. The five that carry most of the design:

- **A cue at the user's own time.** Stated: yesterday's practice time is the best predictor of today's, and the aim is a habit "like brushing your teeth" [published: EV-0042, EV-0043].
- **Loss, once there is something to lose.** Stated: "once you get to seven days, loss aversion kicks in" [published: EV-0042]. Before that the product works with goals and next steps [inferred from EV-0042, EV-0014, EV-0049].
- **Habit framing for the ask.** Stated: copy about building a habit got 5% more opt-ins than copy about reminders that keep the streak (2021) [published: EV-0014]. A line about learning success beat "Duolingo needs to send you notifications" by 8% among German learners, with no significant effect in Spanish [published: EV-0044].
- **A character who can be let down.** Stated: the stop notice "gets people to come back a lot because they feel bad" [published: EV-0020].
- **Restraint.** Stated: "protect the channel" [published: EV-0013].

**What the Android app adds to this picture.** These are our readings of the code and the walks; Duolingo has not stated a reason for any of them [inferred from the evidence cited in each line].
- **Commitment before each ask.** The permission is asked two screens after "I'M COMMITTED", and in the no walk the second ask came right after "A streak is born!" [observed: EV-0112]. The streak the user has just been given is named in the ask: "Protect your 1 day streak".
- **A cheap no, repeated.** A no on Duolingo's screen keeps the system's dialog for later, and the code holds a schedule for asking again, with a different hook each time [confirmed: EV-0094, EV-0095].
- **Asks without a refusal.** The widget, the streak and the streak goal are set up with one button [observed: EV-0112, EV-0116].
- **Urgency that rises through the day.** The icon changes at 12:00, 18:00 and 21:00, and under one experiment a last streak saver comes ten minutes before midnight [confirmed: EV-0102, EV-0078]. By headline, two of the four re-ask hooks are a loss or a warning [confirmed: EV-0086, EV-0110].
- **Surfaces that need no permission.** The icon alarms were armed in the no walk as in the yes walk, and the app has a widget offer written for users with notifications off [observed: EV-0113; confirmed: EV-0086, EV-0096].
- **Treatment fitted to the user.** A user who seldom responds within two hours gets a practice push on a channel that vibrates. The server's estimate of whether the user returns tomorrow feeds the decision on a free streak freeze; in the arms we could read, it is given above a probability of 0.5 [confirmed: EV-0106, EV-0108; the arms inferred from EV-0111].

The restraint Duolingo describes is about what the server sends. The phone's layer, where it is switched on, works the other way: it repeats what was not opened.

## 9. What transfers

`playbook.md` has twenty-two principles, each with its limits, and eleven practices it advises against copying without a decision. Since its version 1 (2026-12-02) it has the Android work. In build order: give the user an asset; ask after a commitment, on your own screen, in the user's terms; send the cue when the user was free yesterday; one late deadline for those with something to lose; a budget and a stop rule before the volume grows, with one budget for server and client; a voice and a rotating pool of copy; forgiveness; surfaces that do not spend the push budget; measurement against a holdout.

What Android added, as principles 18 to 22: after a no, ask again with another reason, further apart, up to a cap; let the urgency rise on a quiet surface before it rises in messages; offer the committed user an alarm of their own; decide in one place what the client may add to what the server sends; and put each add-on behind its own switch. Principle 4 now also says to keep the system's one real ask unspent until the user says yes on your own screen.

## 10. The evidence, and how far it goes

- **Sources.** 120 entries in `evidence/index.yaml` on 2026-12-02: 48 publications, 30 readings of the Android app's code and resources, 21 outputs of rea, 10 observations on the emulator, and 11 pieces of web evidence.
- **Audited so far.** Three files went through an adversarial audit with three skeptics per claim, and each audit changed a lot:
  - public sources: 65 claims, 9 real fixes
  - the web notes and the ask catalog: 21 of 47 claims corrected
  - the Android notes and the copy file: 37 of 50 claims corrected [confirmed: EV-0110]

  - this report, on 2026-12-02: the audit drew 25 claims, mostly from the summary. All three skeptics upheld 5, 16 were corrected and 4 reviewed. The corrections were mostly scope: one walk or one user written as the rule, a qualifier dropped from a simulated number, and a label that covered more than its evidence. They are applied here, also where the same statement is repeated further down. The rest of the report was not judged claim by claim.

  The psychology file, the playbook and the decision logic have not been audited. Read them with those rates in mind.
- **One build, two installs, one emulator.** Everything about Android is 6.106.7. The app ships about weekly [published: EV-0009].
- **Code that did not decompile.** 1,598 method bodies, among them the push builder and the follow-up workers [confirmed: EV-0110]. So the one-hour copy is inferred, and nothing here proves that something is absent.
- **One weak link in the timing.** The 23.5 hours has two independent sources. The 22:00 has one, a podcast read in a third-party transcript and not checked against the audio [published: EV-0042].
- **Age.** The learning system that picks the copy and the dataset are from 2020.
- **Nothing received.** Every timing in this report is stated, read or simulated.

## 11. Unknowns

| # | Unknown | Question | What would resolve it |
|---|---|---|---|
| 1 | What one real push looks like: payload, channel, the shade, the tap | Q-043 | The test install online at the hours the server sends |
| 2 | The real count, hours and words of what is delivered, and whether a user without an account gets any | Q-055 | The same install over days, and a test inbox |
| 3 | Which of the phone's own paths run for an ordinary user: its own reminder, the one-hour copy, the 23:50 copy | Q-042, Q-050 | The offline clock run from a snapshot |
| 4 | Whether the phone's own reminder comes beside the server's push or instead of it | Q-050 | The clock run, and real sends |
| 5 | Whether a streak freeze the user holds keeps the streak saver back (H-14) | Q-050, Q-055 | The clock run for the phone's side, a real send for the server's |
| 6 | Which pushes get the one-hour copy, and the limit on copies | Q-045 | Reading the undecompiled methods as smali |
| 7 | How many users are in each arm, and whether the arms ever all hold for one user | Q-044 | Not from two installs; public statements at most |
| 8 | The second half of the Android permission flow: a no on Android's own dialog, the denial for good, a yes on the second ask | Q-040 | A third walk |
| 9 | The push-token registration and the settings traffic on Android | Q-041 | A capture through the proxy |
| 10 | When the server sends the lapse, friend, quest, league and sales kinds | Q-051, Q-055 | Real sends; the app holds only their names |
| 11 | What follows the stop beyond "weekly" and "every few weeks", the hours and days of the emails, and what restarts the reminders | Q-055 | Real sends, a test inbox |
| 12 | Whether the stop comes after 5 days or 7 | Q-051 | Real sends |
| 13 | On the web: the browser's real dialog, what follows a grant, which types are sent as web push | Q-055 | A second walk that allows, and a subscribed browser |
| 14 | Anything first-hand about iOS | Q-060, Q-061 | Out of scope: no device, no decryption |
| 15 | A total cap per day, and whether the phone's copies count toward it | Q-055 | Counting real sends |

## 12. Deliverables

| # | Deliverable | State on 2026-12-02 |
|---|---|---|
| D1 | Notification catalog | 23 types: 11 confirmed, 12 published. None received. |
| D2 | Ask catalog | 24 asks: 13 Android (from the code and two walks), 5 web first-hand, 6 iOS published |
| D3 | Lifecycle flow model | Generated from the rules |
| D4 | Decision logic | Version 1 for Android (section 5); the rest version 0 |
| D5 | Platform notes | Android version 1 from the code, with the sign-up from the device; web and iOS version 0; traffic not started |
| D6 | Simulated record | Ten transcripts and the combination matrix; no clock run yet |
| D7 | Psychology | Version 0, without the Android chains |
| D8 | Playbook | Version 0, without the Android chains |
| D9 | This report | Version 1 |
| D10 | Simulator | Tested, with property tests over generated users; the replay test waits for the clock run |
