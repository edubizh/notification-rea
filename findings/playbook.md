# Playbook (D8)

Question: Q-073. Version 0, written 2026-11-30.

These are principles for designing a notification system, drawn from what this project has found about Duolingo's. The levers behind them are explained in `psychology.md`, and the section numbers below point there.

How to read it:
- **What Duolingo does** is a finding. It carries a label and evidence ids.
- **How to apply it** is our advice. It follows from the finding and is not itself a finding.
- **Limits** says how far the evidence goes.

What version 0 rests on: public statements, Duolingo's public 2020 dataset, the web client's code and three passes over the website without an account. The Android app has not been read, and no notification has been received. None of these principles has been tried on a product of our own. The effect sizes are Duolingo's own reports, for a daily-use product with a mascot, a streak and a very large experiment program.

## A. Before any notification

### 1. Give the user something of their own to be reminded of

- **What Duolingo does.** Its notifications are about the user's goal and streak, not about the app. In 2017 its VP of Growth called "Come back to Duolingo" "super spammy and annoying", and said that a daily goal gave the team a reason to write: "You have a goal. Reach your goal today." [published: EV-0043]. The streak later became the object of both daily notifications [published: EV-0042].
- **Why it works.** Section 2.2: a reminder about the user's own asset is in the user's interest, and a request to return is in the company's.
- **How to apply it.** Name the one recurring action the product exists for. Make doing it accumulate into something the user can see and would miss. Write every message about that thing.
- **Limits.** Duolingo built the streak over years of experiments [published: EV-0042]. A counter alone is not an asset.

### 2. Build the asset before you defend it

- **What Duolingo does.** Retention rises with each streak day up to the seventh, and Duolingo aims a more than average share of its streak experiments at those days [published: EV-0042]. In them it uses goals and next steps: a daily goal, a 7-day streak goal after the first lesson, a streak nudge on the web that names tomorrow [observed: EV-0039; published: EV-0014; confirmed: EV-0049 for the nudge's copy]. The loss message comes once there is a streak to lose [published: EV-0042].
- **Why it works.** Sections 2.3 and 2.2.
- **How to apply it.** In the first week, set a near goal and show the next step. Keep loss language for users who have something to lose.
- **Limits.** That the web nudge is limited to the first three days is inferred from its condition [inferred from EV-0049].

## B. Earning the permission

### 3. Ask on your own screen, after a commitment, with one reason

- **What Duolingo does.** A primer comes before the system dialog, on the web today and on iOS in Duolingo's walkthrough of 2024, with the same sentence: "I'll remind you to practice so it becomes a habit!" [observed: EV-0040; published: EV-0022]. On the web it is the screen after the daily goal [observed: EV-0039]. Copy about habit got 5% more opt-ins than copy about losing a streak, and a line about learning success got 8% more among German learners than "Duolingo needs to send you notifications" [published: EV-0014, EV-0044].
- **Why it works.** Section 2.4.
- **How to apply it.** Put the ask directly after the user has stated a goal. Give one sentence that ties the notification to that goal. Say what the user gets, never what the product needs. Test the wording in each language: the German change did nothing in Spanish [published: EV-0044].
- **Limits.** No published number compares a primer with no primer.

### 4. Keep a "no" cheap, for both sides

- **What Duolingo does.** On the web primer, BLOCK moves on without the browser's dialog ever being requested, so the permission stays open, and a home message is a candidate to ask again later [observed: EV-0040; confirmed: EV-0049]. That message has not been seen on screen.
- **Why it works.** Section 2.4. The system dialog can be shown only while the permission is undecided, so a refusal there is expensive and a refusal on the product's own screen is not.
- **How to apply it.** Let the user decline on your screen. Do not call the system dialog after a decline. Ask again at a moment when the user has just got value, and not on every visit.
- **Limits.** Duolingo's own practice goes further than this advice: the home message is a candidate from the first load, and the primer's main button accepts (section H).

### 5. Ask only the questions whose answers you will use

- **What Duolingo does.** Onboarding asks why the user is learning and how much they want to practice, and saves both to the user before any account exists [observed: EV-0039]. In 2020 one reminder template was eligible only for users whose motivation was travel [published: EV-0003].
- **Why it works.** Section 2.6.
- **How to apply it.** For each onboarding question, write the message that will use the answer. If there is none, drop the question.
- **Limits.** Whether today's copy still uses the motivation is unknown.

## C. Timing

### 6. Send the cue when the user was free yesterday, a little early

- **What Duolingo does.** The practice reminder goes out 23.5 hours after the last practice. Duolingo moved to this rule from a time the user picked, and says that more complex timing has lost to it every time [published: EV-0042, EV-0043]. A new user starts with this mode on, and with 17:00 as the time used otherwise [confirmed: EV-0047].
- **Why it works.** Section 2.1.
- **How to apply it.** Anchor the reminder on the user's last session, less a short lead. Use a default hour for users with no history. Keep a setting for a fixed time, and let behavior take precedence unless the user turns that off.
- **Limits.** The 23.5 hours are Duolingo's, for a habit done once a day. Nothing published says how the lead was chosen.

### 7. Do not remind a user who has already done it

- **What Duolingo does.** Counting from the last practice does this by construction: a user who practices before the reminder is due moves the next reminder to the following day [inferred from EV-0042]. In the 2020 data, the reminders sent after a gap of several days are the ones most often followed by a lesson, which fits days skipped for users who had practiced [published: EV-0033; the reading is inferred].
- **Why it works.** Section 2.7: every needless message spends the channel.
- **How to apply it.** Check completion at send time, on the server or on the device.
- **Limits.** Not observed first-hand. The clock run will test it on Android (Q-050).

### 8. One deadline message, late, and only for users with something to lose

- **What Duolingo does.** The streak saver goes out at 22:00 if the streak has not been extended that day [published: EV-0042]. It is the second and last streak notification of the day [published: EV-0042].
- **Why it works.** Section 2.2.
- **How to apply it.** Send a single last call when the day's deadline is close. Send it only to users who hold the asset.
- **Limits.** Duolingo says users see this push as positive [published: EV-0042]. That is the sender's account. Press coverage has described the opposite feeling [published: EV-0029].

## D. Writing

### 9. Give the messages a sender

- **What Duolingo does.** Every notification comes from the owl [published: EV-0004]. The most personalized copy, "Hi, it's Duo", won a copy test with 5% more daily active users [published: EV-0043]. The tone is adapted per language and not only translated [published: EV-0044].
- **Why it works.** Section 2.5.
- **How to apply it.** Write in one consistent voice with a name. Decide what the voice may and may not do: tease, yes; shame, your call. Adapt the tone for each language with native writers.
- **Limits.** The guilt in Duolingo's voice is part of why it works and part of why it is criticized [published: EV-0020, EV-0029].

### 10. Keep a pool of templates, let eligibility personalize, and rotate

- **What Duolingo does.** In 2020 a bandit chose among the templates eligible for each user and lowered the score of templates sent recently. Against random choice it raised daily active users by 0.5% and the day-1 retention of new users by 2.2% [published: EV-0003]. Duolingo's stated idea was that a notification never seen before is especially convincing [published: EV-0006].
- **Why it works.** Section 2.6.
- **How to apply it.** Write many templates. Give each a condition on the user's state. Choose with some exploration, penalize what was sent lately, and score per language.
- **Limits.** The paper is from 2020. Whether the same method runs today is unknown.

## E. Limits on yourself

### 11. Set a budget, and make it hard to raise

- **What Duolingo does.** The team may change timing, copy and images freely. Raising the number of notifications needs strong justification and the CEO's approval [published: EV-0013]. The streak sends two a day [published: EV-0042]. The VP of Product names the alternative, quick wins from more pushes, and rejects it [published: EV-0045].
- **Why it works.** Section 2.7.
- **How to apply it.** Fix a number per user per day. Put the authority to raise it above the team that benefits from raising it. Enforce it in the client too: Duolingo's web client shows one notification at a time [confirmed: EV-0034].
- **Limits.** No total per day is published.

### 12. Measure the decay, stop, and say so

- **What Duolingo does.** Reminders stop after five to seven days without practice, and the last one says that they will stop [published: EV-0020, EV-0004]. In Duolingo's 2020 data the share of reminders followed by a lesson falls from 17% for the first of a run to 3 to 4% from the fourth on [published: EV-0033].
- **Why it works.** Sections 2.7 and 2.5.
- **How to apply it.** Track the response by position in a run of ignored messages. Stop where it flattens. Tell the user that you are stopping, and start again when they return.
- **Limits.** The stop covers the push reminder only. After it Duolingo changes channel and sender: a weekly email, campaigns at set times of the year, and prompts to the user's friends [published: EV-0050]. In one email log the reminder emails came back three days after their own stop [published: EV-0053]. None of this has been seen first-hand.

### 13. Let the system forgive

- **What Duolingo does.** A streak freeze covers a missed day. Two freezes worked better than one, and three no better than two [published: EV-0042, EV-0015]. Earning a lost streak back with lessons beat paying to repair it [published: EV-0042].
- **Why it works.** Section 2.8.
- **How to apply it.** Decide in advance what a slip costs. Give a small, bounded allowance, and a way back that asks for the behavior you want.
- **Limits.** Duolingo says the second freeze was "really bad" for its daily retention measure and good enough for weekly return to make up for it [published: EV-0042]. The right allowance depends on which of the two you serve.

## F. Around the push

### 14. Build cues that do not spend the budget

- **What Duolingo does.** A home-screen widget shows the streak and grows more urgent toward midnight, and Duolingo calls it as effective as its pushes [published: EV-0010]. The red dot on the app icon raised daily active users by 6% [published: EV-0043]. The web client holds a streak nudge whose strings place it at the end of a session [confirmed: EV-0049 for the copy; the placement is inferred].
- **Why it works.** Section 2.10.
- **How to apply it.** Offer the widget right after the permission, as Duolingo's iOS onboarding does [published: EV-0023]. Use the end of a session to set up tomorrow.
- **Limits.** The badge number is from 2017 or earlier.

### 15. Let users remind each other

- **What Duolingo does.** In a Friend Streak, a user can nudge a friend, and the friend receives a notification [published: EV-0012]. Learners with a Friend Streak are 22% more likely to finish the daily lesson, which is a correlation [published: EV-0018].
- **Why it works.** Section 2.9.
- **How to apply it.** Make a shared version of the asset, and let the nudge be sent by a person.
- **Limits.** One correlation. The notifications themselves have not been seen.

## G. Running it

### 16. Measure the behavior, keep a holdout, and distrust the easy number

- **What Duolingo does.** The bandit's reward was a lesson within two hours of the send, and a random 5% holdout was added [published: EV-0003]. The paper notes that this reward counts lessons the user would have done anyway [published: EV-0003]. In Duolingo's growth model the measure with the largest effect on daily active users is the share of current users who return the next day [published: EV-0019].
- **Why it works.** With a reminder that arrives just before the user's usual time, most "responses" are habits [inferred from EV-0042, EV-0003].
- **How to apply it.** Choose the short-term reward for learning speed and judge by retention against a holdout that gets no message.
- **Limits.** None beyond the age of the source.

### 17. Test the words, and let the user choose

- **What Duolingo does.** It has run more than 600 streak experiments in four years. Renaming a button to "Commit to my goal" was "a massive win", and adding a way to decline a goal was nearly as large as offering an easier one [published: EV-0042].
- **Why it works.** Section 2.3: a commitment counts when it is chosen.
- **How to apply it.** Treat copy as the cheapest experiment you have. Give every commitment a real way out.
- **Limits.** No numbers are given for these results.

## H. What we would not copy without a decision

These work by the user not noticing. Each is a choice with a cost in trust, and Duolingo's public statements do not discuss them.

- **Everything on by default.** The one new web user we created had the reminder, its email twin and 18 email switches on, and a user without an account cannot open the settings on the web [confirmed: EV-0047, EV-0048].
- **A main button that accepts.** On the web primer, CONTINUE requests the real permission dialog [confirmed: EV-0041].
- **A second ask that is ready from the first load.** The home message is a candidate as soon as the app loads, while the permission is undecided [confirmed: EV-0049]. Whether and how often it is shown is not known.
- **Guilt as the last word.** The stop notice works, by the CEO's account, because people feel bad [published: EV-0020].

## I. A build order

1. The daily action and the asset (1, 2).
2. The ask: primer, placement, wording (3, 4, 5).
3. The cue at the user's time, with a default (6, 7).
4. The deadline message (8).
5. The budget and the stop rule, before the volume grows (11, 12).
6. The voice and the template pool (9, 10).
7. Forgiveness (13).
8. The other surfaces and the social nudge (14, 15).
9. Measurement from the first day (16, 17).

## J. Limits of this playbook

- It describes one company's system from the outside. The reasons are Duolingo's own where marked `published`, and ours elsewhere.
- Nothing here has been observed as a delivered notification (Q-055), and the Android app has not been read (P3).
- The principles about timing and stopping rest partly on data from 2020 [published: EV-0033].
- The part of the system that follows the stop, and all of email, is known from public sources only, and is not yet turned into principles here (Q-051, Q-052).
