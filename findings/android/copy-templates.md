# Android: the words of the notifications and the asks (D5, Q-035)

Version 1, written 2026-12-01 and corrected at the P3 gate, where three skeptics judged 25 of its claims (EV-0110). Build 6.106.7 (2508), English strings. Everything here was read in the code and in the app's strings table (6,746 English strings), except the part "Three pushes as received", added on 2026-12-03: the words of three real pushes on one install.

## In short

- **The server writes the pushes.** Every visible push type reads its title and body from the server's payload. The app adds only a fallback title for practice and resurrection pushes, and a few buttons [confirmed: EV-0067, EV-0084, EV-0109, EV-0110]. The strings table has no pool of reminder lines and no "we'll stop sending these" notice [inferred from EV-0084: absent from the whole table].
- **What the app holds** is the words of the asks, the streak alarm, a few buttons and one fallback title [confirmed: EV-0083 to EV-0086, EV-0096, EV-0101, EV-0109].
- **So the words of the pushes are chosen on Duolingo's side.** That fits a server-side choice among templates (H-02), and the payload's `notification_template` key points the same way. It does not show whether a bandit picks the words or people write campaigns [inferred from EV-0067, EV-0084]. Three received pushes now show what the server sent to one install ("Three pushes as received", below). Public examples are in `findings/prior-art.md`.
- **Strings can be replaced at run time.** The app downloads "LiveStrings" for its locale from Duolingo's localization server, and keeps a map from its string resources to numeric ids [confirmed: EV-0110]. So the words of the asks below, and the fallback title, may differ from the shipped text [inferred from EV-0110]. The one bundled file of string experiments holds two, and neither is about notifications [confirmed: EV-0109, EV-0110].

## By push type: where the words come from

The 65 push types are listed in `README.md` [confirmed: EV-0069].

| Push types | From the server | Added by the app |
|---|---|---|
| `practice`, `resurrection` | title, body | "Practice Time" as the title when the payload's title is empty; a "Remind me later" button, except for the pop-quiz and live-prize variants |
| `streak_saver` | title, body | a "Save Streak" button that opens the app. On eligible Xiaomi HyperOS phones, a streak saver that carries a timer gets "Streak at risk" as its always-on-display title; the island's own title comes from the payload |
| `follow` | title, body | a "Follow back" button, when the follower is known, not yet followed back, and the push opens a profile |
| `contact` | title, body | a "Follow" button, when the push names a contact |
| any type whose payload has a "remind" action | title, body, usually the button's label | "Remind me later" when the payload gives no label |
| the other types | title, body, buttons | nothing, in the code that posts pushes |

Sources: [confirmed: EV-0067, EV-0080, EV-0085, EV-0109, EV-0110].
- `follow`, `contact` and `streak_saver` ignore the buttons in the payload [confirmed: EV-0110].
- The type check around the practice and resurrection button decompiled badly, so which types get it rests on the skeptics' reading (EV-0110).

**Re-sends.** The one-hour and 23:50 re-sends store the push's payload, so they probably repeat its words. Read as raw instructions (jadx's fallback mode), the worker re-posts the stored payload with one mark added, that it was re-sent locally [confirmed: EV-0155]; the body of the posting step itself was not read, so that the words stay the same is our reading [inferred from EV-0067, EV-0078, EV-0155]. "Remind me later" leads to a third re-post. It is a reduced copy, with the title, body and pictures but no buttons or timer [confirmed: EV-0110].

## Three pushes as received

One install, one evening (2026-12-03): two pushes of type `practice` and one of type `streak_saver`, to a new trial user learning Spanish from English, one day after its one lesson [observed: EV-0123, EV-0126, EV-0127, EV-0131]. The anatomy of the push is in `README.md` ("A received push, end to end").

| | Title | Body | Flag in the payload |
|---|---|---|---|
| The first reminder, 24 hours after the lesson | Don’t skip a day 😏 | Let’s get practicing in Spanish today! | none |
| A second reminder the same day | Ready to practice? | Dive into your Spanish lesson now! | `is_churn_prevention_extra` |
| The streak saver, at 22:28 | Your streak is in danger! | Complete a lesson now to keep your 1 day streak alive | `client_hint: streak_saver_live`, and a `timer` |

- **The server wrote all three.** Title and body came in the payload, as the code reading said they would [observed: EV-0126, EV-0131]. Each push also carried its own `notification_template` id [observed: EV-0126, EV-0131]. So the server names the template it chose, which fits a choice among templates (H-02); it still does not show who or what chooses [inferred from EV-0126].
- **The course is filled in.** Both bodies name the language the user is learning [observed: EV-0126].
- **The server also sends the look.** The words come again inside two layouts, one collapsed and one expanded, for Android 12 and later. For the two reminders they set the text to Duolingo's green in light and dark mode, the title in bold, and a picture at the end of the row: a file named `wave-duo.png`, which on screen is a waving Duo [observed: EV-0126].
- **The button is the app's.** The shown notification had one button, "Remind me later", and the payload had no `actions` key [observed: EV-0126]. That fits the code, where the reminder button's label is a string of the app [confirmed: EV-0067, EV-0080].
- **The flagged one was the milder one.** The push flagged as churn prevention asks a question and invites; the plain first reminder is the one that says "Don’t skip a day" [observed: EV-0126]. Two pushes are too few to call that a pattern.
- **The streak saver changes the color and adds a clock.** Its layouts set the text red where the reminders' are green. Its picture is a Duo walking on fire. A timer counts down to midnight over the words "Do a lesson!", and the button reads "Save Streak" [observed: EV-0131]. Its words name the loss and the number: the streak is "in danger", and a lesson keeps the "1 day streak alive" [observed: EV-0131]. This was a streak of one day; what a longer streak gets was not seen.

## Notifications the app writes itself

- **The local practice reminder** (the `PRACTICE_ALARM` action). Its words: "Practice Time" / "Learning a language requires a little practice every day. Practice your {language} on Duolingo." [confirmed: EV-0085].
  - It is posted only within 6 days of the latest XP, and only on a day without XP yet. Then it sets itself again for 24 hours later. Past 6 days it clears itself and stops [confirmed: EV-0085, EV-0109, EV-0110].
  - Flags gate it, and whether it runs for ordinary users is open (Q-050) [confirmed: EV-0080, EV-0109].
  - Its 6-day window is close to two published numbers about the server: the stop after 7 days (5 in 2022), and the runs of six daily reminders in the 2020 data. The window counts from the latest XP, and the server's starting point is not known. Whether the two are coordinated is unknown [inferred from EV-0085, EV-0004, EV-0020, EV-0050, EV-0033].
- **The streak alarm.** "Do my Duolingo", after an emoji that the decoded text lost, with the buttons "Save Duolingo Streak" and "Close". Its screen says "slide to stop" [confirmed: EV-0100, EV-0109]. Its system channel is "Streak Alarm": "Rings when your streak is about to expire." [confirmed: EV-0074]. Despite "Rings", the channel has no sound. It vibrates [confirmed: EV-0110].

## The words of the asks

- **Onboarding primer** [confirmed: EV-0083, EV-0109, EV-0110]:
  - "I'll remind you to practice so it becomes a habit!" (Duo)
  - "Allow Duolingo to send you notifications?" with "Allow" and "Don't allow" (an imitation of the system dialog)
  - "Remind me to practice" (the main button), or "MAYBE LATER"
  - The strings also hold an iOS-style version of the card: "“Duolingo” Would Like to Send You Notifications". Which version shows on which phone was not traced.
- **End of a lesson, the control arm** of `notif_android_contextual_se_opt_in_v2`. "Turn on reminders for when your streak is in danger!" [confirmed: EV-0083, EV-0109].
- **End of a lesson, the four hooks** of the other arms [confirmed: EV-0086, EV-0096, EV-0110]:

  | Hook | Headline | Mock push on the screen |
  |---|---|---|
  | Friend streak | "Don't miss Friend Streak Reminders from {name}!" | "Friend Streaks" / "I'm carrying this streak, {name}" |
  | Streak freeze | "Let Duo warn you when you're out of Streak Freezes!" | "Zero freezes left!" / "Come back today to protect your streak…" |
  | Streak extended | "Build a stronger habit with practice reminders" | "Hey, it's Duo!" / "I'm ready to practice {course}. How about you?" |
  | Leaderboard | "Get reminders to stay on top of your leaderboard!" | "You fell to #5!" / "Practice now to catch up in the {league}." |

  The buttons differ between two readings: "Turn on notifications" and "NOT NOW" on the hook screens, and "Turn On" and "NOT NOW" on the pager that shows them. Which pair a user sees was not resolved. The "#5" is fixed text [confirmed: EV-0086, EV-0096, EV-0109, EV-0110].
- **Home screen.** The banner says "You're missing out on Duo's reminders!", and the bottom sheet says "We'll send you reminders so you don't forget to practice." [confirmed: EV-0109].
- **The widget instead.** "Don't like notifications? Try our widget instead!" [confirmed: EV-0086]. The widget's description in the launcher's picker reads "Never lose your streak again with Duo on your phone's home screen!" [confirmed: EV-0084, EV-0109].
- **The streak alarm's promotion** [confirmed: EV-0101, EV-0110]. An intro slide, then up to four steps. A permission step is left out when it is not needed: exact alarms below Android 12 or already allowed, full-screen alerts below Android 14 or already allowed.
  - "Set a Streak Alarm in case you forget to practice!"
  - "First, pick a time for your Streak Alarm."
  - "Next, allow alarms and reminders."
  - "Final step! Allow full screen alerts."
  - "Your Streak Alarm is all set!"

## The names users see for the categories

- **System channels.** From the app's list of channels [confirmed: EV-0110]:
  - "General", which the chess channel also uses
  - "Practice Reminder", "Streak Saver" and "Resurrection", each with two channels that differ in sound
  - "Friend Leaderboard", "Followers", "Leaderboards", "News + promotions" and "Download"

  "Streak Alarm" is the alarm's own channel [confirmed: EV-0074]. The strings table also has "Following", which no channel uses [confirmed: EV-0110]. A channel appears in the system settings only once it is first used (`README.md`).
- **In-app notification settings** [confirmed: EV-0109, EV-0110]. There are rows for:
  - the practice reminder and its time, smart scheduling, the SMS reminder, the streak saver, the streak alarm and its time
  - a streak freeze used, energy recharged, early bird, night owl, the weekly progress, the league status
  - friend streaks and friend streak invites, friends quests, the family plan, a new follower, friend activity
  - news and promotions, product updates, research, classroom assignments, and the calendar

  There is also a section "Friend nudges", subtitled "Reminders from friends". Some rows are conditional: the streak alarm's rows need exact alarms, and the SMS and family-plan rows probably depend on the account [inferred from EV-0109, EV-0110].

## Tone

- **Pushes.** Their words are not in the app, so the code says nothing about their tone. The public examples are in `findings/prior-art.md`.
- **The asks, by headline.** The coding is ours. Of the 10 asks:
  - 4 are framed as a loss or a warning: "in danger", "Don't miss", "warn you when you're out", "You're missing out".
  - 4 are framed as help or habit: the primer, "Build a stronger habit", the bottom sheet, and the alarm's "in case you forget".
  - 1 is about status: "stay on top of your leaderboard".
  - 1 offers the widget instead.

  The mock pushes inside the hook screens lean to loss: "Zero freezes left!", "You fell to #5!" [inferred from EV-0083, EV-0086, EV-0096, EV-0101, EV-0109].
- **The alarm.** Its title is in the user's own voice, like a to-do or an alarm the user set: "Do my Duolingo". The button is a plain imperative: "Save Duolingo Streak" [inferred from EV-0100, EV-0110].
- **The app's name on the home screen.** This is a launcher label, not a notification. From 21:00, while the streak is unsaved, it gets one of ⁉️ 👀 ❓ 🚨 ‼️ ⏰ ⏳, on Google phones and on Samsung phones past a version check. Other states use other marks, among them 💔 and frozen ones (🧊 🥶 ❄️). There are 22 labels in all [confirmed: EV-0103, EV-0110].
- **Not notification copy.** Loading screens pair streak lengths with odds: 14, 21, 30 and 50 days with "5x", "6x", "7x" and "9x more likely to complete their course". Each line shows only to users below that length, and the same figures appear on the streak-milestone screens [confirmed: EV-0084, EV-0109, EV-0110].

## Limits

- One build, English only. Downloaded LiveStrings may change any of the words of the asks.
- The server's words are known for three pushes to one install (EV-0126, EV-0131). What it sends on later days, to other users and for other types stays unknown (Q-055).
- The emoji before "Do my Duolingo" was lost when the table was decoded.
