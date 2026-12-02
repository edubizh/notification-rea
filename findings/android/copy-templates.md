# Android: the words of the notifications and the asks (D5, Q-035)

Version 1, written 2026-12-01. Build 6.106.7 (2508), English strings. Everything here was read in the code and in the app's strings table (6,746 English strings). None of it has been seen on a device.

## In short

- **The server writes the pushes.** The app holds almost none of the words of its pushes: every push takes its title and body from the server's payload [confirmed: EV-0067, EV-0084]. The strings table has no pool of reminder lines and no "we'll stop sending these" notice [inferred from EV-0084: absent from the whole table].
- **What the app holds** is the words of the asks, the streak alarm, a few buttons and one fallback title [confirmed: EV-0083 to EV-0086, EV-0096, EV-0101, EV-0109].
- **So the copy that varies is chosen on Duolingo's side.** That covers the jokes, the guilt and the streak counts in the public examples. It fits a server-side choice among templates (H-02) [inferred from EV-0084]. A received push (Q-055) would show what the server actually sends.
- **Strings can be swapped at run time.** A map from resource ids to numeric ids makes that possible. The one override file in the APK holds only two entries [confirmed: EV-0109].

## By push type: where the words come from

The 65 push types are listed in `README.md` [confirmed: EV-0069].

| Push types | From the server | Added by the app |
|---|---|---|
| `practice`, `resurrection` | title, body | "Practice Time" as the title when the payload's title is empty |
| `streak_saver` | title, body | a "Save Streak" button that opens the app; on Xiaomi phones, "Streak at risk" as the title on the lock-screen island |
| `follow` | title, body | a "Follow back" button |
| `contact` | title, body | a "Follow" button |
| any type whose payload has a "remind" action | title, body, usually the button's label | "Remind me later" when the payload gives no label |
| the other 60 types | title, body, buttons | nothing |

Sources: [confirmed: EV-0067, EV-0080, EV-0085, EV-0109]. The one-hour and 23:50 re-sends post the same push again, with its words [confirmed: EV-0078, EV-0080].

## Notifications the app writes itself

- **The local practice reminder** (the `PRACTICE_ALARM` action). Its words: "Practice Time" / "Learning a language requires a little practice every day. Practice your {language} on Duolingo." [confirmed: EV-0085].
  - It is posted only within 6 days of the latest XP, and only on a day without XP yet. Then it sets itself again for 24 hours later. Past 6 days it clears itself and stops [confirmed: EV-0085, EV-0109].
  - Flags gate it, and whether it runs for ordinary users is open (Q-050) [confirmed: EV-0080, EV-0109].
  - A stop on the phone after 6 days mirrors the server's stop after 7 (`findings/flows/decision-logic.md`) [inferred from EV-0085].
- **The streak alarm.** "Do my Duolingo", after an emoji that the decoded text lost, with the buttons "Save Duolingo Streak" and "Close". Its screen says "slide to stop" [confirmed: EV-0100, EV-0109]. Its system channel is "Streak Alarm": "Rings when your streak is about to expire." [confirmed: EV-0074].

## The words of the asks

- **Onboarding primer** [confirmed: EV-0083]:
  - "I'll remind you to practice so it becomes a habit!" (Duo)
  - "Allow Duolingo to send you notifications?" with "Allow" and "Don't allow" (an imitation of the system dialog)
  - "Remind me to practice" (the main button), or "MAYBE LATER"
- **End of a lesson, control arm.** "Turn on reminders for when your streak is in danger!" [confirmed: EV-0083].
- **End of a lesson, the four hooks** [confirmed: EV-0086, EV-0096]:

  | Hook | Headline | Mock push on the screen |
  |---|---|---|
  | Friend streak | "Don't miss Friend Streak Reminders from {name}!" | Friend Streaks |
  | Streak freeze | "Let Duo warn you when you're out of Streak Freezes!" | "Zero freezes left!" / "Come back today to protect your streak…" |
  | Streak extended | "Build a stronger habit with practice reminders" | "Hey, it's Duo!" / "I'm ready to practice {course}. How about you?" |
  | Leaderboard | "Get reminders to stay on top of your leaderboard!" | "You fell to #5!" / "Practice now to catch up in the {league}." |

  The buttons are "Turn On" and "Not now". The "#5" is fixed text [confirmed: EV-0096, EV-0109].
- **Home screen.** The banner says "You're missing out on Duo's reminders!", and the bottom sheet says "We'll send you reminders so you don't forget to practice." [confirmed: EV-0109].
- **The widget instead.** "Don't like notifications? Try our widget instead!" [confirmed: EV-0086]. The widget's description in the launcher's picker reads "Never lose your streak again with Duo on your phone's home screen!" [confirmed: EV-0084, EV-0109].
- **The streak alarm's promotion** [confirmed: EV-0101]:
  - "Set a Streak Alarm in case you forget to practice!"
  - "First, pick a time for your Streak Alarm."
  - "Next, allow alarms and reminders."
  - "Final step! Allow full screen alerts."
  - "Your Streak Alarm is all set!"

## The names users see for the categories

- **System channels.** "General", "Practice Reminder", "Streak Saver", "Resurrection", "Friend Leaderboard", "Followers" and "Following" [confirmed: EV-0084], and "Streak Alarm" [confirmed: EV-0074].
- **In-app notification settings** [confirmed: EV-0109]. There are rows for:
  - the practice reminder and its time, the SMS reminder, the streak saver, the streak alarm and its time
  - a streak freeze used, energy recharged, early bird, night owl, the weekly progress, the league status
  - friend streaks, friends quests, the family plan, a new follower, friend activity
  - news and promotions, product updates, research, and the calendar

  There is also a section "Friend nudges", subtitled "Reminders from friends".

## Tone

- **Pushes.** Their words are not in the app, so the code says nothing about their tone. The public examples are in `findings/prior-art.md`.
- **The asks.** Mostly a loss or a warning: "in danger", "Don't miss", "warn you when you're out", "You fell to #5!", "You're missing out". One is framed as a habit ("Build a stronger habit"), and the primer and the bottom sheet as help ("so it becomes a habit", "so you don't forget") [inferred from EV-0083, EV-0096, EV-0109].
- **The alarm.** An order in the first person: "Do my Duolingo", "Save Duolingo Streak" [inferred from EV-0100].
- **The icon's name.** Only urgency marks: ⁉️ 🚨 ‼️ ⏰ ⏳, plus 👀 and ❓ [confirmed: EV-0103].
- **Not notification copy.** Loading screens pair streak lengths with odds: 14, 21, 30 and 50 days with "5x", "6x", "7x" and "9x more likely to complete their course" [confirmed: EV-0084, EV-0109].

## Limits

- One build, English only.
- The server's words stay unknown until a push is received (Q-055).
- The emoji before "Do my Duolingo" was lost when the table was decoded.
