# Psychology analysis (D7)

Question: Q-072. Version 2, written 2026-12-08, with the received pushes and the clock runs. Version 1 (2026-12-02) was written before any notification had been received, version 0 (2026-11-30) before the Android work. The lines new in version 2 have not been audited (Q-080).

This file explains why Duolingo's notifications and asks are built the way they are: which psychological lever each one pulls, and what that does for retention. The facts it builds on are in the catalogs (`catalog/notifications.yaml`, `catalog/asks.yaml`), in `flows/decision-logic.md`, in `web/README.md`, in `android/README.md` with `android/copy-templates.md`, and in `longitudinal/README.md`.

How to read it:
- A sentence about what Duolingo does carries the label and the ids of its evidence, as everywhere in `findings/`.
- **A reason is `published` only when someone at Duolingo stated it.** Every other reason is ours and is marked `inferred`. Duolingo has stated no reason for anything that is known only from the Android code.
- A line about a general mechanism cites `[literature: EV-0046, entry n]`. EV-0046 is a bibliography of general psychology, checked against library records and abstracts. It says nothing about Duolingo. Where an entry's claim could not be read in the source itself, the line says so.
- Numbers from Duolingo's experiments are quoted as Duolingo gives them. Most come without a date, a sample size or an interval.
- A sentence about what the simulator shows is `inferred` and names the evidence of the rules behind it. A simulated event is not evidence.

What version 1 rests on:
- public statements, Duolingo's public 2020 dataset, the web client's code, and three passes over the website without an account
- the Android build 6.106.7, read in its code and its English strings, and audited at the P3 gate (EV-0110)
- two walks of the Android sign-up on one emulator, one saying no and one saying yes, and the experiment arms those two installs stored
- the simulator, which replays the rules read from all of this

What version 2 adds:
- what the server sent to ONE Android install in the four days after its one lesson: 69 messages, 12 notifications and three silent re-posts, with their words [observed: EV-0126, EV-0127, EV-0129, EV-0131, EV-0132, EV-0134, EV-0135]. The install is a trial user without an account, in the control arms, never opened again after its lesson
- five offline clock runs on the two installs, up to 38 days, with one tap and three opens: what the phone does with no server [observed: EV-0137, EV-0145, EV-0147, EV-0148, EV-0149, EV-0150, EV-0151]

So this is an analysis of the design as described and as coded, of the Android sign-up as shown on one device, and of the messages as delivered to one user who stayed away. It is not an analysis of an active learner's messages, of email or of web push: none of them has been seen.

## 1. The design in fourteen sentences

The system is not one loop. It is a set of chains, each with its own trigger, sender and stop (`REPORT.md` section 2). The sentences below go through them.

1. **Most of the chains work on one moment: a day that still has no lesson.** The reminder, its copy, the streak saver and its copies, the streak alarm, the phone's own reminder, the icon and the widget all act on that day [published: EV-0042, EV-0010; confirmed: EV-0078, EV-0085, EV-0099, EV-0102; the one-hour copy inferred from EV-0079, EV-0110].
2. **Duolingo describes two notifications a day that are tied to the streak, both about one decision.** A practice reminder, and a streak saver at 22:00 if the streak is not yet extended that day [published: EV-0042]. Timing, copy and voice vary inside these two slots (`N-PRACTICE-REMINDER`, `N-STREAK-SAVER`). They are not the whole push channel: the Android build knows 65 kinds of push [confirmed: EV-0069].
3. **The reminder is a cue placed on the user's own rhythm.** By the account of Duolingo's retention PM in 2024, it goes out 23.5 hours after yesterday's practice, because the time of that practice proved the best indicator of when the user should practice today [published: EV-0042, EV-0043]. The CEO gave it as 24 hours in 2023 [published: EV-0004].
4. **Before day 7 the product builds an asset, and after day 7 the asset does the work, by Duolingo's account.** Its retention PM says retention rises with each streak day up to the seventh, and that then "loss aversion kicks in" [published: EV-0042]. That is his reading of a retention curve, so of a correlation. On Android the asset is used as a stake much earlier. In the one no walk, an ask five minutes after the refused primer read "Protect your 1 day streak with daily reminders!" [observed: EV-0112; confirmed: EV-0115].
5. **The loss is padded, so that it stays a motivator.** A streak freeze forgives a missed day, and a lost streak can be earned back [published: EV-0015, EV-0042].
6. **The permission is asked for as a service to the user's own goal, shortly after the user has set one.** On the web the primer follows the daily-goal screen [observed: EV-0039, EV-0040]. In the two Android walks it came two screens after the daily goal with its button "I'M COMMITTED" [observed: EV-0112, EV-0116]. Its one sentence is about habit, and it is the same sentence in the Android strings, on the web primer we walked and in Duolingo's 2024 walkthrough of iOS [confirmed: EV-0083; observed: EV-0040; published: EV-0022].
7. **A refusal is taken by a screen that does not spend the real dialog, and it is not the last ask.** On the web, a "no" on the primer left the browser's permission untouched [observed: EV-0040]. In the one Android no walk, the system's dialog never came, and the app asked again 5 minutes 12 seconds later [observed: EV-0112]. In the code, both ways of saying no on the Android primer move on without launching the system dialog [confirmed: EV-0109, EV-0110]. After that the code holds a schedule of more asks, up to 8 or 12 in two arms of one experiment [confirmed: EV-0094, EV-0095, EV-0109].
8. **On Android the deadline is shown as well as sent, and it grows through the day.** On a day without a lesson while a streak is alive, the code sets alarms that re-check the home-screen icon at 12:00, 18:00 and 21:00. In the release build they are inexact, so Android may run them late [confirmed: EV-0102, EV-0103, EV-0109]. Under one experiment the phone schedules a last copy of a streak saver for 23:50; whether the push or its one-hour copy triggers that was not resolved [confirmed: EV-0078; the trigger inferred from EV-0080]. Offline, on two installs, the icon was seen at work, on the install that declined the permission too; the 23:50 copy did not come on the one evening that was watched [observed: EV-0130, EV-0132, EV-0145, EV-0151].
9. **A character sends the messages, and that makes guilt available.** By the CEO's account all of Duolingo's notifications come from the owl, and the localization team calls its tone "playfully passive-aggressive" [published: EV-0004, EV-0044]. Not all do: a friend's nudge comes from the friend (2.9), and the streak alarm speaks in the user's voice (2.16). The Android build knows a kind of push named `passive_aggressive` [confirmed: EV-0121].
10. **The channel is treated as something that wears out, in what Duolingo says about its sends.** A former product chief wrote in 2023 that the number of pushes could not be raised without strong justification and the CEO's approval. In 2020 the reminder's copy was chosen with a penalty for templates sent recently. The reminders stop, with a notice, after five days without practice by a statement of 2022, and after seven by statements of 2023 and 2025 [published: EV-0013, EV-0003, EV-0020, EV-0004, EV-0050]. That the server does all three is our reading [inferred from EV-0067, EV-0121]. What reached our one install works the other way, and it came from the server: three pushes a day where Duolingo describes two, each sent up to six times to a phone that was off, and the showing ones posted again an hour after their delivery [observed: EV-0126, EV-0129, EV-0132, EV-0134]. The phone's layer, where its experiments are switched on, would add more of the same [confirmed: EV-0078; the one-hour copy inferred from EV-0079, EV-0110]; on our two control installs it posted nothing of its own [observed: EV-0145, EV-0151].
11. **Defaults do the rest.** The one new web user we created and both Android installs held a practice reminder by push and by email, switched on, at 17:00 with smart scheduling. Each was a trial user on the server, without a profile or an email address [confirmed: EV-0047; observed: EV-0118]. No screen we walked asked about email or about a reminder time; the web walk ended at the primer [observed: EV-0039, EV-0112, EV-0116].
12. **The treatment is fitted to the user, and every step is measured.** Each install stored 554 experiment entries with its arms, which by their fields are the server's assignments [observed: EV-0119; the source inferred]. The app fetches two per-user values from the server: a response rate and a probability of returning tomorrow [confirmed: EV-0106, EV-0107, EV-0108]. The app reports each push when it arrives and when it is tapped, and each ask when it is shown and answered [confirmed: EV-0088, EV-0089, EV-0090, EV-0091].
13. **After the stop the sender changes.** Duolingo names three things that reach a user who is gone, on different timescales: a weekly progress email in the first weeks, campaigns at set times of the year, and prompts to the friends of a user gone for months [published: EV-0050]. Reading them as one sequence is ours. None of it has been seen first-hand.
14. **On the home screen the loss is counted, and the way back is short.** Offline, the icon and the widget told our install that its freezes were spent and its streak gone, where no push that reached it did, and the widget went on counting the days away ("1 week without you", "37 days waiting for you") [observed: EV-0134, EV-0146, EV-0147]. A tap on the reminder went into a lesson by itself, and a return after weeks was met with "Am I dreaming? You came back!" [observed: EV-0147, EV-0148].

## 2. The levers

Each lever has the same lines: the general mechanism, where Duolingo uses it, the reason Duolingo gives, our reading, and what is known about the effect. Sections 2.1 to 2.12 keep their numbers from version 0. Sections 2.13 to 2.19 came with version 1, from the Android work. Sections 2.20 to 2.23 are new in version 2, from the received pushes and the clock runs; the levers with no evidence yet moved to 2.24.

### 2.1 A cue at the user's own time (`habit_cue_timing`)

- **Mechanism.** A behavior happens when motivation, ability and a trigger meet at the same moment [literature: EV-0046, entry 6]. Repeating a behavior in the same context makes it automatic, over weeks to months [literature: EV-0046, entry 4].
- **Where.** `N-PRACTICE-REMINDER` goes out 23.5 hours after the last practice while smart scheduling is on, which is how a new user starts [published: EV-0042, EV-0043; confirmed: EV-0047]. With that delay a user with a steady hour gets the reminder half an hour before it, every day (`longitudinal/transcripts/active.md`). Both Android installs stored smart scheduling on and a time of 17:00, and neither walk met a screen that asks for a time [observed: EV-0118, EV-0112, EV-0116].
- **Stated reason.** "We assume that whenever you used our app was a good time for you to use the app that day", and the aim is "to make it like brushing your teeth" [published: EV-0043]. Duolingo used to let users choose the time. It found that yesterday's behavior predicts better than the user's own plan, because "life gets in the way" [published: EV-0042].
- **Our reading.** The reminder is timed for ability and not for attention: it arrives when the user has shown that they are free [inferred from EV-0042, EV-0043]. The half hour matters. At 24 hours the reminder would arrive as the user sits down. At 23.5 it arrives just before [inferred from EV-0042]. For a steady user it therefore precedes a lesson that would have happened anyway, which is why the share of reminders followed by a lesson says little about what a reminder causes [inferred from EV-0003, EV-0033]. In the simulator this switch decides who is reminded daily: with smart scheduling on, a steady morning learner is reminded on 12 of 14 days, and with it off, once (`longitudinal/README.md`) [inferred from EV-0042, EV-0047].
- **Effect.** No number is published. Duolingo says more complex timing has been tried and that "what always wins is 23 and a half hours" [published: EV-0042].

### 2.2 The streak as something to lose (`loss_aversion`, `streak_commitment`, `urgency_deadline`)

- **Mechanism.** People value outcomes as gains and losses from a reference point, and a loss weighs more than an equal gain [literature: EV-0046, entry 1].
- **Where.** `N-STREAK-SAVER` at 22:00 on a day without a lesson [published: EV-0042]. `N-WIDGET-STREAK`, where Duo grows "more and more desperate as it nears midnight" [published: EV-0010]. `N-WEB-STREAK-NUDGE`, whose tips name the reset that follows a skipped day [confirmed: EV-0049]. On Android:
  - The streak saver has channels of its own, and the app adds a "Save Streak" button to it [confirmed: EV-0072, EV-0110].
  - The phone ignores a streak saver that arrives before 20:00 [confirmed: EV-0068].
  - The ask after a refused primer names the streak, in the one no walk on its first day: "Protect your 1 day streak with daily reminders!" (`A-ANDROID-FIRST-LESSON-NOTIF-ASK`) [observed: EV-0112; confirmed: EV-0115].
  - The control arm's later ask reads "Turn on reminders for when your streak is in danger!" (`A-ANDROID-SESSION-END-TURN-ON`) [confirmed: EV-0083].
- **Stated reason.** "Once you get to seven days, loss aversion kicks in, and you retain" [published: EV-0042]. The retention PM grants that a push at 10 PM sounds like spam, and says that users, because they care about the streak, see it "by and large as a positive notification" [published: EV-0042]. The former CPO calls the streak saver the first big win of the streak work [published: EV-0013].
- **Our reading.** The streak turns "come back to the app" into "do not lose what you built". The first is a company's request. The second is the user's own interest. Duolingo's VP of Growth drew the same line in 2017, between "Come back to Duolingo", which she called "super spammy and annoying", and "You have a goal. Reach your goal today." [published: EV-0043; the comparison with the streak is inferred]. The loss frame is kept for the moment when the loss is real and close: 22:00, with two hours of the streak day left, and the phone will not show a streak saver before 20:00 [inferred from EV-0042, EV-0016, EV-0068]. When Duolingo first asks for the permission it uses the opposite frame (2.4). After a no it changes to this one: both asks we know that follow a refusal are about a streak to protect [inferred from EV-0112, EV-0083].
- **Effect.** Over about four years of streak work, the share of daily active users with a streak of 7 days or more rose almost threefold, to more than half. That is a trend, which the former CPO puts down to that work [published: EV-0013]. Learners with a 7-day streak are 2.4 times as likely to come back the next day, which is a correlation [published: EV-0014, EV-0016].

### 2.3 Building the asset in the first week (`goal_gradient`, commitment)

- **Mechanism.** Effort rises as a goal gets closer, and a head start toward a goal raises the chance of finishing [literature: EV-0046, entries 2 and 3]. Agreeing to a small request makes agreeing to a larger one more likely [literature: EV-0046, entry 8].
- **Where.** A streak goal after the first lesson: the message "Reach a 7 day streak to start building a daily habit" in a post of January 2021, and a 7-day goal with a "Commit to My Goal" button in an iOS capture of about November 2026 (`A-IOS-STREAK-GOAL`) [published: EV-0014, EV-0023]. `A-IOS-GOAL-COMMITMENT` and `A-WEB-DAILY-GOAL` in onboarding [published: EV-0023; observed: EV-0039]. `N-WEB-STREAK-NUDGE`: "Day {num} of your streak starts tomorrow!" [confirmed: EV-0049 for the copy; that it comes at the end of a session, on streak days 1 to 3, is inferred]. In the two Android walks the user pressed a button that says commit three times in about ten minutes: "I'M COMMITTED" on the daily goal, "I'M COMMITTED" on "A streak is born!", and "COMMIT TO MY GOAL" on a streak goal of 7, 14, 30 or 50 days (`A-ANDROID-DAILY-GOAL`, `A-ANDROID-STREAK-GOAL`) [observed: EV-0112, EV-0116].
- **Stated reason.** Duolingo runs "more than average number of experiments" on taking a user from a streak of zero to seven days, because that is where retention climbs [published: EV-0042]. Renaming the goal screen's button from "Continue" to "Commit to my goal" was "a massive win". Adding a button to decline the 30-day goal was "almost just as big a win" as offering an easier goal, and choosing a harder goal for the user in advance lost. The PM puts this down to the user's own act of choosing [published: EV-0042].
- **Our reading.** Until day 7 there is little to lose, so the product works with goals and small promises: a daily goal, a streak goal, a named next day. After day 7 it can defend the streak (2.2) [inferred from EV-0042, EV-0014, EV-0049]. The same results say that a commitment has to be chosen. A goal the product picks, or one that cannot be declined, commits nobody [inferred from EV-0042]. The Android walks fit the first half of that and not the second: the user chose the length of each goal, but "A streak is born!" and the streak goal had no way to decline (2.14) [inferred from EV-0112, EV-0116].
- **Effect.** Milestone animations raised the day-7 retention of new learners by 1.7% [published: EV-0015]. The 7-day goal screen brought more learners back than a plain streak screen; no number is given [published: EV-0014].

### 2.4 The ask: habit framing and a soft first step (commitment, `autonomy_control`)

- **Mechanism.** The small yes before the larger one, as in 2.3 [literature: EV-0046, entry 8]. People tend to act in line with what they have committed to [literature: EV-0046, entry 7, read in paraphrase].
- **Where.** `A-IOS-NOTIF-PRIMER`, `A-WEB-NOTIF-PRIMER` and `A-ANDROID-NOTIF-PRIMER`: "I'll remind you to practice so it becomes a habit!" above a mock of the system dialog, with an arrow at the accept button [published: EV-0022; observed: EV-0040, EV-0112, EV-0116; confirmed: EV-0083].
  - On the web it is the screen after the daily goal, and one screen before that the course overview has promised "Smart reminders" [observed: EV-0039].
  - In the two Android walks it was the 12th screen, about two minutes after the first launch, two screens after the daily goal, before the first lesson and before any account [observed: EV-0112, EV-0116].
  - On Android the yes is a full-width green button, "REMIND ME TO PRACTICE". The only no in the two walks was the grey "Don't allow" on the card, which copies Android's dialog word for word [observed: EV-0112, EV-0116].
  - After the yes, Android's own dialog came within 0.6 seconds. After the no it never came [observed: EV-0112, EV-0116].
- **Stated reason.** In a post of 2021, copy about building a habit got 5% more learners to opt in than copy about reminders that keep the streak [published: EV-0014]. In a post of 2022, replacing "Duolingo needs to send you notifications" with a line about learning success raised opt-in by 8% for German learners, and the same change "had no significant impact" in Spanish [published: EV-0044]. Neither post names the platform. "Duo reminds you to practice—but only if you ask him to" [published: EV-0014].
- **Our reading.** The ask is placed where a "no" would contradict what the user said a moment earlier, and it is worded as a service to that goal [inferred from EV-0039, EV-0040, EV-0112]. Three details add pressure without words, on the web and on Android alike. The arrow shows where to tap. The screen's main button leads to the real dialog; on the web CONTINUE requests it just as ALLOW does [confirmed: EV-0041; observed: EV-0116]. And a refusal on the mock does not spend the real dialog, so the system's one ask can still be shown later [observed: EV-0040, EV-0112; the reading is inferred]. The mock also rehearses the real dialog: the user has already seen its words and has been shown the answer when it comes [inferred from EV-0112, EV-0116].
- **Effect.** The two opt-in numbers above. No number exists for a primer against no primer.

### 2.5 A character, humor and guilt (`persona_humor_guilt`)

- **Mechanism.** Guilt arises between people, is strongest in close relationships, and moves people to treat the other well [literature: EV-0046, entry 15].
- **Where.** The CEO says all of Duolingo's notifications come from the owl [published: EV-0004]. `N-REMINDER-STOP-NOTICE`: "these reminders don't seem to be working. We'll stop sending them for now" [published: EV-0004]. The widget's moods [published: EV-0010]. On Android:
  - The build knows a push kind named `passive_aggressive`, which it treats as a sibling of the practice reminder, and the stop notice's words are not in the build's English strings [confirmed: EV-0121]. So that notice is probably a server push of this kind [inferred from EV-0020, EV-0121].
  - The Android asks speak as Duo: "I'll remind you to practice", "And I'll cheer you on from your home screen!" [confirmed: EV-0083; observed: EV-0112, EV-0116].
  - The mock push on one re-ask screen reads "Hey, it's Duo!" / "I'm ready to practice {course}. How about you?" [confirmed: EV-0086, EV-0096].
  - From 21:00 on a day without a lesson, the app's name on the home screen gets one of ⁉️ 👀 ❓ 🚨 ‼️ ⏰ ⏳, on Google phones and on Samsung phones past a version check. When the streak state changes before noon, the name shows a broken heart until midnight [confirmed: EV-0103, EV-0102].
- **Stated reason.** The CEO calls the owl passive-aggressive and pushy, and says the stop notice "gets people to come back a lot because they feel bad" [published: EV-0004, EV-0020]. The localization team writes of "Duo's playfully passive-aggressive tone" and adapts push copy per language, because the tone lands differently from one language to the next [published: EV-0044]. In 2017 the most personalized copy, the "Hi, it's Duo" message, beat funny, imperative and quiz versions [published: EV-0043].
- **Our reading.** A company cannot be disappointed in a user. A character can. A sender with moods supplies the relationship that guilt needs, and the humor keeps the pressure deniable [inferred from EV-0004, EV-0044]. The stop notice is the clearest case. It reports a fact about the system, and it reads as someone giving up on you [inferred from EV-0020]. On Android the character leaves the notification and moves onto the home screen: the icon and the name change without any message being sent, so the mood is there each time the user looks at the phone [inferred from EV-0102, EV-0103]. The "Hey, it's Duo!" mock is close to the 2017 winner, which suggests that the greeting has stayed in use; that is a reading of two texts nine years apart [inferred from EV-0043, EV-0086].
- **Effect.** "Hi, it's Duo": 5% more daily active users [published: EV-0043]. For the stop notice there is only the CEO's word that people come back [published: EV-0020, EV-0004].

### 2.6 Fresh copy that fits the user (`novelty_rotation`, `personalization`)

- **Mechanism.** A repeated stimulus draws a weaker response each time [literature: EV-0046, entry 14, read in a secondary source].
- **Where.** In 2020 the reminder's template was chosen from those eligible for the user, with a penalty for templates sent recently [published: EV-0003]. Eligibility carries the personal part: a streak of three or more days, a streak wager, travel as the stated motivation [published: EV-0003]. That motivation is asked in onboarding (`A-IOS-MOTIVATION-QUESTION`, `A-WEB-MOTIVATION-QUESTION`) [published: EV-0022; observed: EV-0039]. On Android:
  - The app reads a push's title and body from the server's payload, with a built-in fallback title for practice and resurrection pushes, and its shipped strings hold no pool of reminder lines [confirmed: EV-0067, EV-0084].
  - A tap is reported with the push's template and the campaign and sample ids of the sending system [confirmed: EV-0088].
  - The 21:00 icon is one of 7 streak-saver icons, drawn by weight, and the streak-saver variants pair 11 icon designs with 11 names [confirmed: EV-0103].
  - In two arms the re-ask hooks take turns (2.13) [confirmed: EV-0094, EV-0095].
- **Stated reason.** "We hypothesized that brand-new notifications, ones a learner had never seen before, would be especially convincing", and repeats of a template are spaced with a forgetting curve [published: EV-0006].
- **Our reading.** The reminder's slot and sender never change, so the words are the only place where it can stay new, and the rotation is how Duolingo fights habituation inside a fixed slot [inferred from EV-0003, EV-0006]. The Android build fits a server that still chooses the words: the phone holds none, and it reports back which template was tapped. It does not show whether a learning system or people choose them [inferred from EV-0067, EV-0084, EV-0088]. The same idea is applied where no words are sent at all, in the icon and in the order of the re-ask hooks [inferred from EV-0103, EV-0094]. The onboarding question about motivation is asked before the user has received anything, and in 2020 its answer came back later as copy ("Ready for your trip?") [inferred from EV-0003, EV-0039]. Whether today's copy still uses the answer is unknown.
- **Effect.** Against a random choice of template: daily active users +0.5%, and day-1 retention of new users +2.2% [published: EV-0003].

### 2.7 Restraint: a channel that wears out (`fatigue_management`)

- **Mechanism.** Habituation, as in 2.6. In a one-week field study, people who received more notifications reported more negative emotions [literature: EV-0046, entry 17].
- **Where.** Two streak notifications a day [published: EV-0042]. No increase in volume without strong justification and the CEO's approval, by a former product chief's account of his own years, written in 2023 [published: EV-0013]. The stop after five days without practice (stated in 2022) or seven (2023, 2025) [published: EV-0020, EV-0004, EV-0050]. On the web each push replaces the one before it, so a browser shows one Duolingo notification at most [confirmed: EV-0034]. On Android:
  - The phone shows nothing for a push whose intended date is not today, for a push whose id equals the last one's, or for most kinds while the app is open [confirmed: EV-0068, EV-0080].
  - A daily job expires stale pushes [confirmed: EV-0079].
  - The phone's own practice reminder, when its flags are on, clears itself 6 days after the latest XP [confirmed: EV-0085, EV-0109].
  - The gaps between re-asks widen from 2 to 7 to 14 days, and each arm has a cap (2.13) [confirmed: EV-0094, EV-0095].
- **Stated reason.** "Protect the channel" [published: EV-0013]. Sending many pushes would "get quick wins", and Duolingo says it invests in the streak instead and does not "send tons of push notifications to our users every day" [published: EV-0045].
- **Our reading.** Duolingo's 2020 data shows what the restraint protects. In our analysis of that data, a run is a chain of reminders about 24 hours apart, which we take as a stand-in for a user who is not practicing. A lesson within two hours followed the first reminder of a run 17% of the time, the second 9%, the third 5% and the fourth to sixth 3 to 4% [inferred from EV-0033]. Three cautions. The first reminder of a run includes reminders to users with no run behind them at all. The fall may be the more responsive users leaving the run. And past the sixth, the few runs that go on show higher shares again. With those cautions, the fourth reminder of a run is followed by a lesson a fifth as often as the first, and each ignored one is practice at ignoring the next. Stopping, and saying so, ends that practice and keeps the channel usable for a later return [inferred from EV-0033, EV-0020]. The Android code drops a stale or early push and does not show it. That may be the same care in small things, or only tidy delivery; the code does not say which. It also shows the opposite, in the copies of 2.17. Whether those copies count toward the number that needs the CEO's approval is not known.
- **Effect.** None is published for the cap or for the stop.

### 2.8 Forgiveness, which keeps 2.2 usable (`reciprocity_gift`)

- **Mechanism.** In the habit study cited in 2.1, missing a single day did not materially affect the forming of the habit [literature: EV-0046, entry 4].
- **Where.** Streak freezes, of which two can be equipped; a notification type named Streak Freeze Used (`N-STREAK-FREEZE-USED`); earning a lost streak back with lessons [published: EV-0015, EV-0022, EV-0042]. On Android:
  - As the app opens, it can give a free streak freeze (`N-FREE-STREAK-FREEZE`). One path to it is a condition with five values, which uses the server's probability that the user returns tomorrow, or a predicted 7-day lift from a freeze. The user must have a streak of at least 1, fewer than two freezes equipped, and no decision yet that day [confirmed: EV-0107, EV-0108, EV-0110]. The two installs held this condition under several versioned experiments [observed: EV-0119].
  - The thresholds, read as smali on 2026-12-08: a probability of **0.5 or less** that the user returns tomorrow, with more than 7 days since the last decision (3 in the arm `cooldown`), or a predicted lift of at least 0 or at least 0.01 in the two model arms [confirmed: EV-0152]. So the gift goes to the users the server expects to lose, not to those it expects back. Version 1 of this file said "above 0.5", from a comparison the decompiled tree printed reversed [EV-0108]. The control value tests only a probability passed to it and fetches none; what its callers do with a yes was not read [inferred from EV-0152].
  - On the day after a covered day the icon shows a frozen variant [confirmed: EV-0103, EV-0111].
  - One of the four re-ask hooks is about freezes: "Let Duo warn you when you're out of Streak Freezes!", with the mock push "Zero freezes left!" [confirmed: EV-0086, EV-0096].
- **Stated reason.** "Sometimes people just need a little bit more flexibility than one day." Three freezes were no better than two. Earning the streak back for free worked "way better" than paying to repair it [published: EV-0042].
- **Our reading.** A streak that breaks at the first slip turns loss aversion around: with nothing left to lose, the user has no reason to return. Forgiveness keeps the asset, and with it the lever [inferred from EV-0042, EV-0015]. Three things in the Android work sharpen this.
  - **The gift is rationed by a prediction.** In the arms we could read, the free freeze goes to a user whom the server expects back tomorrow, not to everyone who slips [inferred from EV-0108, EV-0110, EV-0111].
  - **The padding becomes a stake of its own.** "Zero freezes left!" is a loss frame about the thing that was meant to soften the loss [inferred from EV-0086].
  - **In the simulator, forgiveness is also a longer push.** A covered day keeps the streak alive, so every rule that reads the streak runs one more night: after a stop, a learner with no freeze gets the streak-saving chain for one night, and one with two freezes for three (`longitudinal/README.md`) [inferred from EV-0015, EV-0042, EV-0078, EV-0099]. This turns on one unknown: whether a freeze the user holds keeps the streak saver back (H-14). If it does, freezes take streak savers away, and this reading turns over.
- **Effect.** Two freezes instead of one: +0.38% daily active learners [published: EV-0015].

### 2.9 Other people (`social_proof`, `social_competition`)

- **Mechanism.** People have a drive to evaluate their own abilities [literature: EV-0046, entry 9, read in part].
- **Where.** Friend Streak nudges, which one user sends to another; notifications about leaderboard standings, new followers and friends' milestones [published: EV-0012, EV-0018, EV-0001]. On the web settings page, email switches for "New follower" and "Friend activity" [confirmed: EV-0049]. On Android:
  - The build knows 65 kinds of push [confirmed: EV-0069]. By our grouping of their names, 16 are about friends and 5 about leagues; some kinds could sit in either group or in another, so the two counts are a judgment (`REPORT.md` section 4) [inferred from EV-0069].
  - The friend streak is the first of the four re-ask hooks in the rotation, and the only one with an exception that allows one more ask [confirmed: EV-0094, EV-0095].
  - Its mock push is written as a friend speaking: "I'm carrying this streak, {name}" [confirmed: EV-0086, EV-0096].
  - The leaderboard hook's mock push reads "You fell to #5!". In the shipped English string the "#5" is fixed text with no placeholder, so it is not the user's rank [confirmed: EV-0096, EV-0109]. Downloaded strings could replace it [inferred from EV-0110].
- **Stated reason.** "Notifications and nudges" are named as the motivation mechanisms of Friend Streak [published: EV-0018]. For a user gone for months, Duolingo prompts an active friend to bring them back, and its retention lead says why that works: "It's not Duolingo saying, 'Hey, David, come back.' It's Jackson saying, 'Hey, come back and learn with me.'" He calls it one of the best-performing win-back campaigns [published: EV-0050].
- **Our reading.** A nudge from a friend carries an obligation to a person, which a nudge from an app does not [inferred from EV-0012]. The friend-streak mock puts guilt in a friend's mouth, which is 2.5 with a real person as the sender [inferred from EV-0086]. The leaderboard mock shows a loss of rank that has not happened to this user. It is an example of what the notifications would say, presented in the form of one [inferred from EV-0109].
- **Effect.** Learners with a Friend Streak are 22% more likely to finish the daily lesson, which is a correlation [published: EV-0018].

### 2.10 Cues that are not pushes

- **Where.** The home-screen widget (`N-WIDGET-STREAK`) [published: EV-0010]. The red dot on the app icon (`N-APP-ICON-BADGE`) [published: EV-0043]. On the web, a streak nudge whose strings place it at the end of a session (`N-WEB-STREAK-NUDGE`), and a home message that is a candidate to ask for the permission again [confirmed: EV-0049 for the copy and the candidate condition; neither was seen on screen]. On Android:
  - The home-screen icon itself changes (`N-APP-ICON-STREAK`). The build has 212 alternative launcher entries, each an icon with a name [confirmed: EV-0065, EV-0103]. We found no check of the notification permission, and no experiment, on the path that switches the streak icons [inferred from EV-0102, EV-0103: absence in the code read]. Android asks no permission for an app to switch its own launcher entries.
  - In both walks the alarms for the icon were armed at the end of the sign-up, in the no walk as in the yes walk [observed: EV-0113, EV-0117].
  - The widget is asked for in onboarding, right after the notification primer, and again at the end of the first lesson if it was cancelled [observed: EV-0112, EV-0116].
  - The app has a widget offer written for users with notifications off: "Don't like notifications? Try our widget instead!" (`A-ANDROID-WIDGET-PROMO-NOTIF-OFF`). What triggers it was not traced [confirmed: EV-0086, EV-0096].
- **Stated reason.** Duolingo calls the widget "just as effective" as its push notifications [published: EV-0010].
- **Our reading.** These surfaces repeat the cue or the deadline without spending the push budget of 2.7. The widget in particular shows the deadline all evening, where a push shows it once [inferred from EV-0010, EV-0013]. On Android they do a second job: they reach the user who said no. The icon needs no permission at all, and the widget is offered by name as the alternative to notifications [inferred from EV-0102, EV-0113, EV-0086]. In the simulator, the icon and the asks are the two chains left to a user with notifications off, and both end when the streak is lost and the app is no longer opened (`longitudinal/README.md`) [inferred from EV-0102, EV-0094].
- **Effect.** Adding the red dot raised daily active users by 6%, in 2017 or earlier [published: EV-0043].

### 2.11 Defaults

- **Mechanism.** The bibliography has no entry on default effects. The reading below is ours.
- **Where.** The settings of the one new web user we created: the practice reminder on for push and for email, smart scheduling on, and all 18 email switches on [confirmed: EV-0047]. That these are every new user's defaults is inferred from that one user and the two Android installs. A user without an account cannot open the notification settings on the web [confirmed: EV-0048]. The web settings page has no switch for the push reminder and none for smart scheduling [confirmed: EV-0049]. On Android:
  - Both installs held a reminder time of 17:00, smart scheduling on, and practice reminders by push and by email on, for a trial user without a profile or an email address [observed: EV-0118]. The email switch can do nothing until the user gives an address.
  - The app creates each of its own notification channels only when the first notification on it is built. After the yes walk it still had none [confirmed: EV-0070, EV-0072; observed: EV-0117]. So a new user cannot switch a single category off in the system settings before receiving one. The system's switch for the whole app is there from the start, and so are the app's own settings [inferred from EV-0070, EV-0072].
- **Stated reason.** None found. The published emphasis is the opposite one: reminders come "only if you ask him to" [published: EV-0014].
- **Our reading.** The one explicit ask is the system permission, which the platform forces on every app. Everything else is on until the user finds the switch [inferred from EV-0047, EV-0048, EV-0049, EV-0118]. This is where the design presses hardest and says least. Email shows it best. No screen we walked asks about it, it is on from the start, and in the simulator's rules it is the one chain that needs neither the permission nor a streak, so it still reaches a user who said no to notifications and stopped practicing (`longitudinal/README.md`) [inferred from EV-0047, EV-0050, EV-0052, EV-0053].
- **Effect.** Unknown.

### 2.12 A new start (`fresh_start`)

- **Mechanism.** Aspirational behavior rises after a temporal landmark, such as a new year or a new week [literature: EV-0046, entry 13].
- **Where.** Three New Year pushes were tested in January 2020 [published: EV-0014]. On the day in 2017 that a newsletter announced a new course, resurrected users rose from 5% to 8% of daily active users, with the course launch itself as a confound [published: EV-0017]. The Android build knows six kinds of push for a lapse and a return, among them `reactivation`, `resurrection` and `comeback_boost`, and a sales kind named `new_year_promo`. The app holds only their names [confirmed: EV-0069]. A returning user is taken through an onboarding of their own, which uses the primer's machinery with "remind me to practice" [confirmed: EV-0109].
- **Stated reason.** Campaigns are timed to back-to-school and New Year because "we try to build our campaigns around the mental model that users have around using our product" [published: EV-0050].
- **Our reading.** For a user who has been gone for weeks, Duolingo waits for a date that already means a new start to that user, and sends then [inferred from EV-0050]. The return is treated as a second first day: the user is asked again, in an onboarding made for it [inferred from EV-0109]. What such a user receives as pushes has not been seen first-hand (Q-055). What such a user sees at an open was seen offline (2.22): a welcome after 14.7 and 31 days away, and at the first of those the sign-up's profile ask again [observed: EV-0147, EV-0150]. That is a fresh start drawn at the user's own return, not at a date [inferred from EV-0147, EV-0150].

### 2.13 Asking again, with another reason each time

This is the ladder of asks for a user whose notifications stay off (`A-ANDROID-FIRST-LESSON-NOTIF-ASK`, `A-ANDROID-SESSION-END-TURN-ON`, `A-ANDROID-SESSION-END-CONTEXTUAL`, `A-ANDROID-HOME-NOTIF-REMINDER`).

- **Mechanism.** No entry of the bibliography covers repeated requests after a refusal. Two entries bear on it. A repeated stimulus draws a weaker response [literature: EV-0046, entry 14, read in a secondary source], and pressure on a free choice provokes resistance [literature: EV-0046, entry 11, read in a secondary source].
- **Where.**
  - **Five minutes after the no.** In the one no walk, the end of the first lesson brought "Protect your 1 day streak with daily reminders!", right after "A streak is born!" [observed: EV-0112]. The five minutes are the length of the lesson, not a timer. In the code this slide is tied to the onboarding lesson, with no experiment at its call site; one of its conditions is a stored value whose source was not traced, so a gate behind it is not excluded [confirmed: EV-0115].
  - **The control arm.** "Turn on reminders for when your streak is in danger!", at the end of a lesson [confirmed: EV-0083]. The code asks for 3 calendar days since both the onboarding primer and the last such ask at a lesson's end [confirmed: EV-0081, EV-0109]. That this screen belongs to the control arm only, and shows at most twice, is our reading of a branch that decompiled badly, with other gates unresolved [inferred from EV-0109, EV-0110]. After the no walk the install's counter of asks at a lesson's end already stood at 1, so the first-lesson ask may count as one of the two [observed: EV-0118; the reading is inferred].
  - **Two other arms.** A screen with a mock push for one of four hooks, which take turns: the friend streak, running out of freezes, the habit, and the leaderboard. Up to 8 asks in one arm and 12 in the other, or 9 and 13 with a friend streak. The first needs no gap, and the later ones come 2, then 7, then 14 days apart [confirmed: EV-0094, EV-0095, EV-0109].
  - **A fourth arm** shows the one hook that the user's state picks, with a cap of 1 or 2 per hook [confirmed: EV-0094, EV-0095].
  - **On the home screen,** a message and a banner: "You're missing out on Duo's reminders!" [confirmed: EV-0109].
  - **Each is measured.** The app logs every such screen when it is shown and when it is tapped [confirmed: EV-0090, EV-0091].
- **Stated reason.** None. Duolingo's public line is that reminders come "only if you ask him to" [published: EV-0014].
- **Our reading.** All of this is inferred from the code and the one walk.
  - **The ladder exists because the first no was made cheap.** A no on Duolingo's own screen leaves the system's ask unused (2.4), so every later screen can still end in a yes [inferred from EV-0112, EV-0081].
  - **Each ask is a different argument.** The first is about habit and the second about the streak the user has just been given. In the two arms with hooks, the later ones are about a friend, the freezes, the habit again and the league. A user who was not moved by one reason is shown another, and the mock push lets them see the message they are refusing [inferred from EV-0086, EV-0094, EV-0112].
  - **The ask follows the user's own action.** Every one of these screens comes at the end of a lesson or at an app open, so it reaches the user at a moment of engagement, and a user who stops opening the app stops being asked [inferred from EV-0094, EV-0109].
  - **The widening gaps are restraint inside persistence.** Two days, then a week, then two weeks is the shape of a sender that expects each repeat to work less, as in 2.7 [inferred from EV-0094, EV-0095].
  - **The frame leans to loss.** By headline, two of the four hooks are a loss or a warning, one is about habit and one about status, and the mock pushes lean to loss: "Zero freezes left!", "You fell to #5!" [inferred from EV-0086, EV-0096, EV-0110].
- **Effect.** Unknown. The experiment has four arms that differ in how many asks come and how far apart, which suggests that the cadence itself is being measured [inferred from EV-0094]. Both installs we read stored this experiment as control and not eligible at the end of onboarding; whether they would enter it later is not known [observed: EV-0119]. That is two draws, not a rate.

### 2.14 Asks without a no

- **Mechanism.** Acting in line with a commitment, as in 2.4 [literature: EV-0046, entry 7, read in paraphrase]. Against it: self-determination theory holds that contexts which thwart the need for autonomy go with poorer motivation [literature: EV-0046, entry 12].
- **Where.** In both Android walks, three screens had no button that refused [observed: EV-0112, EV-0116]:
  - the widget screen in onboarding, "And I'll cheer you on from your home screen!", with one button; the no was Cancel in the launcher's own dialog (`A-ANDROID-ONBOARDING-WIDGET`)
  - "A streak is born!", with the one button "I'M COMMITTED"
  - the streak goal of 7, 14, 30 or 50 days, where Back did nothing in the no walk (`A-ANDROID-STREAK-GOAL`)

  The second widget ask, at the end of the lesson, did have "MAYBE LATER" (`A-ANDROID-SESSION-END-WIDGET`) [observed: EV-0112].
- **Stated reason.** None for these screens. Duolingo's published result points the other way: a button to decline the 30-day goal was "almost just as big a win" as an easier goal [published: EV-0042].
- **Our reading.** On these screens the choice is which, not whether: the user picks a goal's length but cannot pick none [inferred from EV-0112, EV-0116]. That fits the first week's job in 2.3, which is to get an asset and a promise in place before there is anything to lose. It sits badly with Duolingo's own finding that a commitment works when it can be declined. Either that finding does not carry over to the first ten minutes, or these screens were tested and the version without a no won; nothing we have says which [inferred from EV-0042, EV-0112]. The widget screen is a different case. The operating system supplies the no, so Duolingo's screen can leave it out, just as the primer leaves the hard no to the system (2.4) [inferred from EV-0112].
- **Effect.** Unknown.

### 2.15 Urgency that rises through the day (`urgency_deadline`)

- **Mechanism.** Effort rises as a goal gets closer [literature: EV-0046, entry 2]. The bibliography has no entry on deadlines as such.
- **Where.** On a day without a lesson, while a streak is alive, the Android code can bring these in order. Of them, the icon's steps and a streak saver were seen on a device, and the streak saver came at 22:28 and then at 20:03, not at 22:00 [observed: EV-0124, EV-0130, EV-0131, EV-0134, EV-0151]:
  - **12:00, 18:00 and 21:00.** Alarms re-check the icon, and each check picks by the local time: one of 2 pre-streak-saver icons, then one of 5 later ones, then one of 7 streak-saver icons with an emoji after the app's name on some phones [confirmed: EV-0102, EV-0103]. In the release build the alarms are inexact, so Android may run them late, and a frozen streak takes another branch before 21:00 [confirmed: EV-0103, EV-0109, EV-0110]. That the later icons look stronger is our reading of their numbering; the pictures were not compared [inferred from EV-0103, EV-0110].
  - **22:00.** The streak saver, from the server [published: EV-0042; confirmed: EV-0068].
  - **The user's hour, 20:00 to 23:00 in the default picker.** The streak alarm, in one experiment arm (2.16) [confirmed: EV-0098, EV-0099].
  - **23:00.** A copy of the streak saver, probably [inferred from EV-0079, EV-0110].
  - **23:50.** A last copy of a streak saver that came before 23:00, under an experiment; it expires at midnight. Whether the push or its one-hour copy triggers it was not resolved [confirmed: EV-0078; the trigger inferred from EV-0080].

  On eligible Xiaomi phones a streak saver that carries a timer is shown on the always-on display with the title "Streak at risk" [confirmed: EV-0067, EV-0110]. On iOS the widget does the same work, by Duolingo's description of it [published: EV-0010].
- **Stated reason.** For the widget: Duo grows "more and more desperate as it nears midnight" [published: EV-0010]. For the 22:00 push, the PM's account in 2.2 [published: EV-0042]. None for the icon or the copies.
- **Our reading.** One push at 22:00 is a single statement of the deadline. The Android layer turns it into a slope: a quiet change at noon, a stronger one at six, an alarmed one at nine, then messages, the last ten minutes before midnight [inferred from EV-0102, EV-0103, EV-0078]. Each step is small, and each is a surface the user meets without opening anything. The slope also covers users whom the 22:00 push misses, because the icon needs no permission (2.10) [inferred from EV-0102, EV-0113]. In the simulator a missed day with every extra on has ten events between 08:00 and 23:50, of which seven are notifications (`REPORT.md` section 3) [inferred from EV-0042, EV-0078, EV-0079, EV-0085, EV-0099, EV-0102]. That is the most the rules allow, not a day anyone was seen to have.
- **Effect.** Unknown. No number is published for the icon or for the 23:50 copy.

### 2.16 A plan in the user's own words: the streak alarm

- **Mechanism.** A plan of the form "when situation x arises, I will do y" hands the control of the behavior to the cue, and such plans further goal attainment [literature: EV-0046, entry 5].
- **Where.** `A-ANDROID-STREAK-ALARM-PROMO` and `N-STREAK-ALARM`, in the code only. The yes walk was not offered it, and both installs were in the control arm of its experiment [confirmed: EV-0097; observed: EV-0116, EV-0119].
  - It is offered at the end of a lesson, to users who already allow notifications, on Samsung, Google and Motorola phones, in one experiment arm [confirmed: EV-0097].
  - "Set a Streak Alarm in case you forget to practice!" The user picks a time, 20:00 to 23:00 in the default picker, and is led to two system pages: exact alarms, and full-screen alerts [confirmed: EV-0098, EV-0101].
  - It goes off daily at that time only while the streak is alive and not yet extended. It shows full screen over the lock screen when Android allows, has no sound, vibrates by a setting or not at all, and stops by itself after about five minutes [confirmed: EV-0099, EV-0100, EV-0110].
  - Its title is "Do my Duolingo", and its button "Save Duolingo Streak" [confirmed: EV-0100].
- **Stated reason.** None.
- **Our reading.** The alarm changes who is speaking. A push is Duo asking. The alarm is the user's own earlier decision coming due, in the first person, set with the system's alarm-clock call and shown over the lock screen like an alarm the user set [inferred from EV-0100, EV-0098, EV-0077]. It is also the one ask we found in which the Android app asks the user for a time. The daily reminder takes its time from behavior (2.1); the alarm takes it from a plan, and only for the hours when the streak is at risk [inferred from EV-0098, EV-0042]. It is offered only to those who already said yes to notifications, so it deepens a commitment and does not open one [inferred from EV-0097].
- **Effect.** Unknown. In the simulator the time picked, against the learner's usual hour, decides whether it goes off nearly every day or on missed days only (`longitudinal/README.md`) [inferred from EV-0098, EV-0099].

### 2.17 A second look: the phone posts again what was not opened

- **Mechanism.** The opposite of 2.7. A repeated stimulus draws a weaker response each time [literature: EV-0046, entry 14, read in a secondary source].
- **Where.** In the Android code:
  - **An hour later.** For each push it shows, the phone queues a follow-up scheduler [confirmed: EV-0079]. Read as smali (2026-12-08): when the push's payload leaves the re-send to the phone, the phone sets a copy for one hour later, for every kind; in one experiment's treatment, only for 15 kinds and only once the account is over 14 days old. When the payload says the server drives the re-send, the phone cancels its own [confirmed: EV-0156]. On our one install the server drove it [observed: EV-0126, EV-0129].
  - **23:50.** A last copy of a streak saver, under another experiment, chained on the phone's own one-hour copy when that copy came before 23:00; a streak saver at the published 22:00 never gets it [confirmed: EV-0078, EV-0155].
  - **Skips.** The copy is posted only while the original is still showing, before its expiry, with the same count of streak freezes, and, for a targeted copy, before the streak is extended [confirmed: EV-0155].
  - **On the server's order,** the phone cancels a notification that is still showing and posts it again as new (`remove_and_resend_silent`) [confirmed: EV-0069, EV-0080].
  - **"Remind me later"** on a practice push leads to a further, reduced copy [confirmed: EV-0110].
  - **From the server, as seen on one install.** The copy an hour later came from the server: a silent push one hour after the phone's receipt, upon which the phone posted the showing reminder again, with an alert; the same came for the streak saver [observed: EV-0129, EV-0132]. To a phone that was off, the server sent each push up to six times in 80 minutes, and none of the five pushes the phone confirmed was sent again. The phone posted the first delivery of each, so the repeats were not seen on screen, except where two pushes' repeats alternated: then each was posted again, and one return brought 27 posts in five seconds [observed: EV-0126, EV-0134, EV-0135]. Both installs are control for the phone's own re-send, and neither posted a copy of its own [observed: EV-0119, EV-0145].
- **Stated reason.** None. One experiment's name, `notif_port_android_remove_resend_to_backend_v2`, suggests the re-send is moving from the phone to the server; that is a lead from a name [inferred from EV-0119].
- **Our reading.** The copy is aimed at the message that was not seen, not at the user who said no: by the strings, a push that was tapped, swiped away or cleared gets none [inferred from EV-0080, EV-0110]. So it treats silence as "did not notice" and gives the same words a second place at the top of the shade. For the user who did notice and chose not to act, it is the same message twice, which is the practice at ignoring that 2.7 warns of [inferred from EV-0033, EV-0079]. In the simulator, on every timeline with a missed day, the phone's layer brings two to four times what the server's rules send, and most of that comes from the one-hour copies and the phone's own reminder (`longitudinal/README.md`) [inferred from EV-0042, EV-0078, EV-0079, EV-0085, EV-0110]. The simulated user never taps or swipes, so the copies are counted at their most. The count is of each time the phone posts. The code's own name for a copy is "remove and resend", so a copy may take the place of the first notification and not stand beside it: more alerts, then, and not more notifications showing at once [inferred from EV-0091].
- **Effect.** Unknown. The app logs each re-send and each skip, so Duolingo can measure it [confirmed: EV-0091]. Both installs we read stored the targeted one-hour copy's experiment as control and not eligible at the end of onboarding; one stored the experiment arm of the 23:50 copy [observed: EV-0119].

### 2.18 Treatment fitted to the user (`personalization`)

- **Mechanism.** The trigger has to meet the user at a moment of ability, as in 2.1 [literature: EV-0046, entry 6]. The bibliography has no entry on model-based targeting.
- **Where.** The Android app fetches values that the server computes for each user [confirmed: EV-0106, EV-0107]:
  - **A 2-hour response rate.** For practice pushes, on a phone with haptics and while notifications are on, a rate of 0.3 or less puts the push on a channel that vibrates [confirmed: EV-0106, EV-0110]. One more flag gates the fetch and was not resolved [confirmed: EV-0109].
  - **A group the code calls AR-WAU,** with a streak of 0 and the last XP 3 to 6 days ago, gets the vibrating form for practice and passive-aggressive pushes whatever the rate, and its rate is not fetched [confirmed: EV-0109, EV-0110].
  - **A probability of returning tomorrow,** which feeds the free streak freeze of 2.8. The control value of that decision does not fetch it [confirmed: EV-0107, EV-0108, EV-0110].
  - **Flags in a push's payload** pick its channel and so its sound: a practice push that flags churn prevention or a frozen streak sounds different from an ordinary one [confirmed: EV-0072, EV-0073].
  - **One arm of the re-asks** shows the hook that the user's own state picks (2.13) [confirmed: EV-0094, EV-0095].
- **Stated reason.** None for these. The 2020 system chose the template per user [published: EV-0003].
- **Our reading.** The fitting runs in one direction: more intensity where the response is weak. The user who seldom answers within two hours, and the user with no streak who is three to six days gone, get the same message with a vibration added [inferred from EV-0106, EV-0109]. That is the reverse of the stop rule in 2.7, which answers silence with silence, though it acts earlier in the lapse and on the form of the message, not the count. Whether the server also uses these values to choose what to send and when cannot be seen from the app [inferred from EV-0106, EV-0107].
- **Effect.** Unknown.

### 2.19 Measurement, which chooses among the rest

- **Where.**
  - **Per push.** The app reports when a push arrives, with whether notifications and its channel are on, and when it is tapped, with the seconds from display to tap, the streak and the template [confirmed: EV-0088, EV-0089]. A swipe-away is reported too, by a reading that needed jadx's fallback mode [inferred from EV-0110].
  - **Per ask.** The permission request and its result, and each primer, banner and opt-in screen when shown and when tapped [confirmed: EV-0090, EV-0091].
  - **Per opt-out.** A channel the user turned off is found at the app's next check, and a block of all the app's notifications is logged [confirmed: EV-0090, EV-0110].
  - **Per user.** Each of the two installs stored 554 experiment entries, which by their fields are the server's assignments [observed: EV-0119; the source inferred].
  - **In the walks,** the daily goal's labels and the widget screen's button ("I'M IN" or "GIVE DUO A HOME") differed between the two installs. Each matches an experiment in which the installs had different arms; the widget one is named `reng_android_widget_primary_cta_commitment_v2` [observed: EV-0112, EV-0116 for the texts, EV-0118 for the arms; the cause inferred from the names].
- **Stated reason.** Duolingo describes its retention work as experiments, and names the results quoted in 2.3 and 2.4 as wins of single tests [published: EV-0042, EV-0014].
- **Our reading.** The levers in this file were not picked from a theory. Each sits behind its own flag or arm, so each can be switched on for some users and measured alone, and what we read in one build is the state of many running tests [inferred from EV-0119, EV-0094]. That explains two things. The design is uneven: careful on the server's count, repetitive on the phone, with and without a way to say no. And an experiment's name can carry the lever in Duolingo's own word, as "commitment" does on the widget button [inferred from EV-0118]. It also limits every reading above: an arm we read is something Duolingo is trying, not something Duolingo has decided.
- **Effect.** Not applicable.

### 2.20 A loss counted on the home screen (`loss_aversion`)

- **Mechanism.** A loss weighs more than an equal gain [literature: EV-0046, entry 1]. That a loss kept in view weighs more than one told once is our reading, not the entry's.
- **Where.** On our installs, offline, with no server:
  - **The loss shown, not told.** After the first midnight without a lesson the icon froze, and the widget said "Unfreeze your streak!", then "No streak freezes!" on the second night, then showed no streak [observed: EV-0137, EV-0146]. No push that reached the install in the same days said that a freeze was used or that the streak was gone [observed: EV-0134].
  - **A count of the days away, with no end.** Once the streak was gone the widget said "5 days abandoned", "1 week without you", "33 days without you", "37 days waiting for you" [observed: EV-0146, EV-0147]. The code counts the days since the streak was last extended, in weeks on every seventh day and in days on most others, with words drawn from six ("abandoned", "ghosted by you", "since you left me" among them), and nothing in the rule stops at any number [confirmed: EV-0142]. On cards without a streak a crack grows by the hour: small from 12:00, medium from 16:00, large from 20:00 [confirmed: EV-0142; observed: EV-0146].
  - **"Ignoring me?"** on the card, with the crack, on the evening the streak could no longer be saved [observed: EV-0137].
- **Stated reason.** For the widget, Duo grows "more and more desperate as it nears midnight" [published: EV-0010]. None for the count of days away.
- **Our reading.** The streak's loss is put where the user looks many times a day, and kept there: the widget turns from what the user has into how long the user has been gone. It is the stop notice of 2.5 made permanent and silent. It costs no push and no permission beyond the widget the user once added, and it does not stop when the pushes stop [inferred from EV-0142, EV-0146, EV-0147]. The words are the character's ("without you", "waiting for you"), so the loss is framed as Duo's as well as the user's (2.5).
- **Effect.** Unknown for the count. Duolingo called the widget as effective as its pushes in general [published: EV-0010].

### 2.21 Words that harden, with a face (`persona_humor_guilt`, `novelty_rotation`)

- **Mechanism.** As in 2.5 and 2.6: a social sender makes guilt available, and new words avoid the habituation of a repeated stimulus.
- **Where.** The titles our one install received, in the order sent over four days without a lesson: "Don't skip a day", "Ready to practice?", "READY?", "Brain break time", "I miss you!" twice, then, on the day after the streak's last evening, a squinting face with "I see you. Do your lesson.", "I'm not above begging" with "Please, please, please do a Spanish lesson", and a push shaped as a message from the character Lily: "You still doing this?" [observed: EV-0126, EV-0134]. Four of them carried a sender's name and avatar [observed: EV-0134]. The streak saver's words followed the freezes held: "Don't use your last Streak Freeze", then "0 Streak Freezes left" [observed: EV-0134].
- **Stated reason.** The owl's tone, "playfully passive-aggressive" [published: EV-0044]; the stop notice makes people "feel bad" [published: EV-0020].
- **Our reading.** Inside one push slot the words move from an invitation to a plea to a reproach, and once the streak is gone the sender becomes a face that watches ("I see you") or another character [inferred from EV-0126, EV-0134]. With no streak left to lose, the relationship becomes the stake. That this is a sequence and not chance is our reading of four days on one install.
- **Effect.** Unknown. In 2020 the template was chosen by a learning system with a penalty for recent use [published: EV-0003]; whether that still picks these words is not known.

### 2.22 The way back is short

- **Mechanism.** Every step between a cue and the behavior loses some of the users who would act; a cue that lands on the behavior itself keeps them [inferred; the bibliography has no entry on this].
- **Where.** One tap on the practice reminder, offline, started the app with a small trampoline on top, and two seconds later the app opened its lesson screen by itself [observed: EV-0148]. At an open after weeks away: "Am I dreaming? You came back!" after 31 days on one install; "Welcome back! It’s so good to see you again!" with a mini review after 14.7 days on the other; nothing of the kind after 6.7 days [observed: EV-0147, EV-0150].
- **Stated reason.** None found.
- **Our reading.** A tap is read as consent to the lesson, not to the app: the user who answers a reminder is put where the reminder pointed. A return is met with delight, not with the loss the widget kept counting, and is made a fresh start (2.12) [inferred from EV-0147, EV-0148, EV-0150]. Whether the welcome-back message or the lesson start comes from the server was not tested: both ran offline.
- **Effect.** Unknown.

### 2.23 Limits the app sets on itself (`fatigue_management`)

- **Mechanism.** As in 2.7.
- **Where.**
  - **A week of icons, then silence.** On two installs, offline, the icon's evening checks ran on the day of the last open of the app and the six days after it, then the app held no alarm until the next open (five legs) [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. That is the length of Duolingo's stated stop for the push reminders, 2023 and 2025 [published: EV-0004, EV-0050].
  - **Old notifications cleared.** A daily job near 04:00 cancels anything of the app posted more than 48 hours before; the reminder left the shade 55 hours after its last post [confirmed: EV-0138; observed: EV-0145].
  - **No post of its own.** Neither control install posted a notification in up to 38 days offline [observed: EV-0145, EV-0151].
  - **And where the limit failed.** At one return the phone showed the streak saver of the evening before, delivered only then, counting down in red to a midnight a day late [observed: EV-0135].
- **Stated reason.** None for these; "protect the channel" in general [published: EV-0013].
- **Our reading.** The quiet surfaces stop on the same clock as the pushes, a week after the user's last contact, and the shade is not left to fill. The widget's count is the exception: it has no end (2.20) [inferred from EV-0142, EV-0145]. The stale countdown shows the cost of a deadline message that does not carry its own deadline onto the device.
- **Effect.** Unknown.

### 2.24 Levers with no evidence yet

- `variable_reward`. Early Bird and Night Owl reward notifications exist as rows in the iOS settings, and `early_bird` and `night_owl` are kinds of push in the Android build [published: EV-0022; confirmed: EV-0069]. Nothing shows what triggers them or what they say. The bibliography's entry on reinforcement schedules could be confirmed as a record only (entry 10).
- Reactance, the resistance that pressure provokes [literature: EV-0046, entry 11, read in a secondary source]. The opt-out result in 2.3 and the stop in 2.7 fit it, and the re-asks of 2.13 are where it would show. No Duolingo source uses the idea.

## 3. Across the lifecycle

The states are those of `flows/lifecycle.md`. The sends are the simulator's, so each carries the label of its rule. The Android lines say what the code can do; where our one install or the clock runs showed it, the line says so.

| Stage | What reaches the user | Lever at work |
|---|---|---|
| Onboarding (new) | Questions about motivation and a daily goal, then the primer, then the widget. After the first lesson a streak and a streak goal. On Android, after a no, a second ask that names the streak [observed: EV-0039, EV-0040, EV-0112, EV-0116; published: EV-0023, EV-0014] | Commitment, habit framing (2.3, 2.4), asks without a no (2.14), the first re-ask (2.13) |
| Streak days 1 to 7 (new, current) | One reminder a day at yesterday's time. On the web a streak nudge that names tomorrow, probably at the end of a session [published: EV-0042; confirmed: EV-0049 for the copy] | Building the asset (2.3), the cue (2.1) |
| A steady habit (current) | One reminder a day, half an hour before the usual time [inferred from EV-0042] | The cue (2.1) |
| A day without a lesson (at-risk WAU, day 1) | The reminder, then the streak saver at 22:00, and the widget all evening [published: EV-0042, EV-0010]. On Android also the icon at 12:00, 18:00 and 21:00, and under experiments the copies and the alarm [confirmed: EV-0102, EV-0078, EV-0099]. On our one install: three pushes from the server (a reminder, a churn-prevention push, a streak saver at 22:28), each posted again an hour after its delivery on the one evening watched, and the icon's steps [observed: EV-0126, EV-0129, EV-0130, EV-0131, EV-0132] | Loss and deadline (2.2), rising urgency (2.15), a second look (2.17), forgiveness if a freeze is held (2.8) |
| Silence, days 2 to 6 | The reminder at the same time each day, with rotated copy and a falling response [published: EV-0020, EV-0003; inferred from EV-0033]. On Android, on a phone with haptics, it vibrates for a user with no streak from the third day away [confirmed: EV-0109, EV-0110]. By two inbox records of signups who did no lessons, a reminder email on most days [published: EV-0052, EV-0053]. On our one install, days 2 to 4: two or three practice pushes a day, and a streak saver at 20:03 on the two evenings the streak could still be kept, with words that went from "READY?" to "I miss you!" to "I'm not above begging" [observed: EV-0134]; offline, the icon's evenings and the widget's count of days away [observed: EV-0145, EV-0146] | Novelty (2.6), the character (2.5, 2.21), intensity fitted to the user (2.18), the loss kept in view (2.20) |
| The stop, day 5 or 7 | The stop notice, then no practice reminders [published: EV-0020, EV-0004]. In the same two records, an email titled as the last reminder [published: EV-0052, EV-0053] | Guilt (2.5), restraint (2.7) |
| Lapsed (at-risk MAU, dormant) | A weekly progress email in the first weeks, campaigns at set times of the year, and prompts to the user's friends. By one log, reminder emails that resume after their own stop [published: EV-0050, EV-0053]. None seen first-hand. Offline, the icon stopped after the seventh day from the last open, and the widget's count went on ("37 days waiting for you") [observed: EV-0145, EV-0147] | Another channel (2.11), another sender (2.9), a new start (2.12), the loss kept in view (2.20), the icon's own limit (2.23) |
| Back (reactivated, resurrected) | Reminders start again the day after, by the timing rule [inferred from EV-0042]. On Android an onboarding for returning users that uses the primer's machinery, and at app open possibly a free streak freeze [confirmed: EV-0109, EV-0108]. Offline, at an open after 14.7 or 31 days a welcome-back screen and the icon's week again; a tap on a reminder went into a lesson [observed: EV-0147, EV-0148, EV-0150] | The cue again; a new start (2.12); the gift (2.8); a short way back (2.22) |
| Notifications off, at any stage | On Android the icon, and asks at the end of lessons and on the home screen, while the user keeps a streak or keeps opening the app [confirmed: EV-0102, EV-0094, EV-0109]. Offline, the install that declined had the icon's week after its lesson, and no ask for notifications at two opens [observed: EV-0150, EV-0151]. By email, the reminder and the other kinds whose switches were on for the one new web user we created [confirmed: EV-0047] | Asking again (2.13), cues that are not pushes (2.10), defaults (2.11) |

## 4. Where the design holds back, and where it presses

Both lists are facts from above. The weighing is ours.

**It holds back:**
- A ceiling on volume that only the CEO can lift, and two streak notifications a day [published: EV-0013, EV-0042].
- A stop after a few ignored days, announced to the user [published: EV-0020, EV-0004].
- A permission ask framed around the user's goal, and Duolingo's own statement that reminders are for those who ask [published: EV-0014].
- A way to decline a goal, kept because it worked [published: EV-0042].
- Switches per notification type on iOS [published: EV-0022].
- On Android, a streak saver that arrives before 20:00 is not shown, nor is a push meant for another day [confirmed: EV-0068].
- The gaps between re-asks widen to 14 days, each arm has a cap, and the control arm's is two [confirmed: EV-0094, EV-0095; the control cap inferred from EV-0109, EV-0110].
- The streak alarm is offered only to users who already allow notifications, can be declined, makes no sound and stops by itself [confirmed: EV-0097, EV-0101, EV-0110].
- Both installs we read were control and not eligible for the three experiments that add the most: the contextual re-asks, the streak alarm and the targeted one-hour copy [observed: EV-0119]. That is two draws, not a rate.
- On those two installs the phone posted nothing of its own in up to 38 days offline, the icon's checks stopped a week after the last open, and the app cleared its notifications after 48 hours (2.23) [observed: EV-0145, EV-0151; confirmed: EV-0138].
- None of the five pushes the phone confirmed was sent again [observed: EV-0134].

**It presses:**
- Every switch was on for the one new web user we created, both Android installs held the reminder by push and by email switched on, and no part of the onboardings we walked asks about email [confirmed: EV-0047; observed: EV-0039, EV-0118]. All three were trial users without an email address yet.
- On the web primer the main button accepts, an arrow points at ALLOW, and a refusal leaves the real dialog available for another try [confirmed: EV-0041; observed: EV-0040]. The Android primer in the two walks had the same three features [observed: EV-0112, EV-0116].
- In the one no walk the user was asked again 5 minutes 12 seconds after the no, with the day-old streak as the reason [observed: EV-0112]. The code allows up to 8 or 12 more asks in two arms [confirmed: EV-0094, EV-0095].
- Three screens of the Android sign-up had no way to say no in both walks [observed: EV-0112, EV-0116].
- A re-ask screen shows a fall to "#5" that is fixed text in the shipped string, not the user's rank [confirmed: EV-0096, EV-0109].
- The code that changes the icon and the app's name checks no notification permission that we found, and the alarms for it were armed in the no walk [inferred from EV-0102, EV-0103; observed: EV-0113].
- Where its experiments are on, the phone posts again what was not opened, up to seven alerts on a missed day in the simulator, counting each time the phone posts, against the two that Duolingo describes [confirmed: EV-0078; inferred from EV-0079, EV-0085, EV-0099, EV-0110; published: EV-0042 for the two].
- On a phone with haptics, the users who respond least get a vibration added to practice pushes [confirmed: EV-0106].
- A single category of notification cannot be switched off in the system settings before the first one of it has been built; the switch for the whole app can [inferred from EV-0070, EV-0072].
- A home message on the web is a candidate to ask again from the first load of the app. It has not been seen on screen, and the server takes part in choosing which message is shown [confirmed: EV-0049, EV-0036].
- The last message of a run is built on feeling bad, by the CEO's own account [published: EV-0020].
- A push at 22:00. Duolingo says users welcome it [published: EV-0042]. Press coverage in 2022 described anxiety about the notifications [published: EV-0029].
- Our one install got three pushes a day where Duolingo describes two, each sent up to six times to a phone that was off and posted again an hour after its delivery on the one evening watched (2.17) [observed: EV-0126, EV-0129, EV-0134].
- Once the streak was gone the words turned to a plea and a reproach, from a face or another character (2.21) [observed: EV-0134].
- The widget counts the days away with no end, in the character's words, and the icon and widget, not a push, said the freezes were spent (2.20) [observed: EV-0134, EV-0146, EV-0147; confirmed: EV-0142].

Two patterns across both lists [inferred from the two lists]:
- **For what the server sends,** Duolingo describes limits on how often it speaks and care about when, and inside those limits it uses the strongest frame it has. What reached our one install was more than the limits it describes, and it was the server that repeated.
- **Around that, on Android,** what the user declined or did not open is offered again through another door: another ask with another reason, a surface that needs no permission, a copy an hour later, an email. Each door has its own limit. In the code we read, we found no limit across them.

## 5. What would change these readings

- **More users than one.** The received pushes are one trial user who stayed away (Q-043, Q-055). An active learner's day, a user with an account, and email may read differently.
- **The phone's arms.** On two control installs the phone posted nothing of its own (Q-050). Sections 2.15 and 2.17 describe what the code can do in other arms; reading the undecompiled methods (Q-045) or our own payloads offline (Q-046) would say more.
- **The stop.** Whether the pushes stopped on our install's seventh day, 2026-12-09 (Q-058). If they did not, sentence 10 of section 1 weakens.
- **Whether a held freeze keeps the streak saver back** (H-14). On our install it did not, on three evenings. If that holds, forgiveness lengthens the push chain in 2.8.
- **How many users are in each arm.** Two installs were read, and both sat at the quiet end (Q-044). If the loud arms are closed or small, the second pattern of section 4 describes experiments, not the product.
- **What follows the stop.** If pushes of another kind continue, sentence 10 of section 1 weakens (Q-055).
- **Controlled numbers.** Most of the effects above are Duolingo's own reports, several are correlations, and none can be checked from outside. For everything known only from the Android code there is no number at all.

## 6. Unknowns

- Whether the streak saver goes to every streak or only to longer ones. On our install it came to a streak of 1 with two, one and no freezes held (H-14) [observed: EV-0131, EV-0134].
- The text of the web home message, and of today's push templates beyond the ones our install received.
- What picks the day's words, and whether the hardening of 2.21 is a sequence or chance.
- Why the server sends a second practice push a day, flagged churn prevention, and to whom.
- What smart scheduling does in detail. It is read here as the 23.5-hour rule [inferred from EV-0042, EV-0047].
- Any lever in email: no email has been seen.
- First-hand iOS behavior of any kind (`ios/README.md`).
- Whether the asks without a no, and the second ask five minutes after a no, are the same for every new user. They were the same on two installs of one build on one emulator.
- What the server does with the response rate and the return probability beyond what the phone shows.
- Whether the phone's copies, the server's repeats and its re-posts count toward the volume that Duolingo says it governs.
