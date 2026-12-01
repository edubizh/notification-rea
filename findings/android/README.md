# Android: notification engineering (D5)

Questions: Q-030 to Q-037 and Q-040 to Q-043. Version 0, written 2026-12-01.

This version covers batch 1 of the static sweep (Q-030 to Q-033): the build, the manifest, the channels, the push pipeline, and what the phone schedules by itself. Batch 2 comes next: the permission flow, the copy, the flags and the telemetry.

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
3. **The app icon updater**, which sends to `AppIconUpdateBroadcastReceiver` [confirmed: EV-0076].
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

## Permission ask flow (Android 13+)
TBD (Q-034, Q-040)

- At the first launch, logged out, nothing asked. The app opened its welcome screen ("Learn for free. Forever.", GET STARTED, I ALREADY HAVE AN ACCOUNT), and the permission stayed not granted [observed: EV-0063]. This is one launch.

## Experiment flags and telemetry
TBD (Q-036, Q-037)

- These experiment names have come up so far: `notif_resend_use_exact_alarm_v2`, `notif_resend_expire_past_midnight_v2` and `notif_remove_and_resend_streak_saver_window_android_v2` [confirmed: EV-0080].

## Open questions and limits of what we could see

- One build: everything here is 6.106.7 (2508). Nothing beyond the first launch has been seen on a device.
- What decides the one-hour re-send, beyond the skips above, is in a method that did not decompile (Q-050 will show it at work).
- Which state selects which of the 212 icons, and at what hours (Q-039).
- Where the user turns the streak alarm on, and its default time (Q-038).
- Whether the local practice reminder runs (Q-050).
- What the calendar and usage-stats permissions are for.
