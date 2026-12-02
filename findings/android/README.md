# Android: notification engineering (D5)

Questions: Q-030 to Q-039 and Q-040 to Q-043. Version 1, written 2026-12-01.

This version covers the whole static sweep of the code:
- batch 1 (Q-030 to Q-033): the build, the manifest, the channels, the push pipeline, and what the phone schedules by itself
- batch 2 (Q-034 to Q-039): the asks and re-asks, the streak alarm's opt-in, the home-screen icon, the flags, the telemetry, and the values the server computes per user

The words of the notifications are in `copy-templates.md` (Q-035). Nothing here has been seen on a device yet, except the first launch.

How to read the labels:
- `confirmed` means read in the decompiled code of 6.106.7 (2508). It does not mean seen on a device. The one exception is the first launch [observed: EV-0063].
- A second agent checked every fact against the code. Where its check corrected the first reading, the correction is what is written here, citing EV-0080.

## The build under study

Duolingo for Android: `com.duolingo`, versionName 6.106.7, versionCode 2508, minSdk 29, targetSdk 36 [confirmed: EV-0062].

- **Where it comes from.** The Play split set of that release, posted on APKMirror on 2026-11-24 and downloaded by Eli on 2026-12-01 (Q-002, ADR 0004). It is `base.apk` with config splits for arm64-v8a, xxhdpi and xxxhdpi [confirmed: EV-0062].
- **Why we trust it.** Every split declares the signing certificate `12:33:FF:6D:…:17:31`. That is the first fingerprint duolingo.com publishes for `com.duolingo` [confirmed: EV-0062]. Android 13 installed the set on `duo-root`, which it does only when the signatures verify [observed: EV-0063].
- **Size.** 78,144 classes and 17,995 resources [confirmed: EV-0062]. 1,275 methods did not decompile, so a search that finds nothing does not prove that something is absent [confirmed: EV-0080].

## In one paragraph

The server decides what to send, and the phone wraps a layer of its own around it.
- **The pushes.** Every push reaches Duolingo's own push service as data, and its `type` names one of 65 kinds [confirmed: EV-0066, EV-0069].
- **What the phone holds back.** It drops a streak saver that arrives before 20:00, a push meant for another day, and a repeat. Under some conditions it drops a push while the app is open [confirmed: EV-0068, EV-0080].
- **What it adds.** It re-posts a push that is still sitting unopened an hour later. When that re-post is a streak saver, it can add a last call at 23:50 [confirmed: EV-0078, EV-0080].
- **Besides pushes.** It rings a streak alarm that the user sets, like an alarm clock [confirmed: EV-0077]. It has 212 alternative home-screen icons and names for the states of the streak [confirmed: EV-0065, EV-0080]. In code, it can also post a practice reminder of its own [confirmed: EV-0080].
- **The asks.** A primer in onboarding, then, while notifications stay off, up to 8 or 12 more asks at the end of lessons in two experiment arms, spaced 2, then 7, then 14 days apart [confirmed: EV-0081, EV-0094, EV-0109]. Users who already allow notifications can be offered the streak alarm [confirmed: EV-0097].
- **The icon.** On a day without a lesson, the icon grows more alarmed at 12:00, 18:00 and 21:00, and goes back after midnight [confirmed: EV-0102, EV-0103].
- **Values from the server.** For each user, the server computes a 2-hour response rate to notifications and a probability of returning tomorrow. The app fetches both: the first decides whether a practice reminder vibrates, and the second decides a free streak freeze in an experiment [confirmed: EV-0106, EV-0107, EV-0108].

## Manifest surface: services, receivers, permissions

- **Push.** `com.duolingo.notifications.FcmIntentService` handles Firebase messages, in place of the SDK's default service [confirmed: EV-0064, EV-0080]. Firebase's automatic token setup and its analytics collection are both switched off. The manifest names no default notification channel, icon or color [confirmed: EV-0064].
- **Local notification parts.**
  - `NotificationIntentService` handles the actions `FOLLOW_BACK` (a follow-back button), `REMIND_LATER` (a "practice later" button) and `PRACTICE_ALARM` (the local practice reminder below). Code also sends it `FOLLOW_CONTACT` [confirmed: EV-0064, EV-0080].
  - Two receivers show "delayed triggered" and "follow-up" notifications.
  - `NotificationBlockStateReceiver` hears the system broadcast that comes when the user blocks or unblocks the app's notifications [confirmed: EV-0064].
  - Notifications that the app builds itself open the app through `NotificationTrampolineActivity` [confirmed: EV-0080].
- **Streak alarm.** `StreakAlarmReceiver` sets the alarm again after a reboot, an app update, a change of time or time zone, and a change in the exact-alarm permission. `StreakAlarmRingActivity` can show over the lock screen and turn the screen on [confirmed: EV-0064].
- **Home-screen surfaces.** `AppIconUpdateBroadcastReceiver` takes actions for an unextended streak, the streak saver and an "unhinged" state, and it also runs at boot. There are two sizes of streak widget, with their own update receiver [confirmed: EV-0064].
- **Icon variants.** There are 216 activity aliases, and 213 of them open the launch activity [confirmed: EV-0080]:
  - one enabled default, `com.duolingo.app.LoginActivity`
  - 212 disabled variants: 121 streak saver, 42 streak frozen, 16 inactive, 10 seasonal, 9 pre-streak-saver, 6 unhinged, and 8 others (streak repair, backgrounded, streak society, fixed retention challenge, extended)

  The variants' labels add an alarm clock, an hourglass, "!!" or "?" to the name [confirmed: EV-0065]. Enabling one alias swaps the icon and the name on the home screen [inferred from EV-0065].
- **Settings link.** `NotificationPreferencesActivity` is the entry that the system's settings open for the app's notification preferences, and it is disabled in the manifest [confirmed: EV-0064].
- **Links.** `LaunchActivity` takes 32 `duolingo://` hosts, among them practice, lesson, home, leaderboard and shared_streak. None of them is specific to notifications. A filter for `https://blast.duolingo.com/redirect/` also exists, which bears on links in emails (Q-052) [confirmed: EV-0064, EV-0080].
- **Permissions that bear on notifications:** `POST_NOTIFICATIONS`, `SCHEDULE_EXACT_ALARM` (not `USE_EXACT_ALARM`), `USE_FULL_SCREEN_INTENT`, `RECEIVE_BOOT_COMPLETED`, `WAKE_LOCK`, `VIBRATE`, Firebase's receive permission, and badge permissions for several launcher makers [confirmed: EV-0062, EV-0064]. `READ_CALENDAR`, `WRITE_CALENDAR` and `PACKAGE_USAGE_STATS` are declared, and what uses them is not traced yet [confirmed: EV-0062].
- **WorkManager** is present [confirmed: EV-0064].

## Notification channels and groups

The app defines 13 base channels [confirmed: EV-0071]. Each can exist in up to four forms, because the suffixes `_haptic` and `_high_priority` can each be added [confirmed: EV-0071, EV-0072].

| Base channel id | Types that use it, from the code's map of types to channels |
|---|---|
| `id_practice_reminders_v2` ("Practice Reminder", da-ding sound) | `practice` by default, and when the payload says the streak can be earned back |
| `id_practice_wobble_ding` | `practice` when the payload flags churn prevention or a frozen streak |
| `id_streak_saver_wobble_ding` ("Streak Saver") | `streak_saver` |
| `id_resurrection_right_answer_ding` | `resurrection` |
| `id_leaderboards` | `leaderboards` |
| `id_followers` | `follow`, `follow_back_nudge` |
| `id_chess_friend_pvp` | `chess_friend_pvp_invite_sent` |
| `duolingo` ("General") | most other types, including the social, quest and nudge ones |
| `id_streak_saver`, `id_resurrection`, `id_friend_leaderboard`, `id_promotions`, `download_progress_sync` | not traced in this pass |

The map is in code [confirmed: EV-0069, EV-0072, EV-0073, EV-0080].

- **Created late.** A channel is created the first time a notification of that kind is built, not when the app starts [confirmed: EV-0072]. That matches the first launch, after which the app had no channel at all [observed: EV-0063]. So a new user cannot switch off a category before receiving one [inferred from EV-0072].
- **Importance.** A channel gets high importance (4) when:
  - the type is `streak_saver` or `chess_friend_pvp_invite_sent`, or
  - the payload sets `is_high_priority` and notifications are enabled.

  Otherwise it gets default importance (3) [confirmed: EV-0072, EV-0080].
- **Sound is chosen by the server.** The payload flag `streak_earnback_eligible` selects the da-ding practice channel. `is_churn_prevention_extra` or `streak_frozen` selects the wobble-ding one [confirmed: EV-0073]. A custom sound and vibration are attached only if notifications were enabled when the channel was created [confirmed: EV-0072].
- **The streak alarm has channels of its own.** They are `streak_alarm_v2`, `streak_alarm_gentle_v1` and `streak_alarm_silent_v1`, named "Streak Alarm" and described as "Rings when your streak is about to expire." They have high importance, no sound, and vibration by strength [confirmed: EV-0074, EV-0077, EV-0080].
- **Other channels.** Firebase's fallback channel ("Miscellaneous"), Google Play services and AdMob each have one [confirmed: EV-0070]. There are no channel groups [confirmed: EV-0080].
- **Cleanup.** A task deletes 36 older channel ids in all four forms [confirmed: EV-0075, EV-0080]. Their names suggest older channels per type and per sound, for example one for passive-aggressive messages and two Friend Streak nudge sounds. That these were folded into today's 13 is our reading of the names [inferred from EV-0075].

## Push pipeline: payload keys, then type dispatch, then display

- **The keys** [confirmed: EV-0067, EV-0068, EV-0073, EV-0080]:
  - `type` (`default` when absent) and `client_hint`, which is one of `arwau_live_prize`, `streak_saver_live`, `comeback_boost_live`, `new_years` or `pop_quiz`
  - `title` and `body`
  - media: `picture`, `avatar`, `icon` and `image_timeout_ms`
  - layout: `custom_notification_view_type`, `notification_template`, `collapsed_payload`, `expanded_payload`, `timer` and `communication`
  - buttons: `actions`, or `mistake_answers` when there are none
  - the sound and priority flags above
  - control keys: `notification_id`, `is_locally_resent`, `should_drop_notification` and `intendedReceiveDate`
- **The words come from the server.** Title and body are taken from the payload. A practice or resurrection push with an empty title gets a local title instead, and several button labels are local strings [confirmed: EV-0067, EV-0080]. Which words the server sends is the copy topic of batch 2 (Q-035).
- **Buttons.** A link button opens the app at that link. A "remind" button adds "practice later", which the app handles without opening [confirmed: EV-0080].
- **What the phone drops** [confirmed: EV-0068, EV-0080]:
  - Nothing that the phone re-sends itself.
  - While the app is open, every type except 21 of the 66. The 21 are almost all social, plus one Plus upsell.
  - A push whose `notification_id` repeats the last one, or that carries `should_drop_notification`.
  - A `streak_saver` before 20:00 local time.
  - A push whose `intendedReceiveDate` is not today's local date.
- **The server can re-post.** The type `remove_and_resend_silent` makes the phone cancel and re-post a notification that is still showing, so it comes back to the top [confirmed: EV-0080].
- **What the phone reports at receipt** [confirmed: EV-0080]:
  - the type, whether notifications are on, whether the push was dropped or re-sent
  - the ringer mode
  - the messenger, which is Firebase or GeTui (a Chinese push service)

  An approximate check of whether the type's channel is blocked is also sent [inferred from EV-0080].

### The 65 kinds of push in 6.106.7

These are the backend ids in the code [confirmed: EV-0069, EV-0080]. A * marks the 21 that may show while the app is open. What each one says, and when the server sends it, is not in this list.

| Group | Types |
|---|---|
| Reminders and the streak | `practice`, `practice_remind_me_later`, `passive_aggressive`, `streak_saver`, `streak_earnback`, `streak_freeze_used`, `duo_streak_freeze_used`*, `streak_freeze_gift`, `streak_freeze_gift_used`*, `streak_freeze_gift_thank_you`, `streak_repair_gift`*, `early_bird`, `night_owl`, `app_icon_update` |
| Lapse and return | `reactivation`, `resurrection`, `resurrected_quest`, `continuous_resurrection`, `comeback_boost`, `friends_resurrection` |
| Friends | `contact`*, `follow`*, `follow back`*, `follow_back_nudge`, `feed_comment_android`*, `feed_card_notification`*, `kudos_offer`*, `kudos_receive`*, `daily_friends_gift`, `friend_streak_nudge`, `friend_streak_invite_sent`, `friend_streak_invite_accepted`, `friend_streak_repair`, `friend_streak_repair_gift_thank_you`*, `chess_friend_pvp_invite_sent`, `chess_friend_pvp_invite_accepted` |
| Quests and events | `friends_quest_start`*, `friends_quest_complete`*, `friends_quest_nudge`*, `friends_quest_gift`*, `friends_quest_end_reminder`*, `friends_quest_reward_reminder`, `family_quest_nudge`, `family_quest_gift`, `weekend_social_collaboration_event_start`*, `weekend_social_collaboration_event_complete`*, `weekend_social_collaboration_event_end_reminder`*, `social_collaboration_event_first_half_nudge`, `social_collaboration_event_second_half_nudge` |
| Leagues | `leaderboards`, `leaderboards_friend_nudge`, `leagues`, `passed`*, `tournament` |
| Sales | `abandoned_cart_basics`, `abandoned_cart_placement`, `promo_video`, `new_year_promo`, `nyp_live_activity`, `max_fp_upgrade`* |
| Energy | `energy_full`, `health_full` |
| Technical | `preload`, `prefetch`, `remove_and_resend_silent` |

The grouping is ours, from the names [inferred from EV-0069]. Six groups bear directly on getting a user back:
- the reminders
- the streak saver and its re-sends
- the lapse-and-return kinds
- the friend nudges
- the quest deadlines
- the sales kinds (abandoned carts, the New Year promotion)

## What the phone schedules by itself

`AlarmManager` has at least five owners in the app [confirmed: EV-0076, EV-0080]:

1. **The streak alarm** [confirmed: EV-0077, EV-0080].
   - It is set with Android's alarm-clock call, at a minute of the day that the app stores, in the device's time zone.
   - It needs the exact-alarm permission. Without it, the app logs the gap and sets nothing.
   - It rings as an alarm: insistent, over the lock screen and full screen when Android allows it (otherwise as a heads-up), and it stops itself after five minutes.
2. **The follow-up re-sends** [confirmed: EV-0078, EV-0079, EV-0080].
   - **One hour.** After the phone shows a push (a real push that was not dropped and is not itself a re-send), it schedules a copy of it for one hour later. A newer push with the same tag replaces the pending copy.
   - **23:50.** When the one-hour copy of a `streak_saver` fires before 23:00, and the experiment `notif_remove_and_resend_streak_saver_window_android_v2` is on, the phone schedules a last copy for 23:50 local time.
   - **Skips.** A copy is skipped if the original was dismissed, if the streak was extended meanwhile, or if the streak-freeze data is stale.
   - **Expiry.** The 23:50 copy expires at midnight. The one-hour copy expires at midnight only under the experiment `notif_resend_expire_past_midnight_v2`.
   - **Exact timing** needs the exact-alarm permission, and for the one-hour copy also the experiment `notif_resend_use_exact_alarm_v2`.
3. **The app icon updater**, which sends to `AppIconUpdateBroadcastReceiver` [confirmed: EV-0076]. See "The home-screen icon" below.
4. **The streak widget's refresh,** at the next local midnight plus up to 59 minutes [confirmed: EV-0076, EV-0080].
5. **A local practice reminder** [confirmed: EV-0080 for the code]. For each course language, it is set for local midnight plus a stored minute, posted as a practice notification, and set again for the next day. Local flags gate it. Whether it runs for ordinary users is open (Q-050).

WorkManager runs a daily job that expires stale pushes, first at the next 04:00 local, and the per-tag scheduling of the follow-ups [confirmed: EV-0079].

A worker for a practice reminder triggered by Wi-Fi marks its own payload to be dropped, and only a debug screen starts it. So it looks like measurement, not delivery [inferred from EV-0080].

**What this settles** [inferred from EV-0068, EV-0078, EV-0080]. The daily practice reminder and the streak saver arrive as pushes. Around them, the phone adds:
- the one-hour re-send
- the 23:50 last call
- the alarm the user sets
- the icon
- the widget
- possibly a practice reminder of its own

That is hypothesis H-06 in a mixed form. The offline clock run (Q-050) will show which of the local paths actually fire.

## The home-screen icon (Q-039)

- **When it changes.** While a streak above 0 is not yet extended that day, alarms re-check the icon at 12:00, 18:00 and 21:00, 30 seconds past the hour, and once at a random minute between 00:00 and 00:59 [confirmed: EV-0102]. In the release build these alarms are inexact, so Android may run them late [confirmed: EV-0109].
- **What each check picks,** by local time [confirmed: EV-0103, EV-0109]:

  | Local time | Icon | Name under it |
  |---|---|---|
  | before 12:00 | back to a standard icon | Duolingo |
  | 12:00 to 18:00 | one of 2 subtle pre-streak-saver icons | Duolingo |
  | 18:00 to 21:00 | one of 5 stronger pre-streak-saver icons | Duolingo |
  | 21:00 to midnight | one of 7 streak-saver icons, drawn by weight | Duolingo plus one of ⁉️ 👀 ❓ 🚨 ‼️ ⏰ ⏳ |
  | before 21:00, with the streak frozen | a streak-frozen icon | Duolingo with a frozen-themed mark |

  The emoji names appear only on Google phones and on Samsung phones past a version check. Everywhere else the name stays "Duolingo" [confirmed: EV-0103].
- **Why 121 streak-saver variants.** Each one pairs one of 11 icon designs with one of 11 names: the plain name, 7 emoji endings and 3 emoji beginnings. There is no variant per hour or per streak length [confirmed: EV-0103].
- **After a lesson** the icon goes back to a standard one, and only the midnight check stays set. The "extended" variant is switched off in this build [confirmed: EV-0109].
- **Other states** [confirmed: EV-0102, EV-0104, EV-0109]:
  - A broken heart ("Duolingo💔" where emoji names apply) when the streak state changes before noon, reset at midnight.
  - For a streak of 0: "unhinged" icons on timers of 1, 3 and 7 days, which start at onboarding and restart whenever an inactive icon is set. Inactive icons are drawn from pools within day windows, whose exact meaning is our reading [inferred from EV-0109].
  - Within 6 days of the last activity, for a user with at least one session, a lost-streak icon at 21:00 or at midnight.
- **From the server.** The push type `app_icon_update` names an icon in its body, and the app applies it. One example in the code is a seasonal icon for a Pokémon promotion in late 2026 [confirmed: EV-0104].
- **Gates.** Experiments named `reng_android_*` govern the zero-streak icons: their cooldown, their pool and how many there are. Three icon conditions are pinned to CONTROL in this build [confirmed: EV-0104, EV-0109].

This checks H-19: the hours hold, but the day counts are timers of the zero-streak icons, not days without a lesson (`findings/prior-art.md`).

## Asks: the permission, the re-asks and the streak alarm (Q-034, Q-038)

At the first launch, logged out, nothing was asked. The app opened its welcome screen ("Learn for free. Forever.", GET STARTED, I ALREADY HAVE AN ACCOUNT), and the permission stayed not granted [observed: EV-0063]. That was one launch.

### The onboarding primer

- **The screen.** It is a step of the welcome flow, `NotificationOptInFragment` [confirmed: EV-0109]. Duo says "I'll remind you to practice so it becomes a habit!", the sentence of the web primer (A-WEB-NOTIF-PRIMER) [confirmed: EV-0083].
- **The card.** Under Duo, a card imitates the system dialog: "Allow **Duolingo** to send you notifications?" with "Allow" and "Don't allow". The main button reads "Remind me to practice", and "MAYBE LATER" is the way out [confirmed: EV-0083, EV-0109].
- **When the system dialog comes.** Only on Android 13 or later, while notifications are off and the permission has not been denied for good [confirmed: EV-0081]. A check that fails counts as off [confirmed: EV-0109].
- **Decline.** "Don't allow" and "MAYBE LATER" move on without the system dialog [confirmed: EV-0109]. So a no on the imitation does not use up the system's own ask, which is the web's design too [inferred from EV-0081, EV-0109].
- **After a denial for good,** the primer becomes a variant that the code names `notification_re_opt_in` [confirmed: EV-0109]. What it shows was not traced.
- **For a returning user,** the resurrection onboarding uses the same machinery, with "remind me to practice" and "maybe later" [confirmed: EV-0109].
- **Not traced:** where the primer sits in the welcome flow. The onboarding walk (Q-040) will show it.

### Asks while notifications stay off

The code asks only whether notifications are off now. It never checks whether the user once turned them off [confirmed: EV-0094].

- **End of a lesson, control arm.** "Turn on reminders for when your streak is in danger!" [confirmed: EV-0083].
  - At most twice [confirmed: EV-0109].
  - Only 3 calendar days after both the onboarding primer and the last ask at a lesson's end, and 72 hours after a stored moment [confirmed: EV-0081, EV-0109].
  - Only in the CONTROL arm of `notif_android_contextual_se_opt_in_v2` [confirmed: EV-0109].
- **End of a lesson, the other arms.** A screen with a mock push for one of four hooks [confirmed: EV-0086, EV-0095, EV-0096]:

  | Hook | Headline | Mock push |
  |---|---|---|
  | Friend streak | "Don't miss Friend Streak Reminders from {name}!" | Friend Streaks |
  | Streak freeze | "Let Duo warn you when you're out of Streak Freezes!" | "Zero freezes left!" / "Come back today to protect your streak…" |
  | Streak extended | "Build a stronger habit with practice reminders" | "Hey, it's Duo!" / "I'm ready to practice {course}. How about you?" |
  | Leaderboard | "Get reminders to stay on top of your leaderboard!" | "You fell to #5!" / "Practice now to catch up in the {league}." |

  - The "#5" is fixed text, not the user's rank [confirmed: EV-0109].
  - The buttons are "Turn On" and "Not now" [confirmed: EV-0096].
  - "Turn On" opens the system's notification settings for the app, not the permission dialog [confirmed: EV-0109].
- **The cadence by arm** [confirmed: EV-0094, EV-0095, EV-0109]:
  - SPREAD_OUT allows up to 8 asks, 2 per hook, and SHOW_MORE up to 12, 3 per hook. In both, the hooks take turns in the order friend streak, streak freeze, streak extended, leaderboard, skipping one that does not apply. The gap before an ask is 2 days for the first four, then 7 days up to the 6th (or the 8th), then 14. A friend-streak exception allows one more.
  - PARITY shows the one hook that the user's state picks, with caps of its own: leaderboard 2, streak freeze 1, streak extended 2, each 2 days apart. If that hook is used up, nothing shows.
  - Outside the two global arms, a friend-streak ask stays: at most 3, at least 7 days apart.
  - The server assigns the arm, and the app does not show which one a user has (Q-044).
- **On the home screen.**
  - A home message, `NOTIFICATION_SETTING`, needs notifications off, more than 5 days since the last such dialog, and the 3-day cooldown above [confirmed: EV-0109].
  - A bottom sheet of the same name says "We'll send you reminders so you don't forget to practice." [confirmed: EV-0109]. That the message is shown as this sheet is our reading of the names [inferred from EV-0109].
  - A home banner says "You're missing out on Duo's reminders!". What triggers it was not traced [confirmed: EV-0109].
- **The widget instead.** The widget promotion has a variant for users with notifications off: "Don't like notifications? Try our widget instead!". What triggers it was not traced [confirmed: EV-0086, EV-0096].
- **The settings route.** One method builds the intent to the app's notification settings, falling back to the app's details page, and 12 places call it [confirmed: EV-0082].

This checks H-22: the 8 or 12 asks at 2, 7 and 14 days are in the code, but only in two arms of one experiment. Three of the four reasons are a loss or a warning, and the fourth is a habit (`findings/prior-art.md`).

### The streak alarm's opt-in (Q-038)

- **Who is offered it** [confirmed: EV-0097, EV-0109]:
  - It is a slide at the end of a lesson.
  - The phone must be made by Samsung, Google or Motorola.
  - Notifications must be on.
  - The user must be in the EXPERIMENT arm of `momentum_android_streak_alarms`.
  - The alarm must not be set already.

  The code checks no streak length and no limit on how often the slide shows [inferred from EV-0097: absence in the check].
- **The steps** [confirmed: EV-0098, EV-0101]:
  1. "Set a Streak Alarm in case you forget to practice!" (SET UP ALARM / MAYBE LATER)
  2. "First, pick a time for your Streak Alarm."
  3. "Next, allow alarms and reminders." This opens the system page for exact alarms. It is skipped below Android 12, or when exact alarms are already allowed.
  4. "Final step! Allow full screen alerts." This opens the system page for full-screen alerts. It is skipped below Android 14, or when they are already allowed.
  5. "Your Streak Alarm is all set!"
- **The time.** The picker offers 20:00, 21:00, 22:00 and 23:00. In one arm of `momentum_android_streak_alarm_scroll_time_picker`, a scrolling picker starts at 21:00 [confirmed: EV-0098, EV-0109].
- **When it rings.** At the set time every day, it rings only if all of these hold: the user is logged in, the streak is known, above 0 and not yet extended today, and notifications are allowed. Otherwise it skips and logs why [confirmed: EV-0099]. It sets itself again for the next day while it stays on and exact alarms stay allowed [confirmed: EV-0109].
- **The ring** [confirmed: EV-0100, EV-0109]:
  - A notification titled "Do my Duolingo", after an emoji that the decoded text lost. It is insistent and shows over the lock screen.
  - Its buttons: "Save Duolingo Streak", which opens the app, and "Close".
  - The ring screen offers "Save Duolingo Streak" and "slide to stop". There is no snooze.
  - It stops by itself after about five minutes.

So the alarm goes only to users who already allow notifications. It asks for the two permissions that let it ring like a clock [inferred from EV-0097, EV-0098].

## Experiment flags and telemetry (Q-036, Q-037)

### Flags

- **The notifications team's experiments.** They are 13 ids in one definitions class, plus `notif_android_received_latency` in another [confirmed: EV-0087, EV-0089]. About 50 more notification- or streak-related ids sit in other teams' classes [confirmed: EV-0109].
- **What the 13 gate,** where the code shows it:
  - `notif_android_contextual_se_opt_in_v2` (CONTROL, PARITY, SHOW_MORE, SPREAD_OUT): the re-asks above [confirmed: EV-0094].
  - `notif_resend_use_exact_alarm_v2`, `notif_resend_expire_past_midnight_v2` and `notif_remove_and_resend_streak_saver_window_android_v2`: the follow-up re-sends [confirmed: EV-0080, EV-0092].
  - `notif_expire_pushes_after_streak_extension` (CONTROL, ALL, EXCEPT_SOCIAL): no reader in the decompiled app. Its name suggests that the server drops waiting pushes once the streak is extended, except social ones [inferred from EV-0087, EV-0109].
  - Not traced: `notif_android_targeted_local_resend`, `notif_android_fallback_communication_assets_v2` and `_v3`, `notif_android_notification_preferences_link`, `notif_android_pokemon_onboarding_hook`, `momentum_android_sticky_notif_ungate_low_streak`, `tsl_android_leagues_notifications_deeplink_to_lesson`, and `tsl_targeted_energy_full_notifications_v2` (CONTROL, OPT_IN, ENGAGED_LEARNERS) [confirmed: EV-0087].
- **Elsewhere.** The streak alarm (`momentum_android_streak_alarms` and four more), the icons (`reng_android_*`), streak freezes from notifications (`retention_android_more_sf_from_duo_notifications`), the streak nudge, and the free streak freeze below [confirmed: EV-0093, EV-0104, EV-0108].

### Telemetry

The app's event registry holds 1,281 events [confirmed: EV-0109].
- **Per push.**
  - "notification received" carries whether notifications and the type's channel are on [confirmed: EV-0089].
  - "notification click" carries the type, the seconds from display to click, the streak, the template, and the campaign, sample and project ids of the sending system [confirmed: EV-0088].
  - A delivery receipt also goes to the backend at `/users/{id}/notification-received/{type}`, with the phone's model, carrier and Wi-Fi state [confirmed: EV-0109].
  - "notification deleted" is defined, but nothing in this build logs it, so a swipe-away is not reported [confirmed: EV-0109].
- **Per ask.** The permission request, and its result: granted, denied, or denied for good, and whether a rationale was due. Each primer, banner and opt-in screen is logged when shown and when tapped [confirmed: EV-0090, EV-0091, EV-0109].
- **Per channel.** When a channel's importance changes, the app logs which channel was turned on or off [confirmed: EV-0090]. A block of the whole app does not show up this way [confirmed: EV-0109].
- **The streak alarm.** The whole funnel, from the promotion to ring, stop and skip [confirmed: EV-0091].
- **Re-sends.** `notification_removed_and_resent` and `remove_and_resend_skipped` [confirmed: EV-0091].
- **Never logged.** Five events for local and remote practice notifications are defined but never logged [confirmed: EV-0091].

So Duolingo measures each push from arrival to click, and each ask from showing to answer. It sees opt-outs one channel at a time [inferred from EV-0088 to EV-0091].

## Values the server computes for each user (H-23)

The app fetches per-user values from a features endpoint, `/v1/features` [confirmed: EV-0106, EV-0107]. Two bear on getting a user back.
- **`notification_response_rate_2h`.** For practice pushes on a phone that can vibrate, a rate of 0.3 or less puts the push on the `_haptic` form of its channel, which vibrates [confirmed: EV-0106]. A group that the code calls AR-WAU (streak 0, last XP 3 to 6 days ago) gets the haptic channel regardless of the rate [confirmed: EV-0109].
- **The probability of returning tomorrow,** and a predicted 7-day lift from a streak freeze [confirmed: EV-0107, EV-0108, EV-0109].
  - At app open, a five-arm experiment uses them to decide whether to give a free streak freeze.
  - In three arms the rule is a probability above 0.5 and enough days since the last decision. In two arms it is a predicted lift of at least 0, or at least 0.01.
  - The user must have a streak of at least 1, fewer than 2 freezes equipped, and no decision yet that day.
  - The probability goes back to Duolingo in sampled events.

Both values are computed on Duolingo's side. Whether the server also uses them to choose what to send and when cannot be seen from the app [inferred from EV-0106, EV-0107]. This checks H-23 (`findings/prior-art.md`).

## Open questions and limits of what we could see

- One build: everything here is 6.106.7 (2508). Nothing beyond the first launch has been seen on a device.
- What decides the one-hour re-send, beyond the skips above, is in a method that did not decompile (Q-050 will show it at work).
- Which experiment arms a device gets: the re-asks, the streak alarm and the free streak freeze (Q-044). The cadence of 8 or 12 asks is live only in two arms.
- Where the onboarding primer sits in the welcome flow, and what its variant after a denial for good shows (Q-040).
- What triggers the home banner and the widget promotion for users with notifications off, and where the control arm's "Turn on reminders" screen sends the user.
- Whether the local practice reminder runs (Q-050). In code, it stops 6 days after the last XP (`copy-templates.md`).
- What the calendar and usage-stats permissions are for.
