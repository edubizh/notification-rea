# Psychology analysis (D7)

Question: Q-072. Version 0, written 2026-11-30.

This file explains why Duolingo's notifications and asks are built the way they are: which psychological lever each one pulls, and what that does for retention. The facts it builds on are in the catalogs (`catalog/notifications.yaml`, `catalog/asks.yaml`), in `flows/decision-logic.md` and in `web/README.md`.

How to read it:
- A sentence about what Duolingo does carries the label and the ids of its evidence, as everywhere in `findings/`.
- **A reason is `published` only when someone at Duolingo stated it.** Every other reason is ours and is marked `inferred`.
- A line about a general mechanism cites `[literature: EV-0046, entry n]`. EV-0046 is a bibliography of general psychology, checked against library records and abstracts. It says nothing about Duolingo. Where an entry's claim could not be read in the source itself, the line says so.
- Numbers from Duolingo's experiments are quoted as Duolingo gives them. Most come without a date, a sample size or an interval.

What version 0 rests on: public statements, Duolingo's public 2020 dataset, the web client's code, and three passes over the website without an account. The Android app has not been read, and no notification has been received on any surface. So this is an analysis of the design as described and as coded on the web. It is not yet an analysis of the messages as delivered.

## 1. The design in ten sentences

1. **For an engaged user the push channel is two messages a day about one decision.** The streak sends a practice reminder, and a streak saver at 22:00 if the day still has no lesson [published: EV-0042]. Timing, copy and voice vary inside these two slots (`N-PRACTICE-REMINDER`, `N-STREAK-SAVER`).
2. **The reminder is a cue placed on the user's own rhythm.** It goes out 23.5 hours after yesterday's practice, because that time proved the best predictor of when the user can practice today [published: EV-0042, EV-0043].
3. **Before day 7 the product builds an asset. After day 7 the asset does the work.** Duolingo's retention PM says retention rises with each streak day up to the seventh, and that then "loss aversion kicks in" [published: EV-0042]. The goals, the nudges and a more than average share of the streak experiments sit in that first week [published: EV-0042, EV-0014; confirmed: EV-0049].
4. **The loss is padded, so that it stays a motivator.** A streak freeze forgives a missed day, and a lost streak can be earned back [published: EV-0015, EV-0042].
5. **The permission is asked for as a service to the user's own goal, right after the user has set one.** On the web the primer follows the daily-goal screen, and its one sentence is about habit. It is the sentence of the iOS primer that Duolingo showed in 2024 [observed: EV-0039, EV-0040; published: EV-0022, EV-0014].
6. **A refusal is taken by a screen that does not spend the real dialog.** On the web, a "no" on the primer leaves the browser's permission untouched, and a home message is a candidate to ask again [observed: EV-0040; confirmed: EV-0049].
7. **A character sends the messages, and that makes guilt available.** All notifications come from the owl, whose tone Duolingo itself calls "playfully passive-aggressive" [published: EV-0004, EV-0044].
8. **The channel is treated as something that wears out.** Volume is governed, copy is rotated, and the reminders stop after five to seven ignored days, with a notice [published: EV-0013, EV-0045, EV-0003, EV-0020, EV-0004].
9. **Defaults do the rest.** The one new web user we created had the reminder, its email twin and all 18 email switches on, before any account existed and without having been asked about email [confirmed: EV-0047; observed: EV-0039].
10. **After the stop the sender changes.** The push reminder ends, and the outreach moves to a weekly email, then to the calendar, then to the user's friends [published: EV-0050]. None of it has been seen first-hand, and the simulator's rules do not hold it yet (Q-051).

## 2. The levers

Each lever has the same lines: the general mechanism, where Duolingo uses it, the reason Duolingo gives, our reading, and what is known about the effect.

### 2.1 A cue at the user's own time (`habit_cue_timing`)

- **Mechanism.** A behavior happens when motivation, ability and a trigger meet at the same moment [literature: EV-0046, entry 6]. Repeating a behavior in the same context makes it automatic, over weeks to months [literature: EV-0046, entry 4].
- **Where.** `N-PRACTICE-REMINDER` goes out 23.5 hours after the last practice while smart scheduling is on, which is how a new user starts [published: EV-0042, EV-0043; confirmed: EV-0047]. With that delay a user with a steady hour gets the reminder half an hour before it, every day (`longitudinal/transcripts/active.md`).
- **Stated reason.** "We assume that whenever you used our app was a good time for you to use the app that day", and the aim is "to make it like brushing your teeth" [published: EV-0043]. Duolingo used to let users choose the time. It found that yesterday's behavior predicts better than the user's own plan, because "life gets in the way" [published: EV-0042].
- **Our reading.** The reminder is timed for ability and not for attention: it arrives when the user has shown that they are free [inferred from EV-0042, EV-0043]. The half hour matters. At 24 hours the reminder would arrive as the user sits down. At 23.5 it arrives just before [inferred from EV-0042]. For a steady user it therefore precedes a lesson that would have happened anyway, which is why the share of reminders followed by a lesson says little about what a reminder causes [inferred from EV-0003, EV-0033].
- **Effect.** No number is published. Duolingo says more complex timing has been tried and that "what always wins is 23 and a half hours" [published: EV-0042].

### 2.2 The streak as something to lose (`loss_aversion`, `streak_commitment`, `urgency_deadline`)

- **Mechanism.** People value outcomes as gains and losses from a reference point, and a loss weighs more than an equal gain [literature: EV-0046, entry 1].
- **Where.** `N-STREAK-SAVER` at 22:00 on a day without a lesson [published: EV-0042]. `N-WIDGET-STREAK`, where Duo grows "more and more desperate as it nears midnight" [published: EV-0010]. `N-WEB-STREAK-NUDGE`, whose tips name the reset that follows a skipped day [confirmed: EV-0049].
- **Stated reason.** "Once you get to seven days, loss aversion kicks in, and you retain" [published: EV-0042]. The retention PM grants that a push at 10 PM sounds like spam, and says that users, because they care about the streak, see it "by and large as a positive notification" [published: EV-0042]. The former CPO calls the streak saver the first big win of the streak work [published: EV-0013].
- **Our reading.** The streak turns "come back to the app" into "do not lose what you built". The first is a company's request. The second is the user's own interest. Duolingo's VP of Growth drew the same line in 2017, between "Come back to Duolingo", which she called "super spammy and annoying", and "You have a goal. Reach your goal today." [published: EV-0043; the comparison with the streak is inferred]. The loss frame is kept for the moment when the loss is real and close: 22:00, with two hours of the streak day left [inferred from EV-0042, EV-0016]. When Duolingo asks for the permission it uses the opposite frame (2.4).
- **Effect.** During the streak work, users on a streak of 7 days or more grew about threefold, to more than half of daily active users [published: EV-0013]. Learners with a 7-day streak are 2.4 times as likely to come back the next day, which is a correlation [published: EV-0014, EV-0016].

### 2.3 Building the asset in the first week (`goal_gradient`, commitment)

- **Mechanism.** Effort rises as a goal gets closer, and a head start toward a goal raises the chance of finishing [literature: EV-0046, entries 2 and 3]. Agreeing to a small request makes agreeing to a larger one more likely [literature: EV-0046, entry 8].
- **Where.** A streak goal after the first lesson: the message "Reach a 7 day streak to start building a daily habit" in a post of January 2021, and a 7-day goal with a "Commit to My Goal" button in an iOS capture of about November 2026 (`A-IOS-STREAK-GOAL`) [published: EV-0014, EV-0023]. `A-IOS-GOAL-COMMITMENT` and `A-WEB-DAILY-GOAL` in onboarding [published: EV-0023; observed: EV-0039]. `N-WEB-STREAK-NUDGE`: "Day {num} of your streak starts tomorrow!" [confirmed: EV-0049 for the copy; that it comes at the end of a session, on streak days 1 to 3, is inferred].
- **Stated reason.** Duolingo runs "more than average number of experiments" on taking a user from a streak of zero to seven days, because that is where retention climbs [published: EV-0042]. Renaming the goal screen's button from "Continue" to "Commit to my goal" was "a massive win". Adding a button to decline the 30-day goal was "almost just as big a win" as offering an easier goal, and choosing a harder goal for the user in advance lost. The PM puts this down to the user's own act of choosing [published: EV-0042].
- **Our reading.** Until day 7 there is little to lose, so the product works with goals and small promises: a daily goal, a streak goal, a named next day. After day 7 it can defend the streak (2.2) [inferred from EV-0042, EV-0014, EV-0049]. The same results say that a commitment has to be chosen. A goal the product picks, or one that cannot be declined, commits nobody [inferred from EV-0042].
- **Effect.** Milestone animations raised the day-7 retention of new learners by 1.7% [published: EV-0015]. The 7-day goal screen brought more learners back than a plain streak screen; no number is given [published: EV-0014].

### 2.4 The ask: habit framing and a soft first step (commitment, `autonomy_control`)

- **Mechanism.** The small yes before the larger one, as in 2.3 [literature: EV-0046, entry 8]. People tend to act in line with what they have committed to [literature: EV-0046, entry 7, read in paraphrase].
- **Where.** `A-IOS-NOTIF-PRIMER` and `A-WEB-NOTIF-PRIMER`: "I'll remind you to practice so it becomes a habit!" above a mock of the system dialog, with an arrow at the accept button [published: EV-0022; observed: EV-0040]. On the web it is the screen after the daily goal, and one screen before that the course overview has promised "Smart reminders" [observed: EV-0039].
- **Stated reason.** Copy about building a habit got 5% more opt-ins than copy about reminders that keep the streak [published: EV-0014]. For German learners, replacing "Duolingo needs to send you notifications" with a line about learning success raised opt-in by 8%, and the same change did nothing in Spanish [published: EV-0044]. "Duo reminds you to practice—but only if you ask him to" [published: EV-0014].
- **Our reading.** The ask is placed where a "no" would contradict what the user said one screen earlier, and it is worded as a service to that goal [inferred from EV-0039, EV-0040]. Three details of the web primer add pressure without words. The arrow shows where to tap. The screen's main button, CONTINUE, requests the real dialog just as ALLOW does [confirmed: EV-0041]. And a refusal on the mock does not spend the real dialog: the browser's own dialog was never shown, so it can still be shown later, and a home message is a candidate to do it [observed: EV-0040; confirmed: EV-0049; the reading is inferred].
- **Effect.** The two opt-in numbers above. No number exists for a primer against no primer.

### 2.5 A character, humor and guilt (`persona_humor_guilt`)

- **Mechanism.** Guilt arises between people, is strongest in close relationships, and moves people to treat the other well [literature: EV-0046, entry 15].
- **Where.** Every notification is signed by the owl [published: EV-0004]. `N-REMINDER-STOP-NOTICE`: "these reminders don't seem to be working. We'll stop sending them for now" [published: EV-0004]. The widget's moods [published: EV-0010].
- **Stated reason.** The CEO calls the owl passive-aggressive and pushy, and says the stop notice "gets people to come back a lot because they feel bad" [published: EV-0004, EV-0020]. The localization team writes of "Duo's playfully passive-aggressive tone" and adapts push copy per language, because the tone lands differently from one language to the next [published: EV-0044]. In 2017 the most personalized copy, the "Hi, it's Duo" message, beat funny, imperative and quiz versions [published: EV-0043].
- **Our reading.** A company cannot be disappointed in a user. A character can. A sender with moods supplies the relationship that guilt needs, and the humor keeps the pressure deniable [inferred from EV-0004, EV-0044]. The stop notice is the clearest case. It reports a fact about the system, and it reads as someone giving up on you [inferred from EV-0020].
- **Effect.** "Hi, it's Duo": 5% more daily active users [published: EV-0043]. For the stop notice there is only the CEO's word that people come back [published: EV-0020, EV-0004].

### 2.6 Fresh copy that fits the user (`novelty_rotation`, `personalization`)

- **Mechanism.** A repeated stimulus draws a weaker response each time [literature: EV-0046, entry 14, read in a secondary source].
- **Where.** In 2020 the reminder's template was chosen from those eligible for the user, with a penalty for templates sent recently [published: EV-0003]. Eligibility carries the personal part: a streak of three or more days, a streak wager, travel as the stated motivation [published: EV-0003]. That motivation is asked in onboarding (`A-IOS-MOTIVATION-QUESTION`, `A-WEB-MOTIVATION-QUESTION`) [published: EV-0022; observed: EV-0039].
- **Stated reason.** "We hypothesized that brand-new notifications, ones a learner had never seen before, would be especially convincing", and repeats of a template are spaced with a forgetting curve [published: EV-0006].
- **Our reading.** The reminder's slot and sender never change, so the words are the only place where it can stay new, and the rotation is how Duolingo fights habituation inside a fixed slot [inferred from EV-0003, EV-0006]. The onboarding question about motivation is asked before the user has received anything, and in 2020 its answer came back later as copy ("Ready for your trip?") [inferred from EV-0003, EV-0039]. Whether today's copy still uses the answer is unknown.
- **Effect.** Against a random choice of template: daily active users +0.5%, and day-1 retention of new users +2.2% [published: EV-0003].

### 2.7 Restraint: a channel that wears out (`fatigue_management`)

- **Mechanism.** Habituation, as in 2.6. In a one-week field study, people who received more notifications reported more negative emotions [literature: EV-0046, entry 17].
- **Where.** Two streak notifications a day [published: EV-0042]. No increase in volume without strong justification and the CEO's approval [published: EV-0013]. The stop after five or seven days without practice [published: EV-0020, EV-0004]. On the web each push replaces the one before it, so a browser shows one Duolingo notification at most [confirmed: EV-0034].
- **Stated reason.** "Protect the channel" [published: EV-0013]. Sending many pushes would "get quick wins", and Duolingo says it invests in the streak instead and does not "send tons of push notifications to our users every day" [published: EV-0045].
- **Our reading.** Duolingo's 2020 data shows what the restraint protects. Within a run of daily reminders to a silent user, a lesson followed the first reminder 17% of the time, the second 9%, the third 5% and the later ones 3 to 4% [published: EV-0033]. By the fourth day a reminder does a fifth of what the first did, and each ignored one is practice at ignoring the next. Stopping, and saying so, ends that practice and keeps the channel usable for a later return [inferred from EV-0033, EV-0020].
- **Effect.** None is published for the cap or for the stop.

### 2.8 Forgiveness, which keeps 2.2 usable

- **Mechanism.** In the habit study cited in 2.1, missing a single day did not materially affect the forming of the habit [literature: EV-0046, entry 4].
- **Where.** Streak freezes, of which two can be equipped; a notification type named Streak Freeze Used (`N-STREAK-FREEZE-USED`); earning a lost streak back with lessons [published: EV-0015, EV-0022, EV-0042].
- **Stated reason.** "Sometimes people just need a little bit more flexibility than one day." Three freezes were no better than two. Earning the streak back for free worked "way better" than paying to repair it [published: EV-0042].
- **Our reading.** A streak that breaks at the first slip turns loss aversion around: with nothing left to lose, the user has no reason to return. Forgiveness keeps the asset, and with it the lever [inferred from EV-0042, EV-0015].
- **Effect.** Two freezes instead of one: +0.38% daily active learners [published: EV-0015].

### 2.9 Other people (`social_proof`, `social_competition`)

- **Mechanism.** People have a drive to evaluate their own abilities [literature: EV-0046, entry 9, read in part].
- **Where.** Friend Streak nudges, which one user sends to another; notifications about leaderboard standings, new followers and friends' milestones [published: EV-0012, EV-0018, EV-0001]. On the web settings page, email switches for "New follower" and "Friend activity" [confirmed: EV-0049].
- **Stated reason.** "Notifications and nudges" are named as the motivation mechanisms of Friend Streak [published: EV-0018]. For a user gone for months, Duolingo prompts an active friend to bring them back, and its retention lead says why that works: "It's not Duolingo saying, 'Hey, David, come back.' It's Jackson saying, 'Hey, come back and learn with me.'" He calls it one of the best-performing win-back campaigns [published: EV-0050].
- **Our reading.** A nudge from a friend carries an obligation to a person, which a nudge from an app does not [inferred from EV-0012].
- **Effect.** Learners with a Friend Streak are 22% more likely to finish the daily lesson, which is a correlation [published: EV-0018].

### 2.10 Cues that are not pushes

- **Where.** The home-screen widget (`N-WIDGET-STREAK`) [published: EV-0010]. The red dot on the app icon (`N-APP-ICON-BADGE`) [published: EV-0043]. On the web, a streak nudge whose strings place it at the end of a session (`N-WEB-STREAK-NUDGE`), and a home message that is a candidate to ask for the permission again [confirmed: EV-0049 for the copy and the candidate condition; neither was seen on screen].
- **Stated reason.** Duolingo calls the widget "just as effective" as its push notifications [published: EV-0010].
- **Our reading.** These surfaces repeat the cue or the deadline without spending the push budget of 2.7. The widget in particular shows the deadline all evening, where a push shows it once [inferred from EV-0010, EV-0013].
- **Effect.** Adding the red dot raised daily active users by 6%, in 2017 or earlier [published: EV-0043].

### 2.11 Defaults

- **Mechanism.** The bibliography has no entry on default effects. The reading below is ours.
- **Where.** The settings of the one new web user we created: the practice reminder on for push and for email, smart scheduling on, and all 18 email switches on [confirmed: EV-0047]. That these are every new user's defaults is inferred from that one user. A user without an account cannot open the notification settings on the web [confirmed: EV-0048]. The web settings page has no switch for the push reminder and none for smart scheduling [confirmed: EV-0049].
- **Stated reason.** None found. The published emphasis is the opposite one: reminders come "only if you ask him to" [published: EV-0014].
- **Our reading.** The one explicit ask is the system permission, which the platform forces on every app. Everything else is on until the user finds the switch [inferred from EV-0047, EV-0048, EV-0049]. This is where the design presses hardest and says least.
- **Effect.** Unknown.

### 2.12 A new start (`fresh_start`)

- **Mechanism.** Aspirational behavior rises after a temporal landmark, such as a new year or a new week [literature: EV-0046, entry 13].
- **Where.** Three New Year pushes were tested in January 2020 [published: EV-0014]. On the day in 2017 that a newsletter announced a new course, resurrected users rose from 5% to 8% of daily active users, with the course launch itself as a confound [published: EV-0017].
- **Stated reason.** Campaigns are timed to back-to-school and New Year because "we try to build our campaigns around the mental model that users have around using our product" [published: EV-0050].
- **Our reading.** For a user who has been gone for weeks, Duolingo waits for a date that already means a new start to that user, and sends then [inferred from EV-0050]. What such a user receives has not been seen first-hand (Q-051, Q-055).

### 2.13 Levers with no evidence yet

- `variable_reward` and `reciprocity_gift`. Early Bird and Night Owl reward notifications exist as rows in the iOS settings [published: EV-0022]. Nothing public shows what triggers them or what they say. The bibliography's entry on reinforcement schedules could be confirmed as a record only (entry 10).
- Reactance, the resistance that pressure provokes [literature: EV-0046, entry 11, read in a secondary source]. The opt-out result in 2.3 and the stop in 2.7 fit it. No Duolingo source uses the idea.

## 3. Across the lifecycle

The states are those of `flows/lifecycle.md`. The sends are the simulator's, so each carries the label of its rule.

| Stage | What reaches the user | Lever at work |
|---|---|---|
| Onboarding (new) | Questions about motivation and a daily goal, then the primer. On iOS a widget promotion, and a streak goal after the first lesson [observed: EV-0039, EV-0040; published: EV-0023, EV-0014] | Commitment, habit framing (2.3, 2.4) |
| Streak days 1 to 7 (new, current) | One reminder a day at yesterday's time. On the web a streak nudge that names tomorrow, probably at the end of a session [published: EV-0042; confirmed: EV-0049 for the copy] | Building the asset (2.3), the cue (2.1) |
| A steady habit (current) | One reminder a day, half an hour before the usual time [inferred from EV-0042] | The cue (2.1) |
| A day without a lesson (at-risk WAU, day 1) | The reminder, then the streak saver at 22:00, and the widget all evening [published: EV-0042, EV-0010] | Loss and deadline (2.2), forgiveness if a freeze is equipped (2.8) |
| Silence, days 2 to 6 | The reminder at the same time each day, with rotated copy and a falling response [published: EV-0020, EV-0003, EV-0033] | Novelty (2.6), the character (2.5) |
| The stop, day 5 or 7 | The stop notice, then no practice reminders [published: EV-0020, EV-0004] | Guilt (2.5), restraint (2.7) |
| Lapsed (at-risk MAU, dormant) | A weekly progress email in the first weeks, campaigns at set times of the year, and prompts to the user's friends. By one log, reminder emails that resume after their own stop [published: EV-0050, EV-0053]. None seen first-hand | Another sender (2.9), a new start (2.12) |
| Back (reactivated, resurrected) | Reminders start again the day after, by the timing rule [inferred from EV-0042] | The cue again; a new start (2.12) |

## 4. Where the design holds back, and where it presses

Both lists are facts from above. The weighing is ours.

**It holds back:**
- A ceiling on volume that only the CEO can lift, and two streak notifications a day [published: EV-0013, EV-0042].
- A stop after a few ignored days, announced to the user [published: EV-0020, EV-0004].
- A permission ask framed around the user's goal, and Duolingo's own statement that reminders are for those who ask [published: EV-0014].
- A way to decline a goal, kept because it worked [published: EV-0042].
- Switches per notification type on iOS [published: EV-0022].

**It presses:**
- Every switch was on for the one new web user we created, and no part of the onboarding we walked asks about email [confirmed: EV-0047; observed: EV-0039].
- On the web primer the main button accepts, an arrow points at ALLOW, and a refusal leaves the real dialog available for another try [confirmed: EV-0041; observed: EV-0040].
- A home message is a candidate to ask again from the first load of the app. It has not been seen on screen, and the server takes part in choosing which message is shown [confirmed: EV-0049, EV-0036].
- The last message of a run is built on feeling bad, by the CEO's own account [published: EV-0020].
- A push at 22:00. Duolingo says users welcome it [published: EV-0042]. Press coverage in 2022 described anxiety about the notifications [published: EV-0029].

The pattern across both lists: Duolingo limits how often it speaks and is careful about when, and inside those limits it uses the strongest frame it has [inferred from the two lists].

## 5. What would change these readings

- **The Android app.** Which notifications the device schedules by itself, what a payload carries, and the copy pool (Q-032, Q-033, Q-035). Today's copy may not match the 2020 templates.
- **A received notification.** Copy and timing as delivered, and the real count per day (Q-055).
- **What follows the stop.** If pushes of another kind continue, sentence 8 of section 1 weakens (Q-051, Q-052).
- **Controlled numbers.** Most of the effects above are Duolingo's own reports, several are correlations, and none can be checked from outside.

## 6. Unknowns

- Whether the streak saver goes to every streak or only to longer ones, and whether a freeze suppresses it (H-14).
- The text of the web home message, and of today's push templates.
- What smart scheduling does in detail. It is read here as the 23.5-hour rule [inferred from EV-0042, EV-0047].
- Any lever in email: no email has been seen.
- First-hand iOS behavior of any kind (`ios/README.md`).
