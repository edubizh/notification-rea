# Prior art (P1): what is public about Duolingo's notification system

Questions: Q-010, Q-011, Q-012. Sources: EV-0001 to EV-0030, all of kind `publication`, collected on 2026-11-30 by the `prior-art-sweep` workflow. Four research lanes each registered their sources, and an adversarial verifier then re-fetched the sources behind the 32 strongest claims. Every claim below was written after its verdict was applied.

Four more sources were added later the same day, for Q-072: EV-0042 to EV-0045. One researcher read them, and the chief checked the quotes used here against the saved texts. They have not been through the adversarial pass. EV-0042, a podcast, was read in a third-party transcript and not checked against the audio. The statements that rest on these four are the ones that cite them.

Twelve more followed for Q-051 and Q-052 (EV-0050 to EV-0061): a second interview with the retention lead, two third-party inbox records, a third-party reading of the Android app's code, an earnings call, and several smaller items. Each was read by one researcher. The quotes from EV-0050 that the findings use were checked by the chief against the saved transcript. Section 1.8 and hypotheses H-19 to H-25 are where they land.

How to read this file:
- Everything here is `published` at best. It means someone said it. Nothing here is `confirmed` for the current app.
- Each source has a date. The app ships about once a week [published: EV-0009], so an old statement is a hypothesis about today's build.
- Section 4 turns the claims into hypotheses, and names the phase and method that will test each one.
- Section 5 lists the rules the simulator (D10) can start from.

## 1. What Duolingo itself has said (Q-010)

### 1.1 Which copy is sent: the template bandit

- In 2020 the copy of the daily practice-reminder push was chosen by a bandit, the Recovering Difference Softmax Algorithm [published: EV-0003, EV-0006]. The paper covers which template is sent. It does not cover when a reminder is sent [published: EV-0003]. Whether the same algorithm runs today is not known.
- **Eligibility.** The notification service hands the bandit the set of templates that are eligible for this user at this moment. The bandit does not know the eligibility rules [published: EV-0003]. Three examples are public, with 2020 copy [published: EV-0003]:
  - "You're on fire / Continue your 109 day Spanish streak on Duolingo." needs a streak of 3 or more days.
  - "You're on day 2 of your 7-day streak wager! Now get to day 3!" needs a streak wager.
  - "Ready for your trip? Take 5 minutes to practice Italian now" needs a profile that gives travel as the motivation.
- Some templates only make sense with a streak wager, and some can only be sent on Mondays [published: EV-0006].
- **Reward.** A send counts as a success if the user completes a lesson within 2 hours [published: EV-0003]. Under random selection that rate was about 0.13, and it includes lessons the user would have done anyway [published: EV-0003]. So 0.13 is not the effect of a reminder, and the simulator must not use it as a per-user response rate [inferred from EV-0003].
- **Recency penalty.** A template's score is lowered by γ·0.5^(d/h), where d is the number of days since that template was last sent to this user. A template never sent to the user gets no penalty [published: EV-0003]. The launch A/B test used γ = 0.017 and h = 15 days. The authors chose h by assumption, and later production tests varied γ up to 3.4 without a significant change in business metrics [published: EV-0003]. The values in use today are unknown.
- **Selection.** Softmax over the eligible templates with temperature 0.0025. In the offline estimate, the top template was not chosen in about 17% of rounds [published: EV-0003]. There is one arm per template and UI language, across 25 UI languages. A new arm starts with a score of 0. Scores are recomputed by a daily batch job. A random 5% holdout was added 5 months after launch [published: EV-0003].
- **Effect.** In a 2-week A/B test against the earlier uniform-random choice: DAU +0.5%, lessons +0.4%, new-user day-1 recurring retention +2.2% and day-7 +2.0% (all p < 0.05) [published: EV-0003]. Five months after launch, bandit rounds had a 2.5% higher 2-hour reward than the holdout [published: EV-0003].
- **Data.** Duolingo released the logs behind the paper: about 200 million reminders over 34 days, 9.35 GB compressed, under CC BY-NC 4.0 [published: EV-0005]. Each row has the send time in UTC days since the start, the UI language, the eligible templates (12 anonymized codes, A to L), the user's earlier sends as (template, days before) pairs, the template sent, and the 2-hour reward. There is no user id and no copy text [published: EV-0005]. The earlier-sends column can show the gaps between consecutive reminders to one user (Q-053).
- The paper also says that "the pools of templates and other aspects of the notification system had already been optimized through years of A/B tests" [published: EV-0003]. So send-time and cadence logic exists and was tuned. It is not disclosed there.
- A search of Google Patents by assignee found four Duolingo publications, and none of their titles concern notifications [published: EV-0007]. Only titles were read.

### 1.2 When it is sent

- **The rule is 23.5 hours after the last practice.** In 2017 Duolingo's VP of Growth said that "a number of tests" had led to 23.5 hours, the rule "in place ever since". Her reason: "We assume that whenever you used our app was a good time for you to use the app that day", so it may be a good time the next day too. "We want to make it like brushing your teeth" [published: EV-0043].
- In 2024 the PM who leads the retention team gave the same number: the practice reminder goes out "23 and a half hours after you practice the day before". He said Duolingo used to let users set the reminder time, that the time of the previous day's practice proved the best indicator, and that more complex logic has been tried: "what always wins is 23 and a half hours" [published: EV-0042].
- In 2023 the CEO described "a very sophisticated AI system that basically chooses when to send the notification and also what to say". He said the best time is 24 hours after the user last used the product: someone free at 3pm yesterday is probably free at 3pm today [published: EV-0004]. Next to the two statements above, his 24 hours reads as a rounding [inferred from EV-0004, EV-0042, EV-0043].
- Duolingo's own walkthrough of December 2024 shows the iOS Reminders settings. With "Smart scheduling" on, the "Reminder time" row (5:00 PM in the screenshot) is greyed out [published: EV-0022]. That smart scheduling therefore overrides the time the user set is our reading of the greyed row [inferred from EV-0022].
- The help center says the user can turn on practice reminders and "set the time that will work best for you" [published: EV-0001]. It says nothing about automatic timing, which neither supports nor refutes H-01.
- A 2022 blog post says notifications "are sent at the perfect time" and gives no rule [published: EV-0011].

### 1.3 When it stops

- **2022.** The CEO said "we send you a notification every day", and "if you don't practice for five days, we stop sending you notifications". He quoted the last message as "Hey, these notifications don't seem to be working, and we're going to stop sending them for now." He said it was added to be nice, and that "this notification gets people to come back a lot because they feel bad" [published: EV-0020].
- **2023.** The CEO said "we actually stop sending notifications after seven days of inactivity", and quoted the notice as "Hey, these reminders don't seem to be working. We'll stop sending them for now." He added "They come back" [published: EV-0004].
- **2025.** The retention lead said "we send a series of seven notifications for each day that you don't use the app", and "at seven days, we turn off our practice reminder notifications", because by then the value of another one is "significantly lower" [published: EV-0050]. So the count leans to seven, and what stops is the practice reminder.
- The two CEO statements disagree on the day count: 5 or 7. Neither says whether the stop covers only practice reminders, whether email continues, or what restarts the reminders after "for now". Both quotes are spoken, so the live string may differ [inferred from EV-0004 and EV-0020; open in Q-051].
- Press coverage confirms that users were receiving the notice in 2022 and 2023 [published: EV-0028, EV-0029].

### 1.4 The streak saver, the widget and the other named types

- The streak saver is "a notification that alerts users with streaks if they are about to lose their streak". It is sent late at night. The former CPO calls it the first big win of the streak work [published: EV-0013]. The PM who leads the retention team gave the hour in 2024: it goes out "at 10:00 at night, if you have not extended your streak", and tells the user this is the last chance. He grants that a push at 10 PM sounds like spam, and says users see this one "by and large as a positive notification", because the streak is something they care about [published: EV-0042]. He does not say whose clock is meant.
- The iOS Reminders settings of December 2024 list these rows: Practice reminder, Smart scheduling, Reminder time, Streak Freeze Used, Streak Saver, Early Bird Reward, Night Owl Reward and Weekly progress. Each type has its own push and email switches. Weekly progress is email only, and Practice reminder has both [published: EV-0022].
- The home-screen widget shows the streak and whether it is at risk. Duo's mood changes through the day, and he gets "more and more desperate as it nears midnight" while today's lesson is not done. The iOS widget launched in July 2022 [published: EV-0010]. A promotion for it shown after a lesson was tested, and Duolingo says it keeps changing the placement and frequency of widget promotions [published: EV-0010].
- A Streak Freeze covers one missed day, and up to 2 can be equipped [published: EV-0015]. The help center says it has to be acquired before the missed day, and that a repair can be bought afterwards [published: EV-0001].

### 1.5 How many notifications

- The retention team may change the timing, templates, images, copy and localization of push notifications. It may not raise their quantity without strong justification and the CEO's approval. The stated reason is to protect the channel [published: EV-0013].
- The streak sends two notifications a day: "we send two notifications related to your core streak each day", the practice reminder and the streak saver [published: EV-0042].
- In 2024 Duolingo's VP of Product wrote that sending "a lot of push notifications" can bring quick wins in daily active users, and that Duolingo instead invests in the streak and does not "send tons of push notifications to our users every day" [published: EV-0045].
- No Duolingo source gives a total per day.

### 1.6 The asks

- **2021.** Duolingo showed an in-app screen that asks the user to turn on reminders. A version framed around building a long-term habit replaced one framed around the danger of missing a streak, and "5% more learners opted in" [published: EV-0014]. The post's image shows the two versions as "Build a long-term habit with reminders" and "Turn on streak reminders / We will notify you if you are in danger of missing your streak", each with the buttons TURN ON and NOT NOW. Those strings are in the image, where the P1 verifier read them, and not in the post's text. The source does not name the platform.
- **2022 or earlier.** German learners opted in to push less often than others. Duolingo reworded the ask from "Duolingo needs to send you notifications" to a line saying that notifications are proven to help learning success, and opt-in among German learners rose by 8%. The same change in Spanish made no significant difference [published: EV-0044]. The post names neither the platform nor the screen.
- **2024, iOS.** A primer screen comes before the system dialog. Duo says "I'll remind you to practice so it becomes a habit!" above a greyed-out mock of the iOS dialog, with an arrow pointing at Allow and a CONTINUE button [published: EV-0022]. The layout was read from the post's screenshot by the P1 verifier. The post presents the screen before the first lesson. That order is editorial, not an observed flow.
- **2021.** The screen after the first lesson was tested. "Reach a 7 day streak to start building a daily habit" brought more learners back than "This starts your streak! Keep it going tomorrow!" [published: EV-0014]. The same post says learners with a 7-day streak are 2.4 times more likely to come back the next day. That figure is a correlation.

### 1.7 The user states Duolingo itself uses

Duolingo's growth model sorts every user into one state per day [published: EV-0019, EV-0013]:

| State | Definition (EV-0019) |
|---|---|
| New | Active for the first time ever |
| Current | Active today and in the past week |
| Reactivated | Active today, and active in the past month but not in the past week |
| Resurrected | Active today, and last active more than 30 days ago |
| At-risk WAU | Inactive, during the first 7 days of inactivity |
| At-risk MAU | Inactive, for up to 22 further days (days 8 to 29) |
| Dormant | Inactive for 30 days or more |

The former CPO gives the same states with boundaries that differ by one day in places [published: EV-0013]. The simulator follows EV-0019.

- The current-user retention rate (CURR) had the largest effect on DAU in Duolingo's model [published: EV-0019, EV-0013]. On the Q3 2026 earnings call the CEO still named it the main metric. Notifications were not mentioned on that call [published: EV-0021].
- These states are the natural skeleton for the lifecycle model (D3) and for the simulator's user state [inferred from EV-0019].

### 1.8 Email

- In 2017 Duolingo wrote that "new emails and notifications help us bring users back", about users who return after 30 or more days. On the day a newsletter announced the Japanese course, resurrected users rose from 5% to 8% of DAU [published: EV-0017]. The course launch itself is a confound, so this does not show what the email did.
- The privacy policy (revised 2026-05-26) lists what Duolingo sends to an email address or phone number: learning tips, reminders to practice and progress reports; friend requests and friends' activity; messages and nudges from friends; and announcements of changes, new products, offers and research. Non-essential messages can be turned off in the app's settings [published: EV-0002].
- In 2017 Duolingo wrote that it reminds learners to keep their streak "by sending personalized email reminders" [published: EV-0057].
- **After a lapse, 2025.** The retention lead describes three time scales. In the first few weeks, a weekly "progress report type email" that compares this week with the last, chosen as a channel because an email has room and reaches a user who may have uninstalled the app. Later, campaigns at back-to-school time and New Year, and the Year in Review. And for users gone for months, a prompt to their active friends, "one of our best-performing resurrection campaigns" [published: EV-0050]. The Year in Review began as an email in December 2019 [published: EV-0058].
- **Two inbox records of new signups who did no lessons.** A 2026 archive shows a reminder email on five of the first six days and "Your last reminder from me" on day 7 [published: EV-0052]. A 2024 log of 20 days counts 24 emails, at most two a day, with a stop email on day 8, reminders again after three days, a second stop email on day 18 and reminders again after one day [published: EV-0053].
- **June 2026.** A one-time campaign, Streak Revival, let learners who had lost a long streak earn it back with three lessons, and more than 15 million did [published: EV-0059].

### 1.9 Social notifications

- A followed user "will be notified that they have a new follower", and "the app will notify you when your friend has a milestone to celebrate" [published: EV-0001]. The channel is not stated.
- The notification settings have a switch for "notifications about your leaderboard standings" [published: EV-0001]. Leaderboards end and restart on Sunday afternoon or evening in the device's timezone [published: EV-0001].
- A Friend Streak gives users "a few different chances to nudge your friends", and the friend gets notifications reminding them to do the lesson [published: EV-0012]. Learners with a Friend Streak are 22% more likely to finish their daily lesson [published: EV-0018].

### 1.10 The persona

- In 2023 the CEO said "all our notifications come from our green owl mascot", whom he called passive-aggressive and pushy [published: EV-0004].
- In 2022 he said the menacing-owl persona "has evolved, not by us", meaning the internet built it [published: EV-0020].
- A 2022 post by Duolingo's localization team calls it "Duo's playfully passive-aggressive tone". It says push copy is adapted for each language and not only translated, because the tone lands differently from one language to the next [published: EV-0044].

### 1.11 Earlier growth experiments (2017)

Duolingo's VP of Growth described these in 2017. The dates of the tests are not given [published: EV-0043].

- **The app-icon badge.** Adding the red dot to the app icon raised daily active users by 6%, with "six lines of code".
- **Goals as the reason to notify.** "'Come back to Duolingo'" is "super spammy and annoying". With a daily goal the message can be "You have a goal. Reach your goal today." or "Time to do your daily lesson."
- **Copy.** Funny, imperative, example-word and quiz versions were tested. The most personalized one won, the "Hi, it's Duo" message, and "the winning copy alone lead to a 5% increase in DAUs".

## 2. What Duolingo documents for users (Q-011)

- The English help center has no article about notification settings, email preferences or smart scheduling. It has one FAQ entry on turning off leaderboard notifications. Its other mentions are remarks inside the streak and friends articles, plus the transactional emails in the account articles: password reset, account deletion and a data-breach alert [published: EV-0001].
- The privacy policy names no messaging or CRM vendor. Its vendor lists are explicitly not exhaustive, so this says little about the delivery stack [published: EV-0002].
- The Google Play listing does not mention notifications or widgets. Its data-safety section lists email address and optional phone number as collected for developer communications and for advertising or marketing. The web listing shows no permissions list [published: EV-0008].
- The App Store listing does not mention notifications, widgets or Live Activities [published: EV-0009].

**Answer to Q-011.** The official pages name few controls: a practice-reminder switch with a time, and a leaderboard switch. The one fuller list is a screenshot in Duolingo's own blog (section 1.4). The official pages do not give the default reminder time, the declared Android permissions or the full list of switches. Those have to come from the web settings (P2) and from the app (P3).

## 3. Third-party observations (Q-012)

Each item here is a hypothesis.

- **A third-party onboarding capture, probably iOS and probably from about November 2026,** shows this order: tracking-permission warm-up and prompt, goal questions, paywall and trial purchase, notification warm-up, a widget promotion, starting-point selection, the first lesson, the first streak screen, and a streak goal [published: EV-0023]. The site names no platform, version or date. iOS is inferred from the tracking prompt, and the date from an achievement screen in the capture. The site does not show the system notification dialog as a step of its own, so the capture does not prove that the real dialog follows the warm-up. The recorder bought a trial, so the path of a user who declines the paywall is not shown.
- **An unsourced industry article** claims two internal slot types: "routine" pushes in the user's habit window, and "save" pushes when a loss is close, for example "Your 36 day streak ends in 10 minutes. One lesson saves it." It also claims "two pushes a day max" [published: EV-0024]. Its own illustration shows four pushes in one day. A second article repeats the same claims and is not independent [published: EV-0025]. Two of the claims now have first-hand support: the streak sends two notifications a day, a reminder and a late save, and Duolingo did move away from a reminder time picked by the user [published: EV-0042]. The settings still show a reminder time under a smart-scheduling switch [published: EV-0022], so the picked time was demoted and not removed [inferred from EV-0042, EV-0022].
- **A vendor's gallery** shows a push "Hi <name>! Got 5 minutes? Time for a tiny French lesson." labelled one hour after onboarding [published: EV-0026].
- **An unofficial API client** (last commit 2021) names a versioned users endpoint and fields such as `xpGoal` and `streakData`. It documents no notification, push-token or reminder endpoint [published: EV-0030]. It is a naming prior for P2 and nothing more.
- A 2022 commentary on the KDD paper agrees with the paper [published: EV-0027].

**No public, dated log of Duolingo's pushes by days since the last lesson was found.** The simulation track (P5) has to build that sequence itself.

## 4. Hypotheses

Status after P1. "Supported" means a public source says so. It does not mean confirmed.

| Id | Hypothesis | Status after P1 | Tested by |
|---|---|---|---|
| H-01 | Practice reminders follow the user's usual practice time. A user-picked time is only the fallback. | Supported for 2017 to 2024: 23.5 hours after the last practice, and smart scheduling overrides the set time [EV-0042, EV-0043, EV-0004, EV-0022]. A new web user starts with smart scheduling on and the time at 17:00 [EV-0047]. | P3: the settings fields and any local scheduling code (Q-033). P5: gaps between sends in the public data (Q-053, done). |
| H-02 | A bandit selects the reminder copy and penalizes recently used templates. | Supported for 2020, in detail [EV-0003, EV-0006]. In 2026 the words still come from the server, and each of the two pushes we received carried the id of its template [observed: EV-0126]; that shows a choice among templates, not who or what chooses. | P3: is the title and body in the push payload, or picked on the device (Q-032)? P3: the template pool in resources (Q-035). |
| H-03 | After N ignored days the reminders stop, with a final "we'll stop sending these" notice. | Supported. N is 5 (2022) or 7 (2023, 2025) [EV-0020, EV-0004, EV-0050]. What stops is the practice reminder [EV-0050]. What restarts it is unknown. | P3: the notice string in resources (Q-035). P5: the clock run shows whether the client enforces it (Q-050). Q-055: real sends. |
| H-04 | Streak-at-risk messages ramp up late in the local day. | Supported: the streak saver goes out at 10 at night [EV-0042, EV-0013], and the widget grows more desperate toward midnight [EV-0010]. | P3: scheduling code (Q-033). P4 and P5: clock runs (Q-042, Q-050). |
| H-05 | A custom primer comes before the OS permission dialog, placed after the first lesson. | Split. A primer is supported on iOS [EV-0022, EV-0023]. On placement, one capture (probably iOS, trial-purchase path) shows it before the first lesson, and Duolingo's own post presents it there in editorial order. A second, later ask is not ruled out [EV-0014]. On Android, two walks of the sign-up met the primer before the first lesson, about two minutes in, and the walk that said no met a second ask right after the first lesson [EV-0112, EV-0116]. So on Android both placements exist: the primer first, and a later ask for those who said no. | Q-040, second slice: a no on Android's own dialog. |
| H-06 | Most pushes come from the server. Some may be scheduled on the device as a backup. | Supported in the Android code, 2026-12-01. Every push type is server-sent. Around the pushes, the phone adds a one-hour re-send (probably for 15 types), a 23:50 last call, a streak alarm the user sets, and a practice reminder of its own behind flags [EV-0078, EV-0080, EV-0110]. The 2020 paper describes a server-side service [EV-0003]. On a device, once: the two practice pushes one install received came from the server, which also sent each five more times while the phone was offline; the phone added nothing of its own, on an install that is control for the phone's re-send [observed: EV-0119, EV-0126]. | P3 (Q-032, Q-033). P5: whatever fires offline is local (Q-050). |
| H-07 | Email is a separate re-engagement channel, more important for lapsed users. | Supported: a weekly progress email keeps going after the lapse [EV-0050], and reminder emails run through a new signup's first week [EV-0052, EV-0053]. Earlier hints: [EV-0017, EV-0002, EV-0022]. | P2: email preference fields (Q-021). P5 (Q-052, Q-055). |
| H-08 | Social notifications are event-driven, unlike the time-driven reminders. | Consistent with the help center and the Friend Streak posts [EV-0001, EV-0012]. | P3: payload types (Q-032). |
| H-09 | The practice reminder is a three-stage pipeline: decide to send, build the eligible template set, then pick a template. | Inferred from the paper's architecture [EV-0003]. | P3 (Q-032). P7 (Q-071). |
| H-10 | Notification volume is governed. Raising it needs sign-off, so the count per user per day is small and stable. | The governance rule is published [EV-0013], and so is a stated self-limit [EV-0045]. The streak sends two a day [EV-0042]. A total per day is not public. | Q-055: count real sends. P3: any client-side cap. |
| H-11 | The stop notice is kept because its guilt effect brings users back. | Inferred. The CEO reports the effect and says the notice was added as a courtesy [EV-0020, EV-0004]. | Not testable from outside. It stays `inferred` in D7. |
| H-12 | Right after the first lesson, the app sets a 7-day streak goal as a commitment. | Supported for 2021 and by one 2026 iOS capture [EV-0014, EV-0023]. In 2024 the retention PM said that renaming the goal screen's button from Continue to "Commit to my goal" was "a massive win" [EV-0042]. On Android, two walks met it right after the first lesson: a choice of 7, 14, 30 or 50 days, the button "COMMIT TO MY GOAL", and no way to skip [EV-0112, EV-0116]. | Supported on Android in two walks. |
| H-13 | Notification eligibility follows Duolingo's growth-model states: daily reminders through at-risk WAU until the stop, then email for at-risk MAU and dormant users. | Inferred from the state definitions and the stop rule [EV-0019, EV-0004, EV-0017]. | P5 (Q-051, Q-052). |
| H-14 | An equipped streak freeze changes streak-at-risk messaging, and a "streak freeze used" message follows a covered miss. | The settings row exists on iOS [EV-0022]. In the 6.106.7 code, streak_freeze_used is a push type with its own settings row, and the day after a frozen day gets a frozen icon before 21:00 [confirmed: EV-0069, EV-0103, EV-0111]. Whether a freeze the user holds keeps the streak saver back is not shown; the simulator sends it (Q-057). One real evening speaks against the first half: a new user with a streak of 1 and two freezes got a streak saver at 22:28 on the first evening without a lesson, and its payload names the two freezes [observed: EV-0131]. So a held freeze did not keep the streak saver back that evening; whether it changes its words or its hour is not known. Two more evenings of the same install: the streak saver came with one freeze held and with none, and its words did change with the count ("Don't use your last Streak Freeze", then "0 Streak Freezes left") [observed: EV-0134]. The second half was not seen: after two covered misses no push of that type reached the phone, though one with a lifetime shorter than the three days the phone was off could have expired [observed: EV-0134]. | The saver: the clock run (Q-050) for the phone's side, real sends (Q-055) for the server's. |
| H-15 | A widget promotion directly follows the notification ask, and the widget then acts as a standing reminder that escalates toward midnight. | One iOS capture and one blog post [EV-0023, EV-0010]. On Android, two walks met the widget ask as the screen right after the notification primer, after a no as after a yes [EV-0112, EV-0116]. The escalation toward midnight was not seen. | The first half is supported on Android in two walks; the escalation waits for the clock run (Q-050). |
| H-16 | The first practice push arrives within hours of onboarding. | One vendor gallery item [EV-0026]. | Q-055: real sends to a fresh install. P5: offline, it shows whether the client schedules it. |
| H-17 | Practice reminders are kept to the daytime, with 17:00 as the default time, and the late evening is left to the streak saver. | Added after P1 from Duolingo's 2020 data: 16 to 22% of reminders fall in the 17:00 local hour and about a tenth after 18:00 [EV-0033]. The 2024 settings show a reminder time of 5:00 PM [EV-0022]. The default is confirmed: a new web user's reminder time is 17:00 [EV-0047]. Whether reminders are kept to the daytime is still open. One real day fits it in outline: a practice push at 03:07, the hour of the lesson the day before; a second practice push at 16:52 US Eastern, the Mac's zone (the phone was off), 7 minutes before the stored 17:00; and the streak saver at 22:28 [observed: EV-0126, EV-0131]. The 16:52 push was also 21:52 in the zone the user record then held, so whether a practice push can go out late in the evening is still open (Q-055). | P3: scheduling code (Q-033). Q-055: the hour of real sends. |
| H-18 | The red dot on the app icon is a retention lever of its own, outside the stream of pushes. | Supported for 2017: adding it raised daily active users by 6% [EV-0043]. Whether and how it is used today is unknown. | P3: badge and channel code (Q-031, Q-032). |
| H-19 | The Android app changes its icon and label with the streak: at 12:00, 18:00, 21:00 and midnight on a day without a lesson, and after 1, 3 and 7 inactive days. | Supported in the 6.106.7 code, with corrections (Q-039). The hours are the times at which the app re-checks the icon of a streak not yet extended that day: 12:00, 18:00, 21:00, and between 00:00 and 00:59. In the release build the timing is inexact. Each check moves the icon to the next numbered set; that each set looks more alarmed is our reading [EV-0102, EV-0103, EV-0109, EV-0110]. The 1-, 3- and 7-day timers exist, but they belong to the zero-streak icons and run from onboarding or from the last inactive icon, not from the last lesson [EV-0102, EV-0104, EV-0109]. The claim comes from a third-party reading of 6.106.5 [EV-0051]. Seen on a device for two steps of one evening: the 18:00 icon was on at 19:26, and the 21:00 check ran at 21:09 and set a streak-saver icon with an alarm clock in its name; the two pictures do look more alarmed in turn [observed: EV-0124, EV-0130]. | Answered from code (Q-039); two steps seen on the real clock. The clock run (Q-050) for the rest: 12:00, midnight, a lost streak. |
| H-20 | A reminder that sits unopened for an hour is posted again if the user has still not practiced. | Partly supported in the 6.106.7 code. The phone queues a follow-up for each displayed push [EV-0079]. Read as raw instructions, in jadx's fallback mode (Q-045): the phone sets the one-hour copy itself for every type when the payload leaves the re-send to it, or for 15 types once the account is over 14 days old under the experiment notif_android_targeted_local_resend; when the payload says `resend_driver: backend` it cancels its own [EV-0156]. Copies are skipped when the original is no longer showing, when the count of freezes changed, and targeted ones when the streak was extended [EV-0155]. "If the user has still not practiced" holds only for the targeted copies. First claimed in [EV-0051]. Seen on a device, once, and from the server: one hour after the phone had confirmed a practice reminder, the server sent a silent push, and the phone took the showing reminder down and posted it again with an alert; for the reminder that was no longer showing it posted nothing [observed: EV-0129]. That install's phone-side arm is control and its backend arm is on [observed: EV-0119]. | P3 (Q-032, Q-033). Real sends (Q-055) for the server's copy; the clock run (Q-050) only for the phone's. |
| H-21 | In an experiment, a second streak saver goes out at 23:50 when the first came before 23:00. | Supported in the 6.106.7 code, with a correction. The 23:50 copy is set under the experiment notif_remove_and_resend_streak_saver_window_android_v2 [EV-0078, EV-0080]. Read as raw instructions (jadx's fallback mode), it is the phone's one-hour copy that triggers it, and the bound of 23:00 applies to that copy, not to the first push: a streak saver at 22:00 or later gets no 23:50 copy [EV-0155]. First claimed in [EV-0051]. | P3 (Q-033, Q-036). |
| H-22 | After notifications are turned off, the app asks to turn them back on up to 8 or 12 times, every 2 days, then every 7, then every 14, with four loss-framed reasons in turn. | Supported in the 6.106.7 code, with corrections (Q-034). The cadence is exact, but it applies only in two arms of the experiment notif_android_contextual_se_opt_in_v2, and only at the end of a lesson [EV-0094, EV-0095]. In the gates we read, any user whose notifications are off qualifies, whether or not they once turned them off [EV-0094]; the app does report an app-wide block to Duolingo [EV-0110]. A friend-streak exception allows a 9th or 13th ask [EV-0109]. By headline, two of the four reasons are framed as a loss or a warning, one as a habit and one as status, and the mock pushes lean to loss [EV-0096, EV-0110]. Their turn-on button opens the system's notification settings [EV-0109]. First claimed in [EV-0051]. | Which arm a device gets is decided by the server (Q-044). |
| H-23 | The client keeps a predicted probability that the user returns, and the user's 2-hour response rate to notifications. | Supported in the 6.106.7 code, with a correction (Q-036, Q-037). Both values are computed on Duolingo's servers for each user. The app fetches them from a features endpoint [EV-0106, EV-0107]. A response rate of 0.3 or less puts practice pushes on a channel that vibrates, on phones that support haptics [EV-0106, EV-0109, EV-0110]. The return probability, or a predicted 7-day lift, feeds the decision on a free streak freeze at app open in a five-arm experiment; read as smali, the probability arms give it at 0.5 or less, to the users least likely to return [EV-0108, EV-0109, EV-0110, EV-0152]. First claimed in [EV-0051]. | What the server does with the same values stays a black box. |
| H-24 | Reminder emails stop with their own notice after about a week, and come back after a pause that gets shorter each time. | Two third-party inbox records agree on the stop. The return is in one of them [EV-0052, EV-0053]. | A test inbox (Q-055). |
| H-25 | After the push reminders stop, the outreach moves to a weekly email, then to campaigns tied to the seasons of the year (back to school, New Year, the year in review), then to the user's friends. | Stated by the retention lead in 2025 [EV-0050]. One anecdote of the friend prompt [EV-0060]. | P3: payload types (Q-032). Real sends (Q-055). |

## 5. Rules the simulator can start from

These are the first entries for `findings/sim/rules.yaml` (Q-051, Q-054). Each parameter that the sources leave open stays a parameter.

| Rule | Starting form | Label | Evidence |
|---|---|---|---|
| User state | One of Duolingo's seven states per day (section 1.7) | published | EV-0019, EV-0013 |
| Practice reminder: send | One per day while the user has not practiced | published (2022) | EV-0020 |
| Practice reminder: time | Last session + 23.5 h with smart scheduling on; the set time with it off | published (2017, 2024) | EV-0042, EV-0043, EV-0022 |
| Practice reminder: copy | Eligible templates → softmax with a recency penalty (γ, h and τ as parameters) | published (2020) | EV-0003 |
| Stop | After `stop_after_days` (5 to 7) without practice, send the stop notice and then no more practice reminders | published (2022, 2023); the day count is a parameter | EV-0020, EV-0004 |
| Streak saver | Streak > 0, no lesson today, at 22:00 | published (2023, 2024) | EV-0013, EV-0042 |
| Daily cap | A parameter, unknown. Third-party claim: 2 | inferred | EV-0013, EV-0024 |

## 6. Seeds checked

The seed numbers are those of `docs/06-prior-art-seeds.md`.

| Seed | Result |
|---|---|
| 1. KDD 2020 paper | Read in full, and the dataset located [EV-0003, EV-0005] |
| 2. Duolingo blog | Eleven posts read [EV-0006, EV-0010, EV-0011, EV-0012, EV-0014 to EV-0019, EV-0022] |
| 3. Lenny's Newsletter growth post | Read [EV-0013] |
| 4. CEO interviews and talks | TED 2023 and a 2022 interview read [EV-0004, EV-0020] |
| 5. Shareholder letters and earnings calls | The Q3 2026 call was read and does not mention notifications [EV-0021]. The shareholder letters were not opened. |
| 6. Patents | No notification patent found by assignee search; titles only [EV-0007] |
| 7. Help center | Read [EV-0001] |
| 8. Privacy policy | Read [EV-0002] |
| 9. Store listings | Read [EV-0008, EV-0009] |
| 10. UX teardowns | One onboarding capture and one vendor gallery [EV-0023, EV-0026]. Nothing found on growth.design, Appcues, GoodUX, Mobbin, Page Flows or UserOnboard. |
| 11. Press on the stop notice | Two items [EV-0028, EV-0029] |
| 12. Unofficial API projects | One, stale [EV-0030] |

## 7. Leads not verified

These could not be opened, or were seen only in search results. None of them is used above.

- A day-by-day log of the emails sent to a new account neglected for 20 days (uxdesign.cc). It is paywalled and was not read. It would bear directly on Q-052.
- The official transcript and the audio of the podcast behind EV-0042. The text used here comes from a third-party transcript.
- The shareholder letters of 2021 to 2026.
- A third-party claim that re-engagement emails follow a day 1, 3, 7, 14 schedule. It comes from search snippets only.
- The Duolingo Handbook, and the blog post "Improving Duolingo, one experiment at a time".
- A Medium post whose search snippet speaks of 127 push notifications logged with timestamps. The page refused the fetch, and it was not read.
- Two day-by-day email logs on uxdesign.cc, both paywalled. EV-0053 summarizes the 2022 one at second hand.
- The shareholder letter for the second quarter of 2026, and an SEC filing said to mention emails and pushes with progress reports. Both refused the fetch.
- The Mashable original behind EV-0029, and several Medium posts that returned errors.
- A full-text patent search by inventor name.
