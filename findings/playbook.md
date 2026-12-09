# Playbook (D8)

Question: Q-073. Version 2, written 2026-12-08, with the received pushes and the clock runs. Version 1 (2026-12-02) was written before any notification had been received, version 0 (2026-11-30) before the Android work. The lines new in version 2 were audited on 2026-12-08 (Q-080, 25 claims, three votes each), and every fix and review was applied or narrowed.

These are principles for designing a notification system, drawn from what this project has found about Duolingo's. The levers behind them are explained in `psychology.md`, and the section numbers below point there.

How to read it:
- **What Duolingo does** is a finding. It carries a label and evidence ids.
- **How to apply it** is our advice. It follows from the finding and is not itself a finding.
- **Limits** says how far the evidence goes.

What version 1 rests on: public statements, Duolingo's public 2020 dataset, the web client's code and three passes over the website without an account; and since version 1 the Android build 6.106.7 read in its code, two walks of the Android sign-up on one emulator, the experiment arms of those two installs, and the simulator that replays the rules. Version 2 adds what reached ONE Android install from the server in the four days after its one lesson, a trial user who stayed away [observed: EV-0126, EV-0129, EV-0131, EV-0132, EV-0134, EV-0135]. The phone was off for most of those days, so a push with a short lifetime could have been sent and have expired unseen [observed: EV-0134]. It also adds five offline clock runs on the two installs, which show what the phone does with no server [observed: EV-0137, EV-0145, EV-0147, EV-0148, EV-0149, EV-0150, EV-0151]. None of these principles has been tried on a product of our own. The effect sizes are Duolingo's own reports, for a daily-use product with a mascot, a streak and a very large experiment program. For everything known only from the Android code there is no effect size at all: an experiment arm in the code is something Duolingo is trying, not something it has found to work.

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
- **Limits.** That the web nudge is limited to the first three days is inferred from its condition [inferred from EV-0049]. Duolingo's Android app does not wait for the seventh day. In the one no walk, an ask five minutes after the refused primer read "Protect your 1 day streak with daily reminders!" [observed: EV-0112; confirmed: EV-0115].

## B. Earning the permission

### 3. Ask on your own screen, after a commitment, with one reason

- **What Duolingo does.** A primer comes before the system dialog, on the web today, on iOS in Duolingo's walkthrough of 2024 (it shows the primer with a mock of the dialog; that the real dialog follows is our reading) and on Android in our two walks, with the same sentence: "I'll remind you to practice so it becomes a habit!" [observed: EV-0040, EV-0112, EV-0116; published: EV-0022; confirmed: EV-0083]. On the web it is the screen after the daily goal [observed: EV-0039]. In the two Android walks it was the 12th screen, about two minutes in, two screens after the daily goal with its button "I'M COMMITTED", before the first lesson and before any account [observed: EV-0112, EV-0116]. Copy about habit got 5% more learners to opt in than copy about reminders that keep the streak, and a line about learning success got 8% more among German learners than "Duolingo needs to send you notifications" [published: EV-0014, EV-0044].
- **Why it works.** Section 2.4.
- **How to apply it.** Put the ask directly after the user has stated a goal. Give one sentence that ties the notification to that goal. Say what the user gets, never what the product needs. Test the wording in each language: the German change "had no significant impact" in Spanish [published: EV-0044].
- **Limits.** No published number compares a primer with no primer.

### 4. Keep a "no" cheap, for both sides

- **What Duolingo does.** On the web primer, BLOCK moves on without the browser's dialog ever being requested, so the permission stays open, and a home message is a candidate to ask again later [observed: EV-0040; confirmed: EV-0049]. That message has not been seen on screen. On Android the two walks showed both branches: after a yes on the primer, Android's own dialog came within 0.6 seconds, and after a no it never came in the whole walk [observed: EV-0112, EV-0116].
- **Why it works.** Section 2.4. The system dialog can be shown only while the permission is undecided, so a refusal there is expensive and a refusal on the product's own screen is not.
- **How to apply it.** Let the user decline on your screen. Do not call the system dialog after a decline. Call it at once after a yes, while the user still means it. Ask again at a moment when the user has just got value, and not on every visit.
- **Limits.** Duolingo's own practice goes further than this advice: the home message is a candidate from the first load, the primer's main button accepts, and on Android the next ask came five minutes after the no (principle 18 and section I).

### 5. Ask only the questions whose answers you will use

- **What Duolingo does.** Onboarding asks why the user is learning and how much they want to practice, and saves both to the user before any account exists [observed: EV-0039]. In 2020 one reminder template was eligible only for users whose motivation was travel [published: EV-0003].
- **Why it works.** Section 2.6.
- **How to apply it.** For each onboarding question, write the message that will use the answer. If there is none, drop the question.
- **Limits.** Whether today's copy still uses the motivation is unknown.

## C. Timing

### 6. Send the cue when the user was free yesterday, a little early

- **What Duolingo does.** By the account of Duolingo's retention PM in 2024, the practice reminder goes out 23.5 hours after the previous day's practice. Duolingo moved to this rule from a time the user picked, and says that more complex timing has lost to it every time [published: EV-0042, EV-0043]. The CEO gave the delay as 24 hours in 2023 [published: EV-0004]. In the data Duolingo released in 2020, most reminders came 24 hours after the previous reminder, so on days without practice the reminder repeats at the same hour [inferred from EV-0033]. The three trial users we created, one on the web and two on Android, stored smart scheduling on and a reminder time of 17:00 [confirmed: EV-0047; observed: EV-0118]. That the stored mode is the 23.5-hour rule, and that 17:00 is the time used otherwise, is our reading [inferred from EV-0047, EV-0022]. Neither Android walk met a screen that asks for a time [observed: EV-0112, EV-0116]. On our one Android install the first reminder was sent 24 hours after its lesson, to within two seconds [observed: EV-0127]. The three reminders at 20:01 on 12-04 to 12-06, the ones not flagged churn prevention, were sent 24, 48 and 72 hours, to within a second, after 20:01:34 on 12-03. At that minute the app, never opened, wrote its saved user in the background after the phone came back online, and the user's zone changed from GMT to the Mac's [observed: EV-0126, EV-0131, EV-0134]. That this write, or the zone change in it, moved the reminder is our reading; the phone's receipt reports at 20:01:18 and 20:01:20 are another candidate [inferred from EV-0126, EV-0129, EV-0134].
- **Why it works.** Section 2.1.
- **How to apply it.** Anchor the reminder on the user's last session, less a short lead. Use a default hour for users with no history. Keep a setting for a fixed time, and let behavior take precedence unless the user turns that off.
- **Limits.** The 23.5 hours are Duolingo's, for a habit done once a day. Nothing published says how the lead was chosen.

### 7. Do not remind a user who has already done it

- **What Duolingo does.** Counting from the last practice does this by construction: a user who practices before the reminder is due moves the next reminder to the following day [inferred from EV-0042]. In our analysis of the data Duolingo released in 2020, the reminders sent after a gap of several days are the ones most often followed by a lesson, which fits days skipped for users who had practiced [inferred from EV-0033].
- **Why it works.** Section 2.7: every needless message spends the channel.
- **On Android.** The phone makes the same check for what it posts itself. The streak alarm goes off only if the streak is not yet extended that day, and the phone's own reminder, when its flags are on, posts only on a day without XP [confirmed: EV-0099, EV-0085, EV-0109]. After a lesson the icon probably falls back to a standard one; the method that does this decompiled badly [inferred from EV-0109]. Strings in a worker that did not decompile name a skip of the one-hour copy when the streak is extended [inferred from EV-0080, EV-0110].
- **How to apply it.** Check completion at send time, on the server and again on the device, for everything either of them posts.
- **Limits.** Not observed first-hand. The clock runs could not test it: on the yes install one tap on the path's current lesson gave "Go online to take this lesson" [observed: EV-0148]. The no install was not tried. One lesson online is planned (Q-040).

### 8. One deadline message, late, and only for users with something to lose

- **What Duolingo does.** The streak saver goes out at 22:00 if the streak has not been extended that day [published: EV-0042]. It is the second of the two notifications a day that Duolingo ties to the streak [published: EV-0042]. On our one install the server sent it at 22:28 on the first evening, and it arrived in the same second [observed: EV-0131]. On the next two evenings it was sent at 20:03:33, 1 minute 58 seconds after that day's 20:01 reminder, while the phone was off; both reached the phone only at its return on 12-06 [observed: EV-0134]. Each carried a countdown to midnight, and the payloads gave the user two, one and no freezes [observed: EV-0131, EV-0134]. The one of 12-05, shown on 12-06, counted down to a midnight a day late (principle 24) [observed: EV-0135]. An hour after the first was delivered, a silent push from the server had the phone post it again [observed: EV-0132].
- **Why it works.** Section 2.2.
- **On Android.** By the code read of 6.106.7, the phone does not show a streak saver that arrives before 20:00 on its own clock, unless a debug flag is set [confirmed: EV-0068]. Every streak saver our install received arrived after 20:00, so this gate was not seen at work [observed: EV-0131, EV-0134]. When the push leaves the re-send to the phone, the code posts the streak saver again an hour later, if it is still showing, and under an experiment once more at 23:50, after a one-hour copy posted before 23:00; each copy re-posts the notification still showing under the same tag and id [confirmed: EV-0078, EV-0155, EV-0156]. Our install's pushes gave the re-send to the server, and the phone made no copy [observed: EV-0131, EV-0132].
- **How to apply it.** Send a single last call when the day's deadline is close. Send it only to users who hold the asset. Let the client refuse to show it early.
- **Limits.** Duolingo says users see this push as positive [published: EV-0042]. That is the sender's account. Press coverage has described the opposite feeling [published: EV-0029]. Whether the copies keep this message single is the subject of principle 21.

## D. Writing

### 9. Give the messages a sender

- **What Duolingo does.** The CEO says all of Duolingo's notifications come from the owl [published: EV-0004]. The most personalized copy, "Hi, it's Duo", won a copy test with 5% more daily active users [published: EV-0043]. The tone is adapted per language and not only translated [published: EV-0044].
- **Why it works.** Section 2.5.
- **How to apply it.** Write in one consistent voice with a name. Decide what the voice may and may not do: tease, yes; shame, your call. Adapt the tone for each language with native writers.
- **Limits.** The guilt in Duolingo's voice is part of why it works and part of why it is criticized [published: EV-0020, EV-0029].

### 10. Keep a pool of templates, let eligibility personalize, and rotate

- **What Duolingo does.** In 2020 a bandit chose among the templates eligible for each user and lowered the score of templates sent recently. Against random choice it raised daily active users by 0.5% and the day-1 retention of new users by 2.2% [published: EV-0003]. Duolingo's stated idea was that a notification never seen before is especially convincing [published: EV-0006].
- **Why it works.** Section 2.6.
- **How to apply it.** Write many templates. Give each a condition on the user's state. Choose with some exploration, penalize what was sent lately, and score per language.
- **Limits.** The paper is from 2020. Whether the same method runs today is unknown. The Android build fits a server that still chooses the words: the app reads a push's title and body from the payload, with a built-in fallback title for practice and resurrection pushes; its shipped strings hold no pool of reminder lines; and a tap is reported with the push's template [confirmed: EV-0067, EV-0084, EV-0088]. Downloaded strings were not checked, and the build does not show how the words are chosen.

## E. Limits on yourself

### 11. Set a budget, and make it hard to raise

- **What Duolingo does.** The team may change timing, copy and images freely. Raising the number of notifications needed strong justification and the CEO's approval, by a former product chief's account of his own years, written in 2023 [published: EV-0013]. The streak sends two a day [published: EV-0042]. The VP of Product names the alternative, quick wins from more pushes, and rejects it [published: EV-0045].
- **Why it works.** Section 2.7.
- **How to apply it.** Fix a number per user per day. Put the authority to raise it above the team that benefits from raising it. Enforce it in the client too. Duolingo's clients have filters of their own: the web client posts every notification under one tag, so a new one replaces the one showing, and the Android client drops a push that carries a date other than today and a push whose id equals the last one's [confirmed: EV-0034, EV-0068]. Whether these serve a budget or only tidy up delivery is not known.
- **Limits.** No total per day is published. Whether what the Android phone posts by itself counts toward the governed number is not known (principle 21).

### 12. Measure the decay, stop, and say so

- **What Duolingo does.** Reminders stop after five days without practice by a statement of 2022, and after seven by statements of 2023 and 2025, and the last one says that they will stop [published: EV-0020, EV-0004, EV-0050]. In our analysis of the data Duolingo released in 2020, the share of reminders followed by a lesson within two hours falls from 17% for the first of a run to 3 to 4% for the fourth to sixth, where a run is a chain of reminders about 24 hours apart [inferred from EV-0033]. That fall may also be the more responsive users leaving the run, and the first position includes reminders with no run behind them.
- **Why it works.** Sections 2.7 and 2.5.
- **How to apply it.** Track the response by position in a run of ignored messages. Stop where it flattens. Tell the user that you are stopping, and start again when they return.
- **Limits.** The stop covers the push reminder only. For users past it, Duolingo's retention lead describes three other things on different timescales: a weekly progress email in the first weeks, campaigns at set times of the year, and prompts to the friends of a user gone for months [published: EV-0050]. In one email log the reminder emails came back three days after their own stop [published: EV-0053]. None of this has been seen first-hand. In the Android code the phone's own reminder, when its flags are on, has a stop too, 6 days after the latest XP [confirmed: EV-0085, EV-0109]. So a stop rule has to be written once for every sender and channel, or the user who was told "we'll stop" keeps hearing from the others.

### 13. Let the system forgive

- **What Duolingo does.** A streak freeze covers a missed day. Two freezes worked better than one, and three no better than two [published: EV-0042, EV-0015]. Earning a lost streak back with lessons beat paying to repair it [published: EV-0042].
- **Why it works.** Section 2.8.
- **How to apply it.** Decide in advance what a slip costs. Give a small, bounded allowance, and a way back that asks for the behavior you want.
- **Limits.** Duolingo says the second freeze was "really bad" for its daily retention measure and good enough for weekly return to make up for it [published: EV-0042]. The right allowance depends on which of the two you serve. Two things from the Android work belong here. The app can give a free freeze as it opens. In some arms, the code's decision at app open says yes only when a value named for the probability of returning tomorrow is 0.5 or less, and other arms use a predicted 7-day lift [confirmed: EV-0152]. The app fetches that probability from the server [confirmed: EV-0107]. That a yes is the award, so that the freeze goes to the users the server expects to lose and the gift is rationed by a prediction, is our reading of the event names; what the callers do with a yes was not read [inferred from EV-0108, EV-0152; version 2 of this file had "above 0.5", from the reversed decompilation of EV-0108]. And a forgiven day keeps the streak alive, so the deadline messages can come one more night. On our one install a held freeze did not keep the streak saver back: it was sent with two freezes held and with one [observed: EV-0131, EV-0134]. Whether that holds for other users is not known (H-14), and the simulator's extra night rests on it [inferred from EV-0015, EV-0042, EV-0078]. Decide whether a forgiven day is also a quiet day.

## F. Around the push

### 14. Build cues that do not spend the budget

- **What Duolingo does.** A home-screen widget shows the streak and grows more urgent toward midnight, and Duolingo reports that learners found it as effective as its pushes, without a measurement [published: EV-0010]. The red dot on the app icon raised daily active users by 6% [published: EV-0043]. The web client holds a streak nudge whose strings place it at the end of a session [confirmed: EV-0049 for the copy; the placement is inferred].
- **Why it works.** Section 2.10.
- **How to apply it.** Offer the widget right after the permission, as Duolingo's iOS onboarding does and as the Android sign-up did in both walks [published: EV-0023; observed: EV-0112, EV-0116]. Use the end of a session to set up tomorrow. Principle 19 takes this further.
- **Limits.** The badge number is from 2017 or earlier. Offline, on the one install with a widget, the widget went on after the streak was lost, as a count of the days since the streak's last day, and the count kept running after an offline open of the app [observed: EV-0146, EV-0147]. The code's count has no last step [confirmed: EV-0142]. The server had sent a timeline of cards whose expiry stamp has no zone, and no reader of it was found, so whether these cards were the phone's own or the server's is open, and what the widget says online was not seen [observed: EV-0146; confirmed: EV-0143]. Section I lists this as a choice, not a principle.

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
- **Limits.** No numbers are given for these results. In the two Android walks, "A streak is born!" and the streak goal had no way out (section I) [observed: EV-0112, EV-0116].

## H. What the Android app adds

These eight come from the Android app: 18 to 22 from the code and the two walks, 23 to 25 from the received pushes and the clock runs. Duolingo has stated no reason for any of them, and none has a published effect. Where the code holds an experiment, the advice is about the shape of the thing, not a claim that it works.

### 18. After a no, ask again with another reason, further apart, up to a cap

- **What Duolingo does.** While notifications stay off, the Android app asks again at the end of lessons and on the home screen. One screen, "Turn on reminders for when your streak is in danger!", needs 3 days since the primer and since the last such ask [confirmed: EV-0083, EV-0081, EV-0109]. Read as smali, it is the control arm's and is added only while a counter of its showings is below two; a step whose trigger was not traced can reset that counter, and three more gates of the screen did not resolve [confirmed: EV-0153]. Two other arms show a screen with a mock push for one of four reasons that take turns: a friend streak, running out of streak freezes, the habit, the leaderboard. They allow up to 8 or 12 asks, or 9 or 13 with a friend streak, with gaps of 2, then 7, then 14 days [confirmed: EV-0094, EV-0095, EV-0109]. Every such screen is logged when shown and when tapped [confirmed: EV-0090, EV-0091].
- **Why it works.** Section 2.13: a user who was not moved by one reason is shown another, at a moment of engagement, and the first no was made cheap enough to allow it (principle 4).
- **How to apply it.** Ask again only after the user has just got value. Give a different reason each time, and make it true of this user now. Widen the gap after every no. Fix a cap in advance. Stop asking when the user stops coming.
- **Limits.** The four arms say that Duolingo is testing how often to ask; no result is known. Both installs we read stored this experiment as control and not eligible at the end of onboarding; whether they would enter it later is not known [observed: EV-0119]. In the one no walk the first re-ask came 5 minutes 12 seconds after the no, which is sooner than this advice allows [observed: EV-0112]. One mock push shows a loss that is not the user's own (section I).

### 19. Let the urgency rise on a quiet surface before it rises in messages

- **What Duolingo does.** On a day without a lesson, while a streak is alive, the Android code re-checks the home-screen icon at 12:00, 18:00 and 21:00 and picks from a later set of variants each time, and from 21:00 on some phones the app's name gets an emoji [confirmed: EV-0102, EV-0103]. When a freeze covered the day before, the code instead shows a frozen icon until 21:00 and skips the 12:00 and 18:00 checks [confirmed: EV-0103, EV-0157]. That the later variants look stronger is our reading of their names. Offline, on two installs, with the clock moved in hops, the icon was seen at work: a frozen icon on the mornings after covered nights (on the yes install one such morning gave an inactive icon instead), a streak-saver icon each evening, before and after the streak was lost, through the sixth day after the last open of the app (where the last open was the lesson's, the lesson day itself had none), and then no further icon check [observed: EV-0145, EV-0149, EV-0150, EV-0151]. By the code, that week is counted from the last time the app was in the foreground [confirmed: EV-0157]. On the one run carried on to an open, the checks came back only at that open [observed: EV-0145, EV-0147]. After a lesson the icon probably falls back to a standard one; the method that does this decompiled badly [inferred from EV-0103, EV-0109]. The widget shows the streak all day, and Duolingo describes it as growing more desperate toward midnight [published: EV-0010]. The 22:00 streak saver comes after all three icon changes [published: EV-0042].
- **Why it works.** Sections 2.15 and 2.10: a state the user meets at a glance repeats the deadline without interrupting anyone, and it leaves the message for the last hours.
- **How to apply it.** Give the product a visible state that changes as the day's deadline nears: a widget, an in-app element, the icon where the platform lets you. Start quiet. Reset it the moment the action is done.
- **Limits.** No number is published for the icon. In the release build its alarms are inexact, so Android may run them late [confirmed: EV-0109, EV-0110]. We found no check of the notification permission on the icon's path, and its alarms were armed in the no walk [inferred from EV-0102, EV-0103, EV-0157; observed: EV-0113]. Offline, the install that declined had the same schedule of icon checks as the one that accepted, and the same end. The icons themselves were random draws, one morning differed (frozen on one, inactive on the other), and the declining install also held unhinged-icon alarms that changed nothing [observed: EV-0145, EV-0151]. A user who refused notifications has not agreed to this either (section I).

### 20. Offer the committed user an alarm of their own

- **What Duolingo does.** In one experiment arm, on Samsung, Google and Motorola phones, the app offers a streak alarm at the end of a lesson to users who already allow notifications [confirmed: EV-0097]. The user picks a time, 20:00 to 23:00 in the default picker [confirmed: EV-0098]. The alarm goes off daily at that time only if the streak is alive and not yet extended. It shows full screen over the lock screen when Android allows, has no sound, vibrates by a setting or not at all, and stops by itself after about five minutes [confirmed: EV-0099, EV-0100, EV-0110]. Its title is in the user's voice: "Do my Duolingo" [confirmed: EV-0100].
- **Why it works.** Section 2.16: it is the user's own plan coming due, not the product asking.
- **How to apply it.** Offer it only after the user has opted in to notifications. Let the user choose the time, and word it as theirs. Fire it only while the action is still undone. Make it end by itself.
- **Limits.** One arm of one experiment. Both our installs stored it as control and not eligible at the end of onboarding [observed: EV-0119]. It asks for two strong system permissions, exact alarms and full-screen alerts [confirmed: EV-0101]. That is a lot to ask for a lesson.

### 21. Decide in one place what the client may add to what the server sends

- **What Duolingo does.** Duolingo describes two streak pushes a day and a ceiling on volume [published: EV-0042, EV-0013]. In the Android code the phone can add to them under experiments and flags. When a push that was shown leaves the re-send to the phone, the phone posts it again an hour later if it is still showing: for every kind, or, in the treatment of the targeted re-send experiment, for 15 kinds and accounts older than 14 days. When the push gives the re-send to the server, the phone cancels its copy. Under another experiment, a streak saver whose one-hour copy was posted before 23:00 gets one more at 23:50. And the phone has a practice reminder of its own [confirmed: EV-0078, EV-0079, EV-0085, EV-0155, EV-0156]. A copy re-posts the notification still showing, under the same tag and id; it does not add a second one [confirmed: EV-0155]. So for one push the phone's copy and the server's re-post are alternatives; that a user never gets both is our reading, and the server's side of it was not seen [inferred from EV-0156, EV-0131]. By strings in code that did not decompile, a copy is skipped when the original was tapped, swiped away or cleared [inferred from EV-0080, EV-0110]. In the simulator, on every timeline with a missed day, a user with every phone extra on gets about 2.2 to 3.6 times what the server's rules alone send, and a missed day can bring six notifications (the table in `longitudinal/README.md`) [inferred from EV-0042, EV-0078, EV-0085, EV-0099, EV-0155, EV-0156]. That is for a user in every arm who never taps, with pushes that leave the re-send to the phone and the streak saver at the published 22:00. With a streak saver at 20:03, as our install got, the 23:50 copy becomes reachable too [inferred from EV-0134, EV-0155]. The server's rules alone, there, leave out the server's own re-post and its churn-prevention push, so the multiple is against the published floor and not against what our install received; and our install's pushes gave the re-send to the server, so its phone made no copy [observed: EV-0131, EV-0135]. The simulator counts each time the phone posts and does not keep the shade, so the count is an upper bound; and since a copy re-posts in place, six alerts are fewer notifications showing at once.
- **Why it works.** Section 2.17 gives the case for a copy: it is aimed at the message that was not seen. Section 2.7 gives the case against: each ignored message is practice at ignoring the next.
- **How to apply it.** Count every notification the user sees against one daily budget, whoever posts it. If the client may repeat a message, allow it once, only while the original is still unseen, and let it expire at the deadline. Never let a client version and a server version of the same reminder both reach one user.
- **Limits.** Whether Duolingo counts the phone's copies toward its governed number is not known. Both installs we read stored the targeted one-hour copy's experiment as control and not eligible at the end of onboarding [observed: EV-0119]. One experiment's name suggests the re-send is moving to the server, which would put it under one roof; that is a lead from a name [inferred from EV-0119]. With smart scheduling off, the phone's own reminder lands at the same minute as the server's in the simulator, so it may be a stand-in and not an extra. Offline, where no push came for a copy to follow, our two installs posted no notification of their own in up to 37 days [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. What our one install received beyond the stated two pushes came from the server: one or two more practice pushes a day, flagged churn prevention, and on the one evening watched online, a silent push an hour after each delivery that had the phone post again the notification still showing [observed: EV-0126, EV-0129, EV-0132, EV-0134]. So the one budget has to cover the server's own add-ons too.

### 22. Put each add-on behind its own switch, and report every step

- **What Duolingo does.** Each of the two installs stored 554 experiment entries, which by their fields are the server's assignments [observed: EV-0119; the source inferred]. The notification layer on Android is a set of add-ons, each behind its own flag or arm: the copies, the 23:50 call, the alarm, the re-ask cadence [confirmed: EV-0078, EV-0094, EV-0097]. The app reports each push when it arrives and when it is tapped, the permission request and its result, most ask screens when shown and when tapped, and a channel's change when the app next checks its channels [confirmed: EV-0088, EV-0089, EV-0090, EV-0091].
- **Why it works.** Section 2.19: what can be switched per user can be measured alone.
- **How to apply it.** One flag per behavior. Log shown, tapped, dismissed and switched off, per channel and for the whole app. Before raising an arm's share, replay the arms in combination: independent add-ons multiply, and in our simulator they give 392 distinct notification histories on one timeline with a missed day, from the settings and arms of a user without freezes and without email [inferred from EV-0078, EV-0085, EV-0094, EV-0099].
- **Limits.** This says how to find out, not what will be found. The simulator treats every arm as independent, and Duolingo may keep some apart.

### 23. Retry to a device, not to a person, and stop at the receipt

- **What Duolingo does.** To our install while it was off, the server sent each push up to six times in 80 minutes, at about 5, 16, 17, 32 and 80 minutes after the first [observed: EV-0126, EV-0134]. On the one evening the phone was online, three messages it received at their first send, two silent re-posts and a streak saver, were not sent again in the 80 minutes after; a fourth, the streak saver's re-post, was watched for an hour only [observed: EV-0129, EV-0131, EV-0132]. At the return of 12-06, the sixth send of a push whose first five the phone had received had not come two minutes after it was due [observed: EV-0134]. Repeats that arrived one after another gave one post [observed: EV-0126]. Apart from that, on the one evening watched online, one hour after the phone's receipt a silent push had the phone post the showing notification again, with an alert [observed: EV-0129, EV-0132]. Where two pushes' repeats alternated, each was posted again: one return brought 53 messages and 27 posts in five seconds [observed: EV-0134, EV-0135].
- **Why it works.** Retrying delivery is plumbing: it makes sure a message arrives once. A re-post is a second look at the user (2.17), and spends attention.
- **How to apply it.** Retry until the device acknowledges, with backoff, and drop repeats on the device by id, so that no delivery retry ever reaches the screen, interleaved or not. Treat a re-post as a new notification in the one budget (21).
- **Limits.** One install. That the receipt ends the ladder is our reading of one ladder that stopped after the phone's receipt, with two minutes of margin. The messages received at their first send fit it but do not test it: a ladder may start only for a message Firebase could not deliver at once, and it may follow Firebase's delivery and not the app's receipt, which fell in the same seconds [inferred from EV-0129, EV-0131, EV-0132, EV-0134]. Whether Duolingo counts the re-post toward its governed number is not known.

### 24. Let a deadline message end with its deadline, everywhere it shows

- **What Duolingo does.** The streak saver carries a timer that runs out at 00:00, and on the one evening watched it left the shade at midnight, by the timeout the app had set on its group and not by a later cancel [observed: EV-0131, EV-0132, EV-0159]. By the code read, the phone does not show a streak saver that arrives before 20:00, nor a push that carries an intended date other than today [confirmed: EV-0068]. None of the 69 messages the one install received carried such a date [observed: EV-0126, EV-0134]. At a daily job near 04:00 the app cancels its notifications posted more than 48 hours before [confirmed: EV-0138; observed: EV-0145]. Yet at one return the phone showed the streak saver of the evening before, delivered only then, counting down in red to a midnight a day late [observed: EV-0135]. The pushes our install received had a lifetime of 28 days [observed: EV-0134].
- **Why it works.** Section 2.23: a message that outlives its deadline asks for something that can no longer be done, and teaches the user that the alarm can be ignored.
- **How to apply it.** Give every time-bound message an absolute expiry, set the transport's lifetime to it, and drop on the device anything delivered after it. Clear old notifications on a schedule.
- **Limits.** One stale countdown, at one return of a phone that had been off for two days. On a phone that is online the deadline held.

### 25. Make the tap land on the action

- **What Duolingo does.** One tap on the practice reminder, offline, started the app with a small trampoline on top, and two seconds later the app started its session screen by itself; the shade emptied at the click [observed: EV-0148]. That the session screen is a lesson rests on its class name; its extras were not read [inferred from EV-0148]. At two offline opens the app greeted the user. On one install, after 31 days without an open: "Am I dreaming? You came back!" [observed: EV-0147]. On the other, at a second open 8 days after the first and 14.7 days after the sign-up and its lesson: "Welcome back! It’s so good to see you again!" [observed: EV-0150]. What starts the welcome-back screen, the days since the last open or since the lesson, is not known.
- **Why it works.** Section 2.22: every step between the cue and the behavior loses users.
- **How to apply it.** Route the tap to the smallest next step the message asked for, not to a home screen. Greet a returning user before showing what was lost.
- **Limits.** One tap, offline: the session screen closed itself 0.33 seconds after it was shown, and the user was left on the home path [observed: EV-0148]. That it closed for want of a network is our reading of a later, separate tap on the path, which said "Go online to take this lesson" [inferred from EV-0148]. Whether other kinds of push land on their action was not tested.

## I. What we would not copy without a decision

These work by the user not noticing, or by leaving the user no answer. Each is a choice with a cost in trust, and Duolingo's public statements do not discuss them.

- **Everything on by default.** The one new web user we created had the reminder, its email twin and 18 email switches on, and a user without an account cannot open the settings on the web [confirmed: EV-0047, EV-0048]. Both Android installs held the reminder by push and by email switched on, for a trial user without a profile or an email address [observed: EV-0118].
- **A main button that accepts.** On the web primer, CONTINUE requests the real permission dialog [confirmed: EV-0041]. On the Android primer in the two walks, the full-width button was the yes and the only no was a grey "Don't allow" on the imitation card [observed: EV-0112, EV-0116].
- **A second ask that is ready from the first load.** The web's home message is a candidate as soon as the app loads, while the permission is undecided [confirmed: EV-0049]. Whether and how often it is shown is not known.
- **A second ask five minutes after a no.** In the one Android no walk, with the day-old streak as the reason [observed: EV-0112].
- **Asks with no way to say no.** In both Android walks: the widget screen in onboarding, "A streak is born!" and the streak goal [observed: EV-0112, EV-0116].
- **A loss that is not the user's.** A re-ask screen shows the mock push "You fell to #5!", where the "#5" is fixed text in the shipped English string [confirmed: EV-0096, EV-0109].
- **A surface that changes without any permission.** The icon and the app's name. We found no check of the notification permission on that path, and its alarms were armed for the user who said no [inferred from EV-0102, EV-0103; observed: EV-0113].
- **More intensity for those who respond least.** On a phone with haptics, a practice push vibrates for a user whose 2-hour response rate is 0.3 or less [confirmed: EV-0106].
- **A switch that exists only after the first message.** The app creates each of its own notification channels when it first builds a notification on it, so a new user cannot turn a single category off in the system settings before receiving one. The switch for the whole app is there from the start [confirmed: EV-0070, EV-0072; the consequence inferred].
- **A channel that needs no yes.** Email was never asked about in the onboardings we walked, and in the simulator's rules it is the one chain that needs neither the permission nor a streak [observed: EV-0039, EV-0112, EV-0116; inferred from EV-0050, EV-0052, EV-0053].
- **Guilt as the last word.** The stop notice works, by the CEO's account, because people feel bad [published: EV-0020].
- **A count of the days away, with no end.** Offline, once the streak was gone, the widget said "5 days abandoned", "1 week without you", and "37 days waiting for you" six days after an offline open of the app; it counts from the streak's last day [observed: EV-0146, EV-0147]. The code's count has no last step [confirmed: EV-0142]. Whether these cards were the phone's own or from the server's timeline of cards is open, as that timeline's expiry stamp has no zone [observed: EV-0146]. The pushes stop after a week, and this does not.
- **A second push a day outside the stated budget.** Duolingo describes two streak pushes a day [published: EV-0042]; our one install also got a practice push flagged churn prevention on each of four days, two on the fourth [observed: EV-0126, EV-0134]. Who gets it, and whether it counts against the budget, is not known.

## J. A build order

1. The daily action and the asset (1, 2).
2. The ask: primer, placement, wording (3, 4, 5).
3. The cue at the user's time, with a default, and a tap that lands on the action (6, 7, 25).
4. The deadline message, with its expiry (8, 24).
5. The budget and the stop rule, before the volume grows, one budget for server and client, and delivery retries that never reach the screen (11, 12, 21, 23).
6. The voice and the template pool (9, 10).
7. Forgiveness (13).
8. The other surfaces and the social nudge (14, 15), then the rising state on a quiet surface (19).
9. Measurement from the first day, with a switch per add-on (16, 17, 22).
10. Only then, for users who are already in: the ladder of asks after a no (18) and the user's own alarm (20).

## K. Limits of this playbook

- It describes one company's system from the outside. The reasons are Duolingo's own where marked `published`, and ours elsewhere.
- The delivered notifications are those of one install, a trial user who stayed away, over four days (Q-055). No active learner's day, no email and no web push has been seen.
- The Android principles rest on one build read in code, on two walks on one emulator, on those sends, and on five offline clock runs of two installs, both control for the targeted copy and the streak alarm. Offline no push came for a copy to follow, and the app set no alarm but the icon's and the widget's: so the phone's copies could not fire there, and its own reminder did not, perhaps because its flags are off, which was not read [observed: EV-0145, EV-0147, EV-0149, EV-0151]. Online, our install's pushes gave the re-send to the server, and the phone set no alarm for a copy [observed: EV-0131, EV-0135]. So what principles 20 and 21 say of the copies, the streak alarm and the phone's own reminder rests on the code; the icon of principle 19 was also seen offline (Q-045, Q-050).
- The principles about timing and stopping rest partly on data from 2020, in our own analysis of it [inferred from EV-0033].
- The part of the system that follows the stop, and all of email, is known from public sources only. It appears here as limits of principle 12 and in section I, not as principles of its own.
