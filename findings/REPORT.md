# Report (D9): how Duolingo's notification system works, and why

Question: Q-074. Version 2, written 2026-12-08. It replaces version 1 of 2026-12-02, which was written before any notification had been received and before the clock runs. An audit of version 1 drew 25 claims, mostly from its summary; the lines new in version 2 have not been audited (Q-080).

This report can be read on its own. It says what Duolingo sends and asks, when and why, what that shows about how it designs for retention, and what is still unknown. Every statement names its evidence, and the detail is in the files it points to.

**Read this first: what version 2 covers.**
- **Android, from the code.** One build, 6.106.7 (2508), read statically in full, checked by a second reader and then by an audit [confirmed: EV-0062, EV-0080, EV-0109, EV-0110]. For Android, `confirmed` means read in the decompiled code. It does not mean seen on a device.
- **Android, the sign-up on a device.** Walked twice on one emulator (Android 13), once saying no and once saying yes, and the experiment arms of those two installs read [observed: EV-0112, EV-0116, EV-0119].
- **Android, real pushes.** What the server sent to ONE install in the four days after its one lesson (2026-12-02 to 2026-12-06): 69 messages, 12 notifications and three silent re-posts. The install is a trial user without an account, with notifications allowed, which did one lesson and was never opened again. Two evenings were watched as they happened; the other days were read from Firebase's queue, which keeps each message with its send time [observed: EV-0126, EV-0127, EV-0129, EV-0131, EV-0132, EV-0134, EV-0135].
- **Android, the phone by itself.** Five offline clock runs on the two installs, both control for the phone's targeted copy and the streak alarm, and apart in four other arms [observed: EV-0119]: the network off throughout, the clock moved forward in hops, up to 37 days, with one tap on a reminder and three opens of the app [observed: EV-0137, EV-0145, EV-0147, EV-0148, EV-0149, EV-0150, EV-0151].
- **The web, first-hand.** Three passes on 2026-11-30 without an account: the scripts, the service worker, a walk through onboarding, and a new user's default settings.
- **Public sources.** What Duolingo's own people have said and published between 2017 and 2026, and the data Duolingo released with its 2020 paper.
- **Simulated.** The rules from all of the above, replayed day by day for every combination of settings, phone, experiment arms and per-user values (`longitudinal/matrix.md`), and held by tests against the real sends and the clock runs. A simulated number is never evidence. It carries the labels of the rules behind it.
- **iOS** is known from public sources only.
- **Not observed at all:** an email, a web push, a push of any kind other than `practice`, `streak_saver` and the server's silent re-post, a day with a lesson after the sign-up's first, and the server's sends after the fourth day without a lesson (Q-058).

So the server's timing is what Duolingo says it does, corrected where one install showed otherwise. What the phone does on its own was seen on two installs offline, where no push came for it to follow. Which of the phone's experiment arms run for other users, and why the server picks its hours, is not known.

## Confidence labels

| Label | Meaning |
|---|---|
| confirmed | Seen in code, resources or traffic |
| observed | Seen in the product's behavior |
| published | Stated by Duolingo, or in a credible source about Duolingo |
| inferred | Reasoned from the above, with the reasoning written down |

## 1. Summary

1. **Duolingo describes two streak pushes a day; our one install got three.** Duolingo's account is two notifications "related to your core streak": a practice reminder, and a streak saver at 22:00 if the streak is not yet extended that day [published: EV-0042]; it does not say that nothing else is sent. In the four days after its one lesson, the server sent our install a practice reminder each day, a second practice push flagged churn prevention each day (two on the fourth), and a streak saver on each of the first three evenings [observed: EV-0126, EV-0131, EV-0134]. The fourth day was read only to 21:23, and on the first evening the streak saver came at 22:28 [observed: EV-0131, EV-0134]. That those three were the evenings on which the streak could still be kept is read from the payloads' freeze fields [inferred from EV-0134]. Each is a Firebase data message whose title and body come from the server; a practice push carries 29 keys, among them the user as the server sees it (timezone, freezes held, streak frozen or not) [observed: EV-0126].
2. **The reminder follows the user's contact, not the user's plan.** Duolingo states 23.5 hours after the previous day's practice [published: EV-0042, EV-0043]; the CEO says 24 hours [published: EV-0004]. Our install's first reminder was sent 24 hours after its lesson, to within two seconds [observed: EV-0127]. The next three were sent at 20:01:35, 20:01:35 and 20:01:34: 24, 48 and 72 hours after the app, woken by a reconnect, rewrote its saved copy of the user at 20:01:34, with the phone's zone, a contact that was no lesson [observed: EV-0126, EV-0134]. No request was captured: that the app told the server the zone then, and that the server counts from such a contact and not from a change of zone, is our reading of one install [inferred from EV-0125, EV-0126, EV-0127, EV-0134]. The one new web user we created and both Android installs stored smart scheduling on and a time of 17:00 [confirmed: EV-0047; observed: EV-0118].
3. **The streak saver's hour moved, and it went to a user who held freezes.** It came at 22:28:34 on the first evening, 2.5 hours after the server's record of the user's zone had changed, and at 20:03:33 on the next two, each of those 1 minute 58 seconds after that day's reminder; Duolingo's stated hour is 22:00 [observed: EV-0131, EV-0134; published: EV-0042]. It came with two freezes held, with one ("Don't use your last Streak Freeze") and with none ("0 Streak Freezes left"), so on the two evenings with a freeze held, a held freeze did not keep it back on this install (H-14) [observed: EV-0131, EV-0134].
4. **The server repeats; on our install the phone mostly did not.** To a phone that was off, the server sent each push up to six times in 80 minutes [observed: EV-0126, EV-0134]. A push the phone confirmed while its sends were still running was not sent again: the streak saver of 2026-12-03 and the two re-posts of that evening [observed: EV-0129, EV-0131, EV-0132]. Repeats that arrived one after another gave one post; at the second return, where the repeats of two pushes arrived interleaved, each was posted, 27 posts from 53 deliveries [observed: EV-0126, EV-0135]. One hour after the phone's receipt, a silent push had the phone post the showing notification again, with an alert, on one evening for one practice push; the streak saver was posted again the same way, its alert not recorded [observed: EV-0129, EV-0132].
5. **The phone posted nothing by itself.** In five offline clock runs on two installs, up to 37 days, neither phone posted a notification of its own [observed: EV-0137, EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. That tests less than it seems: offline no push came for a copy to follow, neither install had set up a streak alarm, and the install of two of the runs had said no to notifications. Only the phone's own practice reminder could have fired, and it did not [inferred from EV-0119, EV-0155, EV-0156]. The code can do more under flags and arms: post a copy an hour later, a last streak saver at 23:50, a streak alarm, a practice reminder of its own [confirmed: EV-0077, EV-0078, EV-0085, EV-0099, EV-0156]. Read as raw instructions (jadx's fallback mode), the phone makes its one-hour copy only when the push leaves the re-send to it, and then for every type that reached it [confirmed: EV-0156]. Our install's pushes gave the re-send to the server, which sent the copy itself [observed: EV-0126, EV-0129]. That a user therefore gets one copy or the other, never both, assumes the server does not re-post a push it left to the phone [inferred from EV-0156]. By the path read, the 23:50 copy follows the phone's one-hour copy only if that came before 23:00, so not a streak saver at 22:00 [confirmed: EV-0155].
6. **What the phone did by itself is on the home screen.** The code sets icon checks at 12:00, 18:00 and 21:00 on a day without a lesson while the streak is alive and not frozen; on a frozen day a frozen icon stands until 21:00 [confirmed: EV-0102, EV-0103, EV-0157]. Offline the icon showed a frozen icon after a covered night, a streak-saver icon on the evenings the streak was still alive, and then, once the streak was lost, a streak-saver icon each evening through the sixth day after the last open of the app, then nothing until the next open (five legs on two installs; where the last open was the lesson's, the lesson day itself had none) [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. In the code the week counts from the last time the app came to the foreground, with a second path that counts from the last day the streak was extended [confirmed: EV-0157]. The widget counted the days away: "5 days abandoned", "1 week without you", "37 days waiting for you"; the count the phone builds by itself has no last step, while online the server sends the widget its cards [observed: EV-0146, EV-0147; confirmed: EV-0142].
7. **The loss is shown more than it is told.** No push of the types for a used freeze or an ended streak reached our install; every push that did arrive had a lifetime of 28 days, so one with a shorter lifetime could have expired unseen [observed: EV-0134]. The streak savers' timers did state the freezes left: "Don't use your last Streak Freeze", then "0 Streak Freezes left" [observed: EV-0134]. On the offline branch of the same install the widget said it in its own words: "Unfreeze your streak!" (one of five frozen texts drawn at random), then "No streak freezes!", then no streak [observed: EV-0146; confirmed: EV-0142]. "No streak freezes!" came while the saved user still held two, which the rule read in the code does not explain [observed: EV-0146].
8. **In the simulator, the phone's layer could still bring two to four times what the server sends,** on every timeline with a missed day, if its arms were on and the pushes left the re-send to the phone [inferred, section 7, from rules that rest on EV-0042, EV-0078, EV-0085, EV-0099, EV-0155, EV-0156]. A missed day can bring six notifications, counting each time the phone posts, against the two that Duolingo describes. This is what the code allows, not what we saw: offline, on our two installs, none of those extras fired, and most of them could not have (point 5).
9. **The permission gates every notification, but not every chain.** The install that declined both asks had the same schedule of icons as the one that accepted; the icons themselves were drawn at random, and the second morning differed, frozen on one and inactive on the other [observed: EV-0151, EV-0145]. In the rules, a user with notifications off who stops opening the app is reached by no notification and no icon from the seventh day after the last open; a widget on the home screen needs no permission and goes on counting the days away [observed: EV-0147; confirmed: EV-0142]. If they have an account, email reaches them for about three more weeks, a placeholder length [inferred from EV-0050, EV-0052, EV-0053; section 7].
10. **The permission is asked on Duolingo's own screen first, just after a commitment.** In the two Android walks the primer was the 12th screen, about two minutes in, two screens after the daily goal with its button "I'M COMMITTED", and before the first lesson and any account [observed: EV-0112, EV-0116]. Its sentence, "I'll remind you to practice so it becomes a habit!", is the same in the Android resources, on the web primer in our one walk and in Duolingo's 2024 walkthrough of iOS [confirmed: EV-0083; observed: EV-0040; published: EV-0022].
11. **A no on that screen did not spend the system's dialog, and it was not the last ask.** In the one no walk, Android's own dialog never came, and the app asked again 5 minutes 12 seconds later, at the end of the first lesson [observed: EV-0112; confirmed: EV-0115]. After that the code has four arms of one experiment: 2 asks at the end of lessons in control, a single hook with caps of 1 or 2 per hook, and up to 8 or 12 asks (9 or 13 with a friend streak) in two arms [confirmed: EV-0094, EV-0095, EV-0109; the control arm's cap inferred from EV-0109, EV-0110]. In two offline opens of the no install, 6.7 and 14.7 days after its asks, no ask for notifications appeared; offline, that cannot say whether the home message needs the server [observed: EV-0150].
12. **Some asks have no "no".** In both walks the widget screen, "A streak is born!" and the streak goal had no button that refused [observed: EV-0112, EV-0116].
13. **Everything else starts switched on, and no reminder time is asked for.** Both Android installs held a reminder time of 17:00, smart scheduling on, and practice reminders by push and by email on, before any account existed [observed: EV-0118]. These are the settings of the one new web user we created, who also had 18 email switches on [confirmed: EV-0047].
14. **The words harden as the days away add up.** Our install's practice pushes, in the order sent (the title, unless marked): "Don't skip a day", "Ready to practice?", "READY?", "Brain break time", "I miss you!" twice, then, on the day after the streak's last evening, "I see you. Do your lesson." (the body, under a face drawn in characters), "I'm not above begging", and a message from the character Lily: "You still doing this?" (the body, under her name) [observed: EV-0126, EV-0134, EV-0135]. The three streak savers were titled "Your streak is in danger!" [observed: EV-0131, EV-0134]. That the tone hardens is our reading of four days; the days without a lesson, the lost streak and the churn flag all grew together on this install, and Duolingo says a model picks the words, so which of them drives it cannot be named [inferred from EV-0126, EV-0134; published: EV-0004].
15. **A tap aims straight at a lesson.** One tap on the reminder, offline, started the app through its own trampoline screen, and two seconds later the app started its lesson screen by itself; offline that screen closed itself a third of a second later, leaving the home path [observed: EV-0148]. What a tap opens with a network was not seen. A return after a while brought a welcome-back screen, once on each install, offline: "Am I dreaming? You came back!" after 31 days on one, "Welcome back! It’s so good to see you again!" on the other, 8 days after its last open and 14.7 days after its sign-up [observed: EV-0147, EV-0150].
16. **The push reminders stop.** After five days without practice, a last message says they will stop for now (2022) [published: EV-0020]; the CEO gave seven days and the same message in 2023 [published: EV-0004], and Duolingo gave a stop at seven days, without the message, in 2025 [published: EV-0050]. In our analysis of the data Duolingo released in 2020, the share of reminders followed by a lesson within two hours falls from 17% at the first position, which also holds reminders with no run behind them, to 3 to 4% at the fourth to sixth, and rises again after. Only users who ignored the earlier reminders reach the later positions, so selection explains the fall as well as wear-out does [inferred from EV-0033]. On our install the seventh day without a lesson is 2026-12-09, and what came then is not read yet (Q-058).
17. **After the stop the channel and the sender change:** a weekly progress email, campaigns at set times of the year, and prompts that ask the user's friends to bring them back [published: EV-0050]. Two third-party inbox records show reminder emails with a stop of their own, which in one record did not hold [published: EV-0052, EV-0053].
18. **The server steers the phone user by user.** Each install stored 554 experiment entries, which by their field names are the server's assignments [observed: EV-0119]. The app fetches a 2-hour response rate, which at 0.3 or less sends a practice push to a channel that vibrates, on a phone that can vibrate and for a user outside the group that gets that channel anyway, and a probability of returning tomorrow, which feeds the decision to give a free streak freeze [confirmed: EV-0106, EV-0107, EV-0108, EV-0109]. Pushes are reported when received, shown, tapped and swiped away, some events behind a flag and a few built but never sent; the primer, the ask at a lesson's end and the system dialog are reported when shown and when answered [confirmed: EV-0088, EV-0089, EV-0090, EV-0091].
19. **Volume is governed, by Duolingo's account.** In 2023 a former product chief wrote that the retention team could not raise the number of push notifications without strong justification and the CEO's approval [published: EV-0013]. Whether a second practice push a day, the repeats and the re-posts count toward that number is not known.
20. **The design in one line:** build something the user owns in the first week, then remind them near their own hour not to lose it, in the voice of a character who can be disappointed, and stop before the channel is worn out [inferred; `psychology.md` section 1]. Around that line, the Android app keeps a quiet surface that needs no yes and counts what the user is losing, asks again for the yes it did not get, and takes a tap straight to the lesson.
21. **The largest gaps:** a delivered email or web push; an active day on a device; the server's reasons for its hours and for the second push; the stop on day 7 (Q-058); and what the phone's own arms do for users who are in them.

## 2. The chains that try to bring a user back

The system is not one loop. It is a set of chains, each with its own trigger, sender and stop. This is the map, with Android first. "One install" is the yes install of the sign-up walk, read over five days (section 3).

| Chain | What the user gets | Who decides | When | Label |
|---|---|---|---|---|
| Daily practice reminder | A push, and an email | The server | Stated: 23.5 hours after the last practice, or at the reminder time (17:00 by default) with smart scheduling off. On one install: 24 hours after its one lesson, then 24, 48 and 72 hours after a contact that was no lesson, at 20:01 | published: EV-0042, EV-0043; confirmed: EV-0047; observed: EV-0127, EV-0134 |
| Churn-prevention push | A second practice push, flagged churn prevention. Its channel is the one the phone picks for practice pushes; the reminders of 12-04 and 12-05 went to the same one | The server | On one install, every day without a lesson, and two on the fourth day; four of five within 40 minutes of 17:00 on the phone's clock, three of five in the zone the server then held for the user. Who else gets it is not known | observed: EV-0126, EV-0127, EV-0134, EV-0135 |
| The server's re-post | The showing notification posted again, with an alert | The server, by a silent push | One hour after the phone's receipt; on one evening, a re-post for each of two practice pushes (one put back on screen, the other replaced already) and one for the streak saver | observed: EV-0129, EV-0132 |
| Repeats to a phone that is off | Repeats in a row give one post; interleaved repeats of two pushes are each posted | The server | Up to six sends in 80 minutes. A push the phone confirmed while its sends were still running was not sent again (three such pushes on one evening) | observed: EV-0126, EV-0129, EV-0131, EV-0132, EV-0134, EV-0135 |
| The phone's one-hour copy | The same push posted again | The phone, unless the push hands the re-send to the server (`resend_driver` other than `client`), as every push to our install did | An hour later, if the push is still showing; for every type that reached it, or for 15 types once the account and its last return are over 14 days old in the targeted treatment. Not seen | confirmed: EV-0156; observed: EV-0126 |
| Streak saver | A push with a red countdown to midnight and one button, Save Streak | The server. The phone ignores one that arrives before 20:00 | Stated: 22:00, with the streak alive and not yet extended that day. On one install: sent at 22:28:34 (received the same second), then at 20:03:33 on the next two evenings, two minutes after that day's reminder, to a phone that was off; the payloads gave two, one and no freezes held | published: EV-0042; confirmed: EV-0068; observed: EV-0131, EV-0134 |
| Its last call | A copy of the streak saver | The phone, under an experiment | 23:50. Nothing came at 23:50 on the one evening watched | confirmed: EV-0078; observed: EV-0132 |
| Streak alarm | An alarm over the lock screen, vibrating, without sound | The phone, at a time the user picks. Offered only to users who allow notifications, on Samsung, Google and Motorola phones, in one experiment arm | Daily at that time, if the streak is not yet extended | confirmed: EV-0077, EV-0097, EV-0099 |
| The phone's own reminder | A local practice notification | The phone, behind local flags | Once a day without XP, within 6 days of the last XP. It did not fire in up to 37 days offline on two installs, the one that said no to notifications included | confirmed: EV-0080, EV-0085; observed: EV-0145, EV-0151 |
| Icon and name | Another home-screen icon, and on some phones an emoji after "Duolingo" | The phone. No check of the notification permission was found on this path, and the install that declined had the same icons | 12:00, 18:00 and 21:00 on a day without a lesson while a streak is alive. In offline clock runs: a frozen icon at the check after a covered night, then a streak-saver icon at 21:00 through the sixth day after the last open of the app (on the day of an open without a lesson too), then nothing until the next open | confirmed: EV-0102, EV-0103; observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151 |
| Widget | The streak on the home screen, and once it is lost a count of the days away | Asked for in onboarding, and again after the first lesson if refused. The server sent a timeline of cards; whether the phone used it, or built every card itself, is open (its expiry stamp has no zone, and no reader of it was found). Offline the phone built cards itself | On the home screen once added. Offline: "Ignoring me?", "5 days abandoned", "1 week without you", "37 days waiting for you"; the count has no last step | observed: EV-0112, EV-0116, EV-0137, EV-0146, EV-0147; confirmed: EV-0142; inferred from EV-0143, EV-0146; published: EV-0010 |
| Streak freeze | A missed day forgiven, and a push that says so | The server keeps the streak. The phone can give a free freeze at app open, on the server's return probability | The day after a missed day. On one install no push for a used freeze arrived; the icon and the widget showed it | published: EV-0015; confirmed: EV-0069, EV-0108; observed: EV-0134, EV-0146 |
| Stop notice | A last reminder that says the reminders will stop | Not stated; probably the server (section 6) | The fifth or seventh day without practice; on our install, 2026-12-09, not read yet | published: EV-0020, EV-0004 |
| After the stop | A weekly progress email, seasonal campaigns, a prompt to the user's friends | The server | Weekly, and at set times of the year | published: EV-0050 |
| Reminder emails | A daily email in the owl's voice, then "Your last reminder from me" | The server | Most days of a new signup's first week, in two inbox records | published: EV-0052, EV-0053 |
| Lapse and return | Pushes of six kinds: `reactivation`, `resurrection`, `resurrected_quest`, `continuous_resurrection`, `comeback_boost`, `friends_resurrection`; at an open, a welcome-back screen | The server for the pushes; the app shows the screen | The pushes: not known, the app holds only their names. The screen, on two installs offline: after 14.7 and 31 days away, not after 6.7 | confirmed: EV-0069; observed: EV-0147, EV-0150 |
| Friends, quests, leagues, sales | Pushes of 40 more kinds, among them friend-streak nudges, quest deadlines, league standings and abandoned carts | The server | Not known | confirmed: EV-0069 |
| Asks while notifications are off | A screen at the end of a lesson, a home message, a banner | The phone, in the arm the server assigns | 2 asks in the control arm, up to 8 or 12 in two others (9 or 13 with a friend streak), and up to 3 friend-streak asks outside those two. None in two offline opens of the no install | confirmed: EV-0094, EV-0095, EV-0109; the control arm's cap inferred from EV-0109, EV-0110; observed: EV-0150 |
| Web push | Whatever title and body the payload carries | The server | Not known | confirmed: EV-0034 |
| Streak nudge on the web | Three titles and three tips about tomorrow, in the page | The page | When it is shown is inferred | confirmed: EV-0049 |

Most of these chains work on one day without a lesson, which is why a single missed day is the busiest moment in the system. On the one install, such a day brought three pushes from the server, each posted again an hour after its delivery on the one evening that was watched, and the icon's steps; the phone added no notification of its own [observed: EV-0126, EV-0129, EV-0130, EV-0131, EV-0132].

## 3. One day, and one lapse

The diagram shows the server's rules as Duolingo states them, for a user with a streak, smart scheduling on and pushes allowed. The delay and the 22:00 are published [EV-0042]. The stop day is published as five or seven and drawn as seven [EV-0020, EV-0004]. The tables after it show where one install differed.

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

**One real day: 2026-12-03, the first day without a lesson on our install.** The lesson was at 03:07 the day before. The phone was off until 20:01, then online and watched until 00:28. Times are on the phone's clock.

| Time | What happened | Sender | Label |
|---|---|---|---|
| 03:07:12 | Practice reminder sent, 24 hours after the lesson; it waited for the phone | server | observed: EV-0127 |
| 19:26 | The icon of the 18:00 step was on | phone | observed: EV-0124 |
| 16:52 | A second practice push sent, flagged churn prevention | server | observed: EV-0126 |
| 20:01 | The phone back online: both delivered with their repeats, the first delivery of each posted, the churn-prevention push replacing the reminder in the shade | server, phone | observed: EV-0126 |
| 21:01 | A silent re-post of each; the showing one, the churn-prevention push, posted again with an alert; nothing for the reminder | server | observed: EV-0129 |
| 21:09 | The 21:00 icon check ran, inside its window: a streak-saver icon | phone | observed: EV-0130 |
| 22:28:34 | Streak saver, received in the second it was sent; the user held two freezes | server | observed: EV-0131 |
| 23:28:35 | Its re-post | server | observed: EV-0132 |
| 23:50 | Nothing | | observed: EV-0132 |
| 00:00 | The streak saver gone from the shade by 00:00:12; read as its group summary timing out at midnight, an app cancel not ruled out | phone | observed: EV-0132; the cause inferred |

**The three days after it, from Firebase's queue** [observed: EV-0134]. The phone was off; these are the server's send times.

| Day | Churn-prevention push | Reminder | Streak saver | Freezes in the payloads |
|---|---|---|---|---|
| 2026-12-04 | 17:31 | 20:01:35 | 20:03:33 | 1 |
| 2026-12-05 | 16:21 | 20:01:35 | 20:03:33 | 1 at 16:21, 0 from 20:01 |
| 2026-12-06 | 16:59 and 18:02 | 20:01:34 | none by 21:23 | 0 |

At the second return, on 2026-12-06, the phone received 53 messages within five seconds and posted 27 notifications. What stayed in the shade was that evening's last practice push (the message from Lily, with a two-day timeout) and the streak saver of the evening before, counting down in red to a midnight a day late [observed: EV-0135]. No streak saver had come on 2026-12-06 by 21:23; on the first evening it had come at 22:28, so that evening is not closed [observed: EV-0131, EV-0134].

**The lapse that followed, with the network off.** This is a separate branch of the same install, run from a snapshot of 22:07 on 2026-12-03 with the clock moved forward and no server [observed: EV-0137, EV-0145, EV-0146, EV-0147]:
- After the first midnight a frozen icon. The widget used up the two freezes by the phone's own count: "Unfreeze your streak!" on the first night, "No streak freezes!" on the second, no streak from the third.
- A streak-saver icon at 21:00 each evening, first while the streak could still be saved and then for a streak that was gone, each undone after midnight, up to the sixth day after the lesson. The check after the seventh midnight set no alarm, and the app held none for 24 days.
- At 04:00 on the third morning the app cancelled the reminder, 55 hours after its last post, having stayed at 7 and 31 hours; that fits the code, which cancels what it posted more than 48 hours before [confirmed: EV-0138; observed: EV-0145].
- The widget counted on: "5 days abandoned", "1 week without you".
- One open on day 31, with no lesson: "Am I dreaming? You came back!", a lost-streak alarm for that evening and a week of evening icons again, then silence. No notification in the whole run.

**The same missed day on Android, with every extra on.** This is the simulator's scenario `android-everything-on`, so it is the most the rules allow, not a day anyone was seen to have; offline, on our two installs, none of the phone's rows below fired, and most could not have (section 1, point 5). The learner usually practices at 08:30 and today does not:

| Time | Event | Sender | Label of the rule |
|---|---|---|---|
| 08:00 | Practice reminder | server | published: EV-0042 |
| 09:00 | Its copy | phone | inferred from EV-0078, EV-0079, EV-0155, EV-0156 |
| 12:00 | Icon changes | phone | confirmed: EV-0102, EV-0103 |
| 17:00 | The phone's own reminder | phone | confirmed: EV-0085 for the code; the hour inferred |
| 18:00 | Icon changes again | phone | confirmed: EV-0102, EV-0103 |
| 21:00 | Icon and name change to a streak-saver variant | phone | confirmed: EV-0103 |
| 22:00 | Streak saver | server | published: EV-0042; confirmed: EV-0069 |
| 22:00 | Streak alarm | phone | confirmed: EV-0099 |
| 23:00 | The streak saver's copy | phone | inferred from EV-0078, EV-0079, EV-0155, EV-0156 |

The arm of the last call at 23:50 is on too, but it follows only a copy posted before 23:00, so this day gets none [confirmed: EV-0155]. Six notifications in all, counting each time the phone posts.

The user's whole lifecycle, with what fires in each of Duolingo's own growth states, is generated from the same rules in `flows/lifecycle.md`. The day-by-day transcripts are in `longitudinal/transcripts/`, among them the install's own five days and the clock runs as scenarios.

What the transcripts show for the server's rules alone:
- A learner with a steady hour is reminded every day, half an hour before that hour [inferred from EV-0042].
- A missed day brings two pushes, the reminder and the streak saver, by Duolingo's account [inferred from EV-0042]; with the two rules read from our install switched on, it brings the churn-prevention push and a re-post of each as well [inferred from EV-0126, EV-0129, EV-0134].
- A user who goes silent gets six more reminders and the stop notice. With an account they also get a reminder email on each of those days, and a weekly progress email for three weeks (section 7).

## 4. What is sent

The catalog (`catalog/notifications.yaml`) has 23 types: 11 confirmed in code or settings, 3 observed (the practice reminder, the streak saver and the widget), 9 published.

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

Three of them reached our install: `practice`, `streak_saver` and `remove_and_resend_silent` [observed: EV-0126, EV-0129, EV-0131].

**What a received push carries** [observed: EV-0126, EV-0131]. The two practice pushes of 2026-12-03 were Firebase data messages with 29 keys each (the later ones with a sender's name carried one more object): title and body, an icon URL, a template id, two layouts for Android 12 and later, the user as the server sees it, switches for the phone (grouping by type, a stale rule, `resend_driver` backend) and tracking properties with a retry count. Normal priority, a lifetime of 28 days, no collapse key. The streak saver has 27 keys: it lacks the streak-frozen field and some flags of the practice push, and adds a hint, `streak_saver_live`, and a timer that runs out at 00:00 [observed: EV-0131].

**The words** come from the server, by the day [observed: EV-0126, EV-0134]; the app holds only a fallback title and some button labels [confirmed: EV-0067, EV-0080]. Four of our install's pushes carried a sender's name and avatar: the first "I miss you!" and the three of the day after the streak's last evening, one of them as a message from the character Lily [observed: EV-0134]. The streak saver's words followed the freezes held: "Don't use your last Streak Freeze", then "0 Streak Freezes left" [observed: EV-0134].

**What the phone does with a push** [confirmed: EV-0068, EV-0072, EV-0073, EV-0080, EV-0110, unless marked]:
- By the code read, it ignores a streak saver that arrives before 20:00, and any push that carries an intended date other than today; none of the 12 pushes of the first return carried one, and every streak saver received arrived after 20:00, so neither gate was seen at work [confirmed: EV-0068; observed: EV-0126, EV-0131, EV-0134].
- It posts a delivery unless the one just before it carried the same id: of twelve deliveries at the first return it posted the first of each id; at the second, interleaved repeats were each posted, 27 posts from 53 deliveries [observed: EV-0126, EV-0135].
- It picks the channel, and so the sound, from the type and the payload's flags: practice pushes, churn-prevention or not, went to a practice channel that vibrates (one from Lily to another), and the streak saver to one with high importance [observed: EV-0126, EV-0131, EV-0135].
- It creates each channel when the first notification on it is built. After the yes walk the app had no channel; the first push created the first [observed: EV-0117, EV-0126]. So a new user cannot switch a category off before receiving one [inferred from EV-0072].
- On the server's order (`remove_and_resend_silent`) it cancels a notification that is still showing and posts it again as new [observed: EV-0129].
- At a daily job near 04:00 it cancels any of its notifications posted more than 48 hours before [confirmed: EV-0138; observed: EV-0145].
- On a tap, the app's own trampoline screen starts the app, and two seconds later the app starts its lesson screen by itself; offline that screen closed itself at once. The shade empties at the click [observed: EV-0148].
- When the user's saved timezone differs from the phone's, the code sets out to report the phone's, without the app being opened; the step that sends it did not decompile, and it did not run at every start of the app [confirmed for the handler: EV-0125; the sending inferred; observed: EV-0128]. On our install a fault of the emulator moved the phone to GMT, and the server's user record followed within hours, without an open [observed: EV-0123, EV-0126]. Which request told the server was not seen; the widget's request carries the zone too [observed: EV-0128]. Whether that moved a send is not known.

**Beyond pushes on Android:** the streak alarm, the icon with its 212 alternative launcher entries (each an icon with a name), the widget, and the phone's own reminder (section 2) [confirmed: EV-0065, EV-0077, EV-0080]. Of these, the icon and the widget were seen at work, offline, on both installs [observed: EV-0145, EV-0146, EV-0151].

**On the web:** a web push whose payload decides everything, and a streak nudge in the page [confirmed: EV-0034, EV-0049]. **By email:** the practice reminder, the weekly progress email and six more kinds known as settings switches, all on for the one new web user we created [confirmed: EV-0047, EV-0049]. No email and no web push has been received. What follows the stop is laid out by days in `flows/decision-logic.md` section 3.1.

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

**What two opens of the no install showed, offline** [observed: EV-0150]. At 6.7 days after its asks: the plain home path. At 14.7 days: "Welcome back! It’s so good to see you again!" with a mini review, then the sign-up's profile ask again, then the home path. No ask for notifications at either, although the home message's conditions as we read them were met at both [confirmed: EV-0109]. Offline, this does not say whether that message needs the server. No lesson starts offline on these installs, so the ask at a lesson's end could not be reached (Q-040) [observed: EV-0148].

**Android: the streak alarm** [confirmed: EV-0097, EV-0098, EV-0101]. Offered at the end of a lesson to users who already allow notifications. Five steps: the offer, a time (20:00 to 23:00 in the default picker), the system page for exact alarms, the system page for full-screen alerts, and a confirmation.

**The web, as served to one new visitor on 2026-11-30** [observed: EV-0039, EV-0040]: the same order in short. Course, motivation, the daily goal, then the primer over an imitation of the browser's dialog. BLOCK moves on and leaves the browser's permission undecided. ALLOW and the main button request the real dialog [confirmed: EV-0041].

**iOS, from Duolingo's own walkthrough and one third-party capture** [published: EV-0022, EV-0023]: the motivation question, a goal commitment, the same primer sentence above a mock of the iOS dialog, a widget promotion right after, and a 7-day streak goal after the first lesson. No public source shows the real system dialog or a refusal.

So the three platforms share one design: the ask follows a commitment, it comes on Duolingo's own screen in the user's terms, and a no there costs Duolingo nothing, because the system's one real ask stays unused.

## 6. Who decides

| Decision | Where | Label |
|---|---|---|
| That a practice reminder or a streak saver is sent, and when | The server: both reached our install through Firebase, most of them sent while the phone was off. Duolingo states the timing; on one install the reminder counted from a contact that was no lesson, and the streak saver's hour moved | published: EV-0042; observed: EV-0126, EV-0134; the contact inferred from EV-0127, EV-0134 |
| A second practice push a day, flagged churn prevention | The server, on one install that was off and had confirmed nothing; who gets it and why is not known | observed: EV-0126, EV-0134 |
| What a push says | The server: title and body come in the payload, on Android and on the web, and changed by the day | confirmed: EV-0067, EV-0034; observed: EV-0134 |
| Which reminder template, 2020 | A learning system on the server | published: EV-0003 |
| The default reminder time and mode | The server sets them on the new user | confirmed: EV-0047; observed: EV-0118 |
| Whether a push is shown, on which channel, with which sound | The phone, from the type and the payload's flags | confirmed: EV-0068, EV-0072, EV-0073; observed: EV-0126 |
| A copy of a push an hour later | The server, on our install, by a silent re-post; the phone, when the push leaves the re-send to it | observed: EV-0129, EV-0132; confirmed: EV-0156 |
| A copy at 23:50 | The phone, in an arm the server assigns, after its own one-hour copy of a streak saver posted before 23:00 | confirmed: EV-0078, EV-0155 |
| The streak alarm, the icon, the widget, the phone's own reminder | The phone. The icon ran offline for a week after the last open, on both installs | confirmed: EV-0077, EV-0085, EV-0102; observed: EV-0145, EV-0151 |
| What the home screen says about a used freeze and a lost streak | The widget, offline, by a count that is not its saved user's (two freezes throughout) and whose source was not found; the server's payloads did not match it in time (one freeze at 16:21 on 12-05, after the card had said none); no push of a used freeze or a lost streak arrived | observed: EV-0134, EV-0146 |
| Clearing old notifications | The phone, after 48 hours | confirmed: EV-0138; observed: EV-0145 |
| When to ask for the permission again | The phone, in the arm the server assigns | confirmed: EV-0094 |
| Whether a practice push vibrates | The phone, on the server's 2-hour response rate for that user (0.3 or less) | confirmed: EV-0106 |
| A free streak freeze at app open | The phone: its decision at app open says yes on the server's return probability (0.5 or less, after 7 days, or 3 in `cooldown`) or predicted lift, in the arm the server assigns. That a yes gives the freeze is read from the names around it; the callers, and a random path that skips the test, were not read | confirmed: EV-0107, EV-0152; the award inferred from EV-0108 |
| Whether the web asks for permission | The page: one call site in the loaded scripts, reached from the primer | confirmed: EV-0036, EV-0041 |
| Who sends the stop notice | Not stated. Probably the server: the app holds none of its words, and it knows a push kind named `passive_aggressive`, the CEO's word for this notice, which it treats as a sibling of the practice reminder | inferred from EV-0020, EV-0121 |

In short: the server decides every push we received and writes every word, and on our installs it also did the repeating. The phone decides how a push is shown and keeps the home screen by itself, and the server steers the phone through experiment arms and per-user values. The fuller model is `flows/decision-logic.md`, with the Android table in its section 5.

## 7. What the combinations show

The simulator replays six timelines for every combination of 21 dimensions that can exist: settings, phone, experiment arms, per-user values, the streak freezes held, whether the user can be reached by email, and the two server rules read from our install (the churn-prevention push and the re-post an hour after a delivery). That is 55,050,240 combinations, grouped exactly by the transcript they give (`longitudinal/matrix.md`; the reading is in `longitudinal/README.md`). Everything in this section is inferred: it is computed from rules whose own labels run from confirmed to inferred. The numbers below are for the two server rules switched off, as they were first computed (19 dimensions, 13,762,560 combinations); the rules of the clock runs left them unchanged.

- **On a timeline with a missed day, the phone's arms would multiply what the server sends.** For a steady learner who misses none they add little. For a user without freezes:

  | Timeline | Days | The server's rules alone | With every phone extra | Most in one day |
  |---|---|---|---|---|
  | Steady morning learner | 14 | 12 / 1 | 15 / 4 | 4 |
  | Late-evening learner with one missed day | 12 | 12 / 12 | 37 / 43 | 6 |
  | Evening learner who lapses | 40 | 14 / 14 | 34 / 34 | 6 |
  | Evening learner in five runs | 61 | 57 / 57 | 137 / 165 | 6 |

  Each pair is with smart scheduling on, then off. The phone's extras are its own reminder, the one-hour copies (for pushes that leave the re-send to the phone, with the server's re-post and the churn-prevention push off), the arm of the 23:50 copy and a streak alarm at 20:00. The 23:50 copy adds nothing at a streak saver of 22:00. Recomputed on 2026-12-08 with the rules after Q-045 (version 2 had 39 / 45, 35 / 35 and 141 / 169, and seven a day, from a 23:50 copy on every missed day) [inferred from EV-0155, EV-0156]. None of the extras fired on our two installs offline, and most could not have (section 1, point 5).
- **On the one install we read, the server sent more than Duolingo's account of the streak pushes.** Duolingo describes two notifications a day "related to your core streak"; our install, a trial user who stayed away with the phone off, got three pushes a day, and on the one evening watched a re-post of each one still showing (section 3). With the two server rules switched on, the largest number of notifications any combination is shown rises on every timeline, for example from 48 to 68 on the 12 days of the late-evening learner, and the distinct transcripts go from 4,000 to 11,680 on four of the six timelines [inferred from EV-0126, EV-0129, EV-0134]. (Version 2 said 51 to 84 and 7,840 to 30,880. Since the reading of the raw instructions on 2026-12-08 the simulator gives a user the server's re-post or the phone's own copy, not both: the phone stands down when the push hands the re-send to the server [confirmed: EV-0156], and that the server does not re-post a push it left to the phone is assumed [inferred]. By the path read, the 23:50 copy never follows a streak saver at 22:00 [confirmed: EV-0155].) That is what the rules imply if every user is treated as our install was, which nothing shows.
- **The count comes from independent switches.** Once every rule fires on a timeline, the switches set the number of distinct transcripts, not the timeline: 200 on each timeline with a missed day, for a user without freezes and without email, with the two server rules off (392 until the recount of 2026-12-08, when the 23:50 copy still split them; it follows only a one-hour copy posted before 23:00 [confirmed: EV-0155]). The Android layer is a set of add-ons, each behind its own flag or arm.
- **Smart scheduling decides who is reminded every day.** On, a steady learner is reminded half an hour before the usual time, on lesson days too. Off, the reminder comes at 17:00 on a day without a lesson by then: once in 14 days for a morning learner, nearly every day for an evening learner.
- **The streak alarm's time, against the learner's hour, decides how often it goes off.** Picked before the usual lesson, nearly every day. Picked after, on missed days only.
- **A streak freeze forgives the day and extends the chain.** A covered day keeps the streak alive, so the streak saver and the 21:00 icon come again the next night, and on the phone's arms the copies and the alarm too. After a stop, a learner with no freeze gets that chain for one night, and one with two freezes for three. On our install the streak saver did come on the three evenings that two freezes allow, with two, one and no freezes held (H-14) [observed: EV-0131, EV-0134].
- **With notifications off, the chains thin out to two:** the asks and the icon. The asks need a lesson. The icon needs a live streak or an open of the app within the last six days: on two installs it ran through the sixth day after the last open, the one that declined the permission included [observed: EV-0145, EV-0150, EV-0151]. From the seventh day after the last open, no notification and no icon reaches the user; a widget, if one was added, goes on counting [observed: EV-0147].
- **Email needs neither the permission nor a streak.** For a user with an account, the rules send a reminder email on each of the first six days away, a "last reminder" on the seventh, and a weekly progress email for three weeks. So email outlasts the last push by about a week, and it is the one chain that still reaches a user who said no to notifications and stopped. These rules come from two inbox records of signups who did no lessons and from one statement by Duolingo; the hours, the weekday and the three weeks are placeholders [inferred from EV-0050, EV-0052, EV-0053]. After that the rules send nothing: the seasonal campaigns and the prompts to friends are not rules.

**What limits this reading.** The counts weigh every value equally, so they are not shares of users. The simulated user never taps or swipes, so copies are counted at their most. The simulator stacks every arm and flag, and Duolingo may keep some apart: with smart scheduling off, the phone's own reminder lands at the same minute as the server's, which looks like a stand-in and not an extra. The two installs we read were control and not eligible for the contextual re-asks, the streak alarm and the targeted one-hour copy [observed: EV-0119]. That is two draws, not a rate.

**How the simulator holds up against what was seen.** Fed the observed send times, its delivery rules give the phone's own counts exactly: 12 messages and 2 posts at the first return, 53 and 27 at the second. Ten of the install's 15 sends fall within the stated distance of its rules; the streak saver's three hours, its re-post and the second churn-prevention push do not, and the test names each [inferred from EV-0126, EV-0134, EV-0135]. Against the clock runs it matches 37 of the 38 icons the phones showed and names the one other [observed: EV-0137, EV-0145, EV-0149, EV-0151].

## 8. Why it is built this way

`psychology.md` takes the levers one by one: twelve levers from public sources and the web, each with what Android adds, seven from the Android code (its sections 2.13 to 2.19), and since 2026-12-08 four from the received pushes and the clock runs (2.20 to 2.23). Reasons are marked `published` only where Duolingo states them. The five that carry most of the design:

- **A cue near the user's own time.** Stated: yesterday's practice time is the best predictor of today's, and the aim is a habit "like brushing your teeth" [published: EV-0042, EV-0043]. On our install the cue kept a day's distance from the last contact, lesson or not [observed: EV-0127, EV-0134; that a contact moves it inferred].
- **Loss, once there is something to lose.** Stated: "once you get to seven days, loss aversion kicks in" [published: EV-0042]. Before that the product works with goals and next steps [inferred from EV-0042, EV-0014, EV-0049].
- **Habit framing for the ask.** Stated: copy about building a habit got 5% more opt-ins than copy about reminders that keep the streak (2021) [published: EV-0014]. A line about learning success beat "Duolingo needs to send you notifications" by 8% among German learners, with no significant effect in Spanish [published: EV-0044].
- **A character who can be let down.** Stated: the stop notice "gets people to come back a lot because they feel bad" [published: EV-0020]. On our install the words went from "Ready to practice?" to "I miss you!" to "I'm not above begging" over four days, with a sender's face on four of them [observed: EV-0126, EV-0134].
- **Restraint.** Stated: "protect the channel" [published: EV-0013].

**What the Android app adds to this picture.** These are our readings of the code, the walks, the received pushes and the clock runs; Duolingo has not stated a reason for any of them [inferred from the evidence cited in each line].
- **Commitment before each ask.** The permission is asked two screens after "I'M COMMITTED", and in the no walk the second ask came right after "A streak is born!" [observed: EV-0112]. The streak the user has just been given is named in the ask: "Protect your 1 day streak".
- **A cheap no, repeated.** A no on Duolingo's screen keeps the system's dialog for later, and the code holds a schedule for asking again, with a different hook each time [confirmed: EV-0094, EV-0095].
- **Asks without a refusal.** The widget, the streak and the streak goal are set up with one button [observed: EV-0112, EV-0116].
- **Urgency that rises through the day, on a quiet surface.** The icon steps at 12:00, 18:00 and 21:00 [confirmed: EV-0102; observed: EV-0124, EV-0130, EV-0151], and under one experiment a last streak saver comes ten minutes before midnight [confirmed: EV-0078]. By headline, two of the four re-ask hooks are a loss or a warning [confirmed: EV-0086, EV-0110].
- **Surfaces that need no permission.** The icon's week ran on the install that declined as on the one that accepted [observed: EV-0145, EV-0151], and the app has a widget offer written for users with notifications off [confirmed: EV-0086, EV-0096].
- **A loss counted on the home screen.** Offline, the widget counted the days away by a rule in the client with no last step (what it shows online, where the server also sends it cards, was not seen), and the icon and widget, not a push, told our install that its freezes were spent [observed: EV-0134, EV-0146, EV-0147; confirmed: EV-0142].
- **No friction back.** A tap on the reminder went into a lesson by itself, and a return after weeks was met with a welcome [observed: EV-0147, EV-0148, EV-0150].
- **Treatment fitted to the user.** A user who seldom responds within two hours gets a practice push on a channel that vibrates. The server's estimate of whether the user returns tomorrow feeds the decision on a free streak freeze; read as smali, the decision says yes at a probability of 0.5 or less [confirmed: EV-0152], so, if a yes gives the freeze as the names around it say, to the users the server expects to lose [inferred from EV-0108, EV-0152] (version 2 said "above 0.5", from a comparison the decompiled tree printed reversed).

The restraint Duolingo describes is about what the server sends. What our install received was more than Duolingo describes: three pushes a day, each sent up to six times to a phone that was off and posted again an hour after its delivery. The phone's own layer, where it is switched on, adds more of the same; on our installs it was off. The app does limit itself in one place: it clears its own notifications after 48 hours [confirmed: EV-0138; observed: EV-0145].

## 9. What transfers

`playbook.md` has twenty-five principles, each with its limits, and thirteen practices it advises against copying without a decision. In build order: give the user an asset; ask after a commitment, on your own screen, in the user's terms; send the cue when the user was free yesterday; one late deadline for those with something to lose; a budget and a stop rule before the volume grows, with one budget for server and client; a voice and a rotating pool of copy; forgiveness; surfaces that do not spend the push budget; measurement against a holdout.

What Android added, as principles 18 to 22: after a no, ask again with another reason, further apart, up to a cap; let the urgency rise on a quiet surface before it rises in messages; offer the committed user an alarm of their own; decide in one place what the client may add to what the server sends; and put each add-on behind its own switch. Principle 4 also says to keep the system's one real ask unspent until the user says yes on your own screen.

What the received pushes and the clock runs added, as principles 23 to 25: retry to a device, not to a person, and stop at the receipt; let a deadline message end with its deadline, everywhere it shows; and make the tap land on the action. Two more practices are in the list not to copy: a count of days away with no end, and a second push a day outside the stated budget.

## 10. The evidence, and how far it goes

- **Sources.** 151 entries in `evidence/index.yaml` on 2026-12-08: 49 publications, 38 readings of the Android app's code and resources, 21 outputs of rea, 32 observations on the emulator, and 11 pieces of web evidence.
- **Audited so far.** Four rounds of adversarial audit, with three skeptics per claim, and each changed a lot:
  - public sources: 65 claims, 9 real fixes
  - the web notes and the ask catalog: 21 of 47 claims corrected
  - the Android notes and the copy file: 37 of 50 claims corrected [confirmed: EV-0110]
  - the first received pushes (the reminders of 2026-12-03): 25 claims, 11 upheld, 7 fixed, 7 reviewed
  - this report's version 1, on 2026-12-02: 25 claims, 5 upheld, 16 corrected, 4 reviewed. The corrections were mostly scope: one walk or one user written as the rule, a qualifier dropped from a simulated number, and a label that covered more than its evidence.

  Not audited: the streak saver and the three days read from the queue, the five clock runs, the lines new in this version, the psychology file and the playbook since version 1, and the decision logic. Read them with those rates in mind.
- **One build, two installs, one emulator.** Everything about Android is 6.106.7. The app ships about weekly [published: EV-0009].
- **One install for the real sends.** A trial user without an account, which did one lesson and was never opened again, in the control arms. For four days its sends are known to the second; what the phone would have shown at each hour is known only for the two watched evenings.
- **Clock runs are offline.** No server, so nothing the server would have sent in those days is in them, no lesson starts, and Android's own timers driven by time since boot do not move with a hop.
- **Code that did not decompile.** 1,598 method bodies, among them the push builder, the follow-up workers and the method that picks the icon [confirmed: EV-0110, EV-0144]. The follow-up workers, the icon's decider, the free-freeze arms and the control re-ask were read as raw instructions on 2026-12-08 (Q-045) [confirmed: EV-0152, EV-0153, EV-0155, EV-0156, EV-0157]; the rest was not, and nothing here proves that something is absent.
- **One weak link in the stated timing.** The 22:00 has one source, a podcast read in a third-party transcript [published: EV-0042], and our install never got the streak saver at 22:00.
- **Age.** The learning system that picks the copy and the dataset are from 2020.

## 11. Unknowns

**Resolved since version 1:** what one real push looks like, end to end (Q-043); the count, hours and words of four days of real sends to one install (Q-055); whether the phone posts anything of its own offline, where no push comes for it to follow (no, in up to 37 days on two installs; Q-050); whether a held freeze keeps the streak saver back (not on our install, on the two evenings with a freeze held; H-14). **Read as raw instructions on 2026-12-08 (Q-045; apktool's smali for the free freeze and the re-ask, jadx's fallback mode for the rest):** which pushes get the phone's one-hour copy (every type, unless the payload hands the re-send to the server, or the targeted treatment narrows it to 15 types once two of the user's dates, read as the account's age and the last return, are over 14 days back), what chains the 23:50 copy (the phone's own one-hour copy, before 23:00), which free-freeze arm uses which threshold (0.5 or less; 7 days, or 3 in `cooldown`), that the control-arm re-ask stops at two by its counter unless a reset whose trigger was not traced clears it, and what ends the icon's week (6 days after the app last came to the foreground, or after the last day the streak was extended) [confirmed: EV-0152, EV-0153, EV-0155, EV-0156, EV-0157]. Partly open still: what the callers do with a free-freeze yes, and the re-ask's other gates (row 20).

| # | Unknown | Question | What would resolve it |
|---|---|---|---|
| 1 | Whether the pushes stop after the seventh day; what the reminder did on days 5 to 8 | Q-058 | One short reconnect, 2026-12-09 to 2026-12-11 |
| 2 | Which contact moves the reminder's hour, what sets the streak saver's hour, and when the server books a freeze as used | Q-058, Q-055 | More sends narrow it; the server stays a black box, so inferred at most |
| 3 | Who gets the churn-prevention push and the server's re-post, and why a second churn push came on the fourth day | Q-058 | More installs or more days; public statements |
| 4 | Whether a push for a used freeze or a lost streak is ever sent: none arrived, and one with a short lifetime could have expired | Q-058 | A reconnect inside such a push's lifetime |
| 5 | Whether the phone's own reminder runs in its arms and beside the server's push or instead of it; which value of `resend_driver` the server writes for which users; and the phone's one-hour copy seen at work (read in code only) | Q-046 | Our own payloads, offline (ADR 0005): one without `resend_driver` shows the phone's copy |
| 6 | Which icon the second morning shows: the branch of the code that was read uses yesterday's day summary, not a count of freezes, but the saved files read on the device would give a lost streak where a frozen icon showed, so the decider's inputs lie elsewhere; the picker of the frozen icon and an override were not read | Q-045 (parked) | Single fields of those saved records on the snapshots, offline |
| 7 | An active day on a device, and the ask at a lesson's end in the control arm | Q-040 | One lesson on the no install, online on the real clock |
| 8 | Whether the home message for notifications that are off needs the server | Q-040 | The same online session |
| 9 | How many users are in each arm, and whether the arms ever all hold for one user | Q-044 | Not from two installs; public statements at most |
| 10 | The second half of the Android permission flow: a no on Android's own dialog, the denial for good, a yes on the second ask | Q-040 | A third walk |
| 11 | The push-token registration and the settings traffic on Android | Q-041, Q-005 | A capture through the proxy |
| 12 | When the server sends the lapse, friend, quest, league and sales kinds, and what the phone does with each | Q-051, Q-046 | Our own payloads for the phone's side; the server's side not from outside |
| 13 | What follows the stop beyond "weekly" and "every few weeks", the hours and days of the emails, and what restarts the reminders | Q-055 | A test inbox |
| 14 | On the web: the browser's real dialog, what follows a grant, which types are sent as web push | Q-055 | A second walk that allows, and a subscribed browser |
| 15 | Anything first-hand about iOS | Q-060, Q-061 | Out of scope: no device, no decryption |
| 16 | A total cap per day, and whether the repeats, the re-posts and the phone's copies count toward it | Q-055 | Counting real sends over more users |
| 17 | What a tap opens with a network: offline the lesson screen closed itself at once | Q-040 | The online session of row 7 |
| 18 | What picks between the two welcome-back screens ("Am I dreaming? You came back!" after 31 days, "Welcome back!" 8 days after the last open), and whether either needs the server | Q-050 (answered; open reading) | The screens' code, read statically |
| 19 | Whether a start of the app that is no open (a push that wakes it, a widget tap) restarts the icon's week; the code counts the foreground only, untested | Q-045, Q-046 | One of our own payloads delivered offline, and the alarm dump after it |
| 20 | Code not read: what the callers do with a free-freeze yes and the random path that skips its test; the control re-ask's other gates and the trigger of its counter's reset; the condition of the sign-up's "unhinged" icon timers, which fired and showed nothing; `StreakAlarmReceiver`'s actions; where the widget's freeze count comes from ("No streak freezes!" with two held) | Q-045 (parked) | One method at a time, as raw instructions |
| 21 | Whether the server re-posts a push that left the re-send to the phone, so that a user would get both copies | Q-046 | Not from the phone; a received push without `resend_driver` would show the phone's side |
| 22 | How the server picks the words and the hour today; the published model is the learning system of 2020 | Q-071 | Public statements; from outside, inferred at most |
## 12. Deliverables

| # | Deliverable | State on 2026-12-08 |
|---|---|---|
| D1 | Notification catalog | 23 types: 11 confirmed, 3 observed, 9 published. Two kinds of push received, and the server's silent re-post |
| D2 | Ask catalog | 24 asks: 13 Android (from the code and two walks), 5 web first-hand, 6 iOS published |
| D3 | Lifecycle flow model | Generated from the rules; since the clock runs the dormant state has the icon's week after an open |
| D4 | Decision logic | Version 1 for Android (section 5), with the received pushes in part; the rest version 0; not audited |
| D5 | Platform notes | Android version 1 from the code, with the sign-up, the received pushes and the clock runs from the device; web and iOS version 0; traffic not started |
| D6 | Simulated record | Transcripts, the combination matrix of 21 dimensions, four days of real sends and five clock runs, each replayed by a test |
| D7 | Psychology | Version 2, with the received pushes and the clock runs; not audited since version 1 |
| D8 | Playbook | Version 2, with the received pushes and the clock runs; not audited since version 1 |
| D9 | This report | Version 2 |
| D10 | Simulator | Tested, with property tests over generated users and replay tests against the real sends and the clock runs |
