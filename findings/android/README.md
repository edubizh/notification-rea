# Android: notification engineering (D5)

Questions: Q-030 to Q-039 and Q-040 to Q-043. Version 1, written 2026-12-01.

This version covers the whole static sweep of the code:
- batch 1 (Q-030 to Q-033): the build, the manifest, the channels, the push pipeline, and what the phone schedules by itself
- batch 2 (Q-034 to Q-039): the asks and re-asks, the streak alarm's opt-in, the home-screen icon, the flags, the telemetry, and the values the server computes per user

The words of the notifications are in `copy-templates.md` (Q-035). On a device, only the first launch and the sign-up have been seen: the sign-up was walked twice on 2026-12-02 (Q-040, in the asks section below). No notification has been received yet.

How to read the labels:
- `confirmed` means read in the decompiled code of 6.106.7 (2508). It does not mean seen on a device. What was seen on a device is labeled `observed`, or says "in the walk" (EV-0063, EV-0112 to EV-0114, EV-0116 to EV-0119).
- A second agent checked every fact against the code. Where its check corrected the first reading, the correction is what is written here, citing EV-0080 (batch 1) or EV-0109 (batch 2).
- The P3 gate audit then judged 25 claims of this file again, three skeptics each. Its corrections are folded in and cite EV-0110.

## The build under study

Duolingo for Android: `com.duolingo`, versionName 6.106.7, versionCode 2508, minSdk 29, targetSdk 36 [confirmed: EV-0062].

- **Where it comes from.** The Play split set of that release, posted on APKMirror on 2026-11-24 and downloaded by Eli on 2026-12-01 (Q-002, ADR 0004). It is `base.apk` with config splits for arm64-v8a, xxhdpi and xxxhdpi [confirmed: EV-0062].
- **Why we trust it.** Every split declares the signing certificate `12:33:FF:6D:…:17:31`. That is the first fingerprint duolingo.com publishes for `com.duolingo` [confirmed: EV-0062]. Android 13 installed the set on `duo-root`, which it does only when the signatures verify [observed: EV-0063].
- **Size.** 78,144 classes and 17,995 resources [confirmed: EV-0062].
- **Gaps in the decompiled code.** jadx reported 1,275 errors, and 1,598 method bodies did not decompile, among them the push builder and the follow-up workers. So a search that finds nothing does not prove that something is absent [confirmed: EV-0110].

## In one paragraph

The server decides what to send, and the phone wraps a layer of its own around it.
- **The pushes.** Duolingo's own push service reads each data push, and its `type` names one of the 65 kinds this build knows [confirmed: EV-0066, EV-0069]. That the server sends only data pushes is our reading: the manifest names no default channel, but Firebase's own display path for other pushes still ships [inferred from EV-0064, EV-0110].
- **What the phone holds back.** It skips a streak saver that arrives before 20:00 and a push meant for another day. It does not show a repeat, or most types while the app is open [confirmed: EV-0068, EV-0080, EV-0110].
- **What it adds.** It can post a push again an hour later if it is still showing. Read as raw instructions, in jadx's fallback mode (Q-045): the phone makes that copy itself only when the push's payload leaves the re-send to it (no `resend_driver`, or `client`), and then for every type, or for 15 types once the account is over 14 days old in one experiment's treatment [confirmed: EV-0155, EV-0156]. On the one install we watched, the payloads said `backend`, the phone made no copy, and the copy came from the server: a silent push, one hour after the phone's receipt, made the phone post the showing reminder again [observed: EV-0126, EV-0129]. For a streak saver, an experiment adds a last call at 23:50, chained on the phone's own one-hour copy [confirmed: EV-0078, EV-0155].
- **Besides pushes.** It sets a streak alarm at a time the user picks, with Android's alarm-clock call. The alarm's channels have no sound: it vibrates, full screen when Android allows [confirmed: EV-0077, EV-0110]. It has 212 alternative home-screen icons and names for the states of the streak [confirmed: EV-0065, EV-0080]. In code, it can also post a practice reminder of its own [confirmed: EV-0080].
- **The asks.** A primer in onboarding. Then, while notifications stay off, two experiment arms add up to 8 or 12 more asks at the end of lessons (9 or 13 with a friend-streak exception), spaced 2, then 7, then 14 days apart [confirmed: EV-0081, EV-0094, EV-0109]. Users who already allow notifications can be offered the streak alarm [confirmed: EV-0097].
- **The icon.** On a day without a lesson, the icon changes at 12:00, 18:00 and 21:00, and goes back after midnight [confirmed: EV-0102, EV-0103]. That each step looks more alarmed is our reading of the code's names [inferred from EV-0103, EV-0110]. On one device the 21:00 step was seen as it ran, and the two icons seen fit that reading: half-closed eyes before it, red eyes on a dark face and an alarm clock in the name after it [observed: EV-0124, EV-0130]. On the install that said no, offline with the clock moved, all three steps ran on the day after its lesson, with Android's permission not granted [observed: EV-0151]. On both installs the icon ran for the day of the last open and the six days after it, then the app held no alarm [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151].
- **Values from the server.** For each user, the server computes a 2-hour response rate to notifications and a probability of returning tomorrow. The app fetches both. The first can make a practice reminder vibrate, and the second feeds an experiment that gives a free streak freeze [confirmed: EV-0106, EV-0107, EV-0108].
- **The phone reports its timezone.** The app compares the zone saved on the user with the phone's own, and queues a change when they differ [confirmed: EV-0125]. On the one install we watched, the saved user followed the phone's zone twice with the app never opened, the first time after 2 hours 23 minutes and not at the first process start; the two pushes received in between carried the zone the phone had been on [observed: EV-0123, EV-0126, EV-0128].
- **Seen on a device,** on one install in the two days after its one lesson [observed: EV-0124, EV-0126, EV-0127, EV-0129, EV-0130, EV-0131]: the first reminder was sent 24 hours after the lesson; the server sent each push six times in 80 minutes while the phone was offline, and did not repeat a push the phone had confirmed; the phone showed the first delivery of each and nothing for the repeats, and the second reminder replaced the first in the shade; one hour after the phone had confirmed them, the server had it post the showing reminder again, with a new alert; a streak saver came at 22:28 with a red countdown to midnight, on a channel of high importance, and stayed beside the reminder; and on that evening without a lesson the icon and the widget had changed before any push had reached the phone.

## Manifest surface: services, receivers, permissions

- **Push.** `com.duolingo.notifications.FcmIntentService` handles Firebase messages. It extends the SDK's service and overrides its message handler, and the SDK's own service stays declared at a lower priority [confirmed: EV-0064, EV-0080, EV-0110]. Firebase's automatic token setup and its analytics collection are both switched off. The manifest names no default notification channel, icon or color [confirmed: EV-0064].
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

The app's list of channels for pushes and its own notifications has 13 base channels, and the streak alarm has 3 more of its own (below) [confirmed: EV-0071, EV-0110]. Any base channel can take the suffix `_high_priority`. Only pushes of the streak-saver, practice and passive-aggressive types can also take `_haptic`, so those channels can exist in up to four forms [confirmed: EV-0071, EV-0072, EV-0110].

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

- **Created late.** A channel is created the first time, in each run of the app, that a notification on it is built, not when the app starts [confirmed: EV-0072, EV-0110]. After the one first launch, logged out and without the permission, the app had no channel at all [observed: EV-0063]. That one launch fits, but it cannot tell this apart from creation at login. So a new user cannot switch off a category before receiving one [inferred from EV-0072].
- **Importance.** A channel gets high importance (4) when:
  - the type is `streak_saver` or `chess_friend_pvp_invite_sent`, or
  - the payload sets `is_high_priority` and notifications are enabled.

  Otherwise it gets default importance (3) [confirmed: EV-0072, EV-0080].
- **For practice pushes, payload flags pick the sound** [confirmed: EV-0073, EV-0110]:
  - `streak_earnback_eligible` selects the da-ding channel and overrides the other two flags.
  - `is_churn_prevention_extra` or `streak_frozen` selects the wobble-ding one.
  - With no flag, it is da-ding.
  - The flags count only while notifications are enabled.

  For every other type, the code's map of types to channels picks the channel. A custom sound and vibration are attached only if notifications were enabled when the channel was created [confirmed: EV-0072].
- **The streak alarm has channels of its own.** They are `streak_alarm_v2`, `streak_alarm_gentle_v1` and `streak_alarm_silent_v1`, named "Streak Alarm" and described as "Rings when your streak is about to expire." They have high importance, no sound, and vibration by strength [confirmed: EV-0074, EV-0077, EV-0080].
- **Other channels.** Firebase's fallback channel ("Miscellaneous"), Google Play services and AdMob each have one [confirmed: EV-0070]. The app creates no channel groups; it only reads them [confirmed: EV-0080, EV-0110].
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
- **What the phone holds back** [confirmed: EV-0068, EV-0080, EV-0110]:
  - It skips all handling of a `streak_saver` that arrives before 20:00 local time.
  - It also skips all handling of a push whose `intendedReceiveDate` is not today's local date, earlier or later.
  - It shows nothing for a push whose `notification_id` repeats the last one, or that carries `should_drop_notification`. The type's handler still runs: a chess push can still raise an in-app message.
  - The same holds while the app is open, for every type except 21 of the 66. The 21 are mostly social and quest types, plus a few streak and league items and one subscription upsell (`max_fp_upgrade`).
  - A debug flag bypasses the 20:00 and app-open checks. Copies that the phone re-sends itself are not held back again.
- **The server can re-post.** The type `remove_and_resend_silent` makes the phone cancel a notification that is still showing and post it again as new. A payload flag decides whether the new post alerts again [confirmed: EV-0080, EV-0110]. That this brings it back to the top of the shade is our reading, since Android orders by importance first [inferred from EV-0080]. Seen once, on one install: the showing reminder was cancelled and posted again, stamped as new, with an alert; it was the only notification in the shade, so its place among others was not seen [observed: EV-0129].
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

**`passive_aggressive` is treated as a second practice reminder** [confirmed: EV-0121]. The code keeps a set of exactly two kinds, `practice` and `passive_aggressive`. A tap on a `passive_aggressive` push starts a practice session, with the origin `notification_passive_aggressive`. It is also one of the 15 kinds of the targeted re-send. What it says is not in the app. The CEO calls the last reminder before the stop "very passive-aggressive" (EV-0020), and the app's English strings hold none of that notice's words, so this kind may be the stop notice, sent by the server [inferred from EV-0020, EV-0121: a name, and an absence in one build's strings].

## What the phone schedules by itself

`AlarmManager` has at least five owners in the app [confirmed: EV-0076, EV-0080]:

1. **The streak alarm** [confirmed: EV-0077, EV-0080, EV-0110].
   - It is set with Android's alarm-clock call, at a minute of the day that the app stores, in the device's time zone.
   - On Android 12 and later it needs the exact-alarm permission. Without it, the app logs the gap and sets nothing.
   - It goes off as an insistent notification over the lock screen. It shows full screen when Android allows it, which from Android 14 takes the user's grant; otherwise it shows as a heads-up.
   - Its channels have no sound. It vibrates by the strength chosen, and the silent form does not vibrate at all.
   - An inexact timeout stops it after about five minutes.
2. **The follow-up re-sends** [confirmed: EV-0078, EV-0079, EV-0080, EV-0110, except where marked].
   - **One hour.** For each push it shows, the phone queues a follow-up scheduler under the push's tag, and a newer push with the same tag replaces it [confirmed: EV-0079]. Read as raw instructions (jadx's fallback mode), the scheduler decides in this order (Q-045) [confirmed: EV-0156]:
     - A payload whose `resend_driver` is present and is not `client` makes it cancel both kinds of copy and set nothing.
     - Otherwise, outside the treatment of `notif_android_targeted_local_resend`, it sets a copy for one hour later, for **any type** that reached it.
     - In that treatment, only for 15 types (practice, streak saver, friend streak nudge, resurrection and others), and only when two of the user's dates are more than 14 days back: one that defaults to the account's creation (its field name did not resolve), and the last resurrection.
     - Version 1 of these notes had "probably 15 types only, within 14 days of activity" from the decompiled helper [EV-0110]; both halves were wrong.
   - **23:50.** The follow-up worker chains it. After a one-hour copy of a `streak_saver` has been posted, it checks that the clock reads before 23:00 and that the user is in `notif_remove_and_resend_streak_saver_window_android_v2`, and then sets a last copy for 23:50 local time [confirmed: EV-0078, EV-0155]. So the push alone never sets it, a streak saver at 22:00 or later never gets it, and neither does a phone whose payload said `backend`.
   - **Skips.** When a copy is due, the worker posts it only if the original is still showing with the same tag and id, the copy has not expired (always checked for the 23:50 copy, for the one-hour copy only under `notif_resend_expire_past_midnight_v2`), the payload's count of streak freezes, when it carries one, equals the user's count now, and, for a targeted copy, the streak has not been extended since [confirmed: EV-0155; "extended" read from the log string]. The re-post carries a mark that it was re-sent locally, and a push with that mark gets no further one-hour scheduler [confirmed: EV-0156]. The 23:50 copy, chained by the worker after a one-hour re-post, is the exception [confirmed: EV-0155].
   - **Expiry.** The 23:50 copy expires at midnight. The one-hour copy expires at midnight only under the experiment `notif_resend_expire_past_midnight_v2`.
   - **Exact timing** needs the exact-alarm permission, and for the one-hour copy also the experiment `notif_resend_use_exact_alarm_v2`.
3. **The app icon updater**, which sends to `AppIconUpdateBroadcastReceiver` [confirmed: EV-0076]. See "The home-screen icon" below.
4. **The streak widget's refresh** [confirmed: EV-0076, EV-0080]. On a device an open or a tap set it once, for a minute after the next midnight (00:37, 00:49) [observed: EV-0147, EV-0148].
5. **A local practice reminder** [confirmed: EV-0080, EV-0085, EV-0110 for the code].
   - For each course language, it is first set for local midnight plus a stored minute.
   - Each time it fires, it posts a practice notification, but only within 6 days of the latest XP and on a day without XP yet.
   - It then sets itself again for 24 hours later. That alarm is inexact and does not wake the phone, so the time drifts.
   - Local flags gate it. Whether it runs for ordinary users is open (Q-050).

WorkManager runs a daily job that expires stale pushes, first at the next 04:00 local, and the per-tag scheduling of the follow-ups [confirmed: EV-0079].

A worker for a practice reminder triggered by Wi-Fi marks its own payload to be dropped, and only a debug screen starts it. So it looks like measurement, not delivery [inferred from EV-0080].

**What this settles** [inferred from EV-0068, EV-0078, EV-0080]. The daily practice reminder and the streak saver arrive as pushes. Around them, the phone adds:
- the one-hour re-send, for every type unless the payload hands it to the server or the targeted experiment narrows it [confirmed: EV-0156]
- the 23:50 last call, after a one-hour copy that came before 23:00 [confirmed: EV-0155]
- the alarm the user sets
- the icon
- the widget
- possibly a practice reminder of its own

That is hypothesis H-06 in a mixed form. The offline clock run (Q-050) will show which of the local paths actually fire.

## The home-screen icon (Q-039)

- **When it changes.** While a streak above 0 is not yet extended that day, alarms re-check the icon at 12:00, 18:00 and 21:00, 30 seconds past the hour, and once at a random minute between 00:00 and 00:59 [confirmed: EV-0102]. Each check sets the next alarm, one at a time. In the release build these alarms are inexact, so Android may run them late [confirmed: EV-0109, EV-0110].
- **What each check picks,** by local time [confirmed: EV-0103, EV-0109, EV-0110]:

  | Local time | Icon | Name under it |
  |---|---|---|
  | before 12:00 | back to a standard icon | Duolingo |
  | 12:00 to 18:00 | one of 2 pre-streak-saver icons (`PRE_STREAK_SAVER_3` and `_4`) | Duolingo |
  | 18:00 to 21:00 | one of 5 later pre-streak-saver icons (`_5` to `_9`) | Duolingo |
  | 21:00 to midnight | one of 7 streak-saver icons, drawn by weight | Duolingo plus one of ⁉️ 👀 ❓ 🚨 ‼️ ⏰ ⏳ |
  | before 21:00, with the streak frozen | a streak-frozen icon, and the next check is at 21:00 | Duolingo with a frozen-themed mark |

  That the later icons look stronger than the earlier ones is our reading of the numbering. The pictures themselves were not compared in the code [inferred from EV-0103, EV-0110]. Two of them were seen on a device (below).

  The emoji names appear only on Google phones and on Samsung phones past a version check. Everywhere else the name stays "Duolingo" [confirmed: EV-0103].
- **Why 121 streak-saver variants.** Each one pairs one of 11 icon designs with one of 11 names: the plain name, 7 emoji endings and 3 emoji beginnings. There is no variant per hour or per streak length [confirmed: EV-0103].
- **After a lesson** the icon probably goes back to a standard one, and only the midnight check stays set. The method that does this decompiled incorrectly, so this is a reading; three skeptics marked it down in the playbook's audit of 2026-12-02 [inferred from EV-0109]. The "extended" variant is switched off in this build [confirmed: EV-0109].
- **Other states** [confirmed: EV-0102, EV-0104, EV-0109]:
  - A broken heart ("Duolingo💔" where emoji names apply) when the streak state changes before noon, reset at midnight.
  - For a streak of 0: "unhinged" icons on timers of 1, 3 and 7 days, which start at onboarding and restart whenever an inactive icon is set. Inactive icons are drawn from pools within day windows, whose exact meaning is our reading [inferred from EV-0109]. On the no install the sign-up's five timers each fired and enabled no icon, also the 7-day one with the streak at 0 [observed: EV-0150, EV-0151].
  - Within 6 days of the last activity, for a user with at least one session, a lost-streak icon at 21:00 or at midnight. On a device the icon ran on the day of the last open and the six days after it, in five legs on two installs [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151].
- **From the server.** The push type `app_icon_update` names an icon in its body, and the app applies it. One example in the code is a seasonal icon for a Pokémon promotion in late 2026 [confirmed: EV-0104].
- **Gates.** Experiments named `reng_android_*` govern the zero-streak icons: their cooldown, their pool and how many there are. Three icon conditions are pinned to CONTROL in this build [confirmed: EV-0104, EV-0109].

- **On a device, on one evening without a lesson** (the yes install, 2026-12-03, a streak of 1 from the day before):
  - A read at 19:26 showed the alias `PreStreakSaver5Launcher` enabled. The two reads of the day before, at 03:11 and 12:07, showed no alias enabled. In the app drawer, at 19:36, the icon was the owl's face with half-closed eyes, and its name was still "Duolingo" [observed: EV-0124]. That is the table's row for 18:00 to 21:00.
  - The app's one alarm, read at 19:24, was the icon's next check: 21:00:30, with a window of an hour [observed: EV-0124]. That is the table's next row.
  - On the launcher's second page the streak widget said "Extend your streak!" beside a flame with a red exclamation mark and the number 1 [observed: EV-0124]. Right after the lesson, the day before, it had said "Come back soon!" [observed: EV-0117], and no icon alias was enabled then [observed: EV-0124]. The widget sends the user's day to the server ("What the phone tells the server about the user's day", below), and the phone was offline at this read. Our first reading was that its words had been fetched the evening before [inferred from EV-0124, EV-0125]. The clock run of 2026-12-06 then showed the widget changing four times with no network [observed: EV-0137]. Both turned out to be true, one after the other: the server sends the widget about a day of cards in advance, and past their expiry the phone works the card out itself [inferred from EV-0143, EV-0146] ("The widget, day by day", below).
  - The phone had been booted at 19:23, offline, and the hooks attached after the change. So the moment of that change was not seen, nor whether it first happened at this boot or the evening before (EV-0124).
  - The 21:00 check was seen as it ran. Android delivered the alarm at 21:09:01, eight and a half minutes into its window. In one call the app enabled the alias `StreakSaverLauncherAlarmClock` and disabled the others. In the app drawer the icon was now a dark Duo face with glowing red eyes, and its name was "Duolingo⏰" [observed: EV-0130]. That is the table's row for 21:00 to midnight, on a phone with a Google profile, where the emoji names apply.
  - The app then set its next check for 00:59:30, with a call that also fires while the phone idles [observed: EV-0130]. It is the fourth minute after midnight this install has drawn: 00:16, 00:43, 00:00 and 00:59 [observed: EV-0117, EV-0120, EV-0122, EV-0130].
  - The widget had moved on too. At 21:12 it was a red card that said "Do! Your! Spanish!", over a slumped Duo with a worn-out face; its refresh worker had run right after the icon's [observed: EV-0130]. Whether it changed at that refresh or at an earlier one was not seen.
  - Two of the pictures are thus seen, and the later one does look stronger than the earlier: half-closed eyes at 19:36, red eyes on a dark face at 21:12 [observed: EV-0124, EV-0130]. The checks of 12:00 and 18:00 were not seen; the phone was off.

This checks H-19: the hours hold, but the day counts are timers of the zero-streak icons, not days without a lesson (`findings/prior-art.md`).

## Asks: the permission, the re-asks and the streak alarm (Q-034, Q-038)

At the first launch, logged out, nothing was asked. The app opened its welcome screen ("Learn for free. Forever.", GET STARTED, I ALREADY HAVE AN ACCOUNT), and the permission stayed not granted [observed: EV-0063]. That was one launch.

### The onboarding primer

- **The screen.** It is a step of the welcome flow, `NotificationOptInFragment` [confirmed: EV-0083]; the walks themselves show only `WelcomeFlowActivity`. Duo says "I'll remind you to practice so it becomes a habit!", the sentence of the web primer (A-WEB-NOTIF-PRIMER) [confirmed: EV-0083].
- **The card.** Under Duo, a card imitates the system dialog: "Allow **Duolingo** to send you notifications?" with "Allow" and "Don't allow". The main button reads "Remind me to practice", and the code holds a "MAYBE LATER" for this machinery [confirmed: EV-0083, EV-0109]. In the two walks the onboarding primer showed no "MAYBE LATER" (below).
- **When the system dialog comes.** Only on Android 13 or later, while notifications are off and the permission has not been denied for good [confirmed: EV-0081]. A check that fails counts as off [confirmed: EV-0109].
- **Decline.** "Don't allow" and "MAYBE LATER" move on without launching the system dialog [confirmed: EV-0109, EV-0110]. So a no on the imitation does not use up the system's own ask, which is the web's design too [inferred from EV-0081, EV-0109]. The no walk saw exactly this for "Don't allow" [observed: EV-0112].
- **After a denial for good,** the primer becomes a variant that the code names `notification_re_opt_in` [confirmed: EV-0109]. What it shows was not traced and not seen.
- **For a returning user,** the resurrection onboarding uses the same machinery, with "remind me to practice" and "maybe later" [confirmed: EV-0109].

### The sign-up on a device: two walks (Q-040)

On 2026-12-02 the sign-up was walked twice on the `duo-root` emulator (Android 13, a Google phone to the app), each time on a fresh install of 6.106.7, logged out, with the real clock and the network on. The first walk said no to every ask, the second said yes to every ask but the account [observed: EV-0112, EV-0116]. Everything in this subsection is from those two walks, so from two installs on one device.

**The order.** Both walks met the same screens in the same order, apart from the asks that an earlier answer removed:

| # | Screen | No walk | Yes walk |
|---|---|---|---|
| 1 to 9 | Welcome, Duo's greeting, "9 quick questions", course, how you heard, level, why, "Let's set up a learning routine!" | | |
| 10 | Daily goal, 3 to 30 minutes, button "I'M COMMITTED" | 3 min | 3 min |
| 11 | "That's 25 words in your first week!" | | |
| 12 | **The notification primer**, 1 min 57 s and 2 min 22 s after the first launch | "Don't allow" on the card | "REMIND ME TO PRACTICE" |
| | **Android's own dialog** | did not come | 0.6 s later; Allow |
| 13 | **Widget:** "And I'll cheer you on from your home screen!", one button | then Cancel in the launcher's dialog | then "Add to home screen" |
| 14 to 16 | What you can achieve, where to start, "your first 2 minute lesson" | | |
| | The first lesson, 11 or 12 exercises, 3.5 to 5.5 minutes | | |
| | "You're a learner!", "let's build a habit", then "A streak is born!" with "I'M COMMITTED" | | |
| | **"Protect your 1 day streak with daily reminders!"** | shown; NOT NOW | not shown |
| | **Streak goal:** 7, 14, 30 or 50 days, "COMMIT TO MY GOAL" | 7 days | 7 days |
| | **"See your streak right on your home screen!"** | shown; MAYBE LATER | not shown |
| | **"Let's create a profile so you can keep learning!"** | X | X |
| | Home, 8.5 and 11 minutes after the first launch | | |

What the walks add to the code's reading [observed: EV-0112, EV-0116, unless another label is given]:

- **The primer's place.** It is the 12th screen, about two minutes in: two screens after the user has committed to a daily goal, with "That's 25 words in your first week!" between them, and before the first lesson and before any profile (a trial user already existed on the server, EV-0118). Both walks gave the same answers to every question, so the 12th place is that of one path.
- **The primer has one way to say no.** There was no "MAYBE LATER" on either install. The yes is the full-width green button. The no is the grey "Don't allow" on the imitation card, where a blue arrow points at "Allow". The card copies Android's dialog word for word.
- **Yes.** The main button put Android's dialog on top by 0.6 seconds after the tap (the first poll that showed it; the poll at 35 ms showed no top activity). Allow set the permission to granted with the flag USER_SET.
- **No.** "Don't allow" on the card went straight on. Android's dialog never came in the whole walk, and the permission's flags stayed as at install. So the system's ask was still unused at the end.
- **The second ask, five minutes after the no.** At the end of the first lesson, right after "A streak is born!", the no walk met "Protect your **1 day streak** with daily reminders!", with the same imitation card, "TURN ON REMINDERS" and "NOT NOW". It came 5 min 12 s after the no. The static sweep had missed this screen. In the code it is `NativeNotificationOptIn`, a slide added to a lesson's end when three things hold: the lesson was started from onboarding, no other notification opt-in screen is queued, and a stored value named `canShowNativeNotificationPermissionsModal` is true [confirmed: EV-0115]. No experiment name appears in those conditions, and what computes the stored value was not traced [confirmed: EV-0115]. "NOT NOW" changed nothing in the permission. The yes walk did not meet the screen.
- **Three asks had no way to say no:** the widget screen in onboarding (the no is Cancel in the launcher's own dialog), "A streak is born!" with its one button "I'M COMMITTED", and the streak goal, where Back did nothing.
- **The widget is asked for twice.** After a Cancel in onboarding, the lesson's end asked again, this time with "MAYBE LATER". After an add, it did not.
- **No reminder time is asked for.** Neither walk met a screen with a time of day, a calendar or an alarm, and the streak alarm was not offered. The new user's stored settings, read after each walk, held a reminder time of 17:00 with smart scheduling on, and practice reminders by push and by email on, the same on both installs [observed: EV-0118]. They are the defaults of the web's new user too (EV-0047). The permission granted on the phone did not change them [observed: EV-0118].
- **The account comes last.** Every ask above comes before the profile screen, and its X leads to the home screen. A user without a profile had a streak, settings on the server and, in the yes walk, a granted permission.
- **Texts that differed between the two installs:** the daily goal's four labels, and the widget screen's one button ("I'M IN" or "GIVE DUO A HOME"). Each matches an experiment in which the two installs had different arms, `android_onboarding_goal_labels` and `reng_android_widget_primary_cta_commitment_v2` [observed: EV-0118 for the arms; inferred from the names for the cause].

**What the phone held at the end of each walk**, 11 and 13 minutes after the first launch [observed: EV-0113, EV-0117]:

- **No channel, no notification.** With the permission granted, the app still had no notification channel and had posted nothing. This fits the code, where each channel is created when the first notification of its kind is built.
- **Alarms for the icon, in both walks:** five `UNHINGED_APP_ICON_UPDATE` alarms (the next two midnights at 00:00:30, and 1, 3 and 7 days after the first launch, within a minute) and one `UNEXTENDED_STREAK_APP_ICON_UPDATE` in the first hour of the next day. So the icon chain is armed whether or not notifications are allowed.
- **One alarm more in the yes walk,** for the widget (`APPWIDGET_UPDATE_REQUESTED`).
- **No alarm for a practice reminder or a streak alarm** in either walk, and no job for one in the yes walk, where the five WorkManager jobs were read by name: housekeeping and uploads, and one, `CalendarEventOTAWorker`, that runs every hour. The no walk had five jobs of the same shape, not read by name. So right after the sign-up, the phone itself had scheduled no reminder. Whether it schedules one later (after a push arrives, at the next start, or under a flag these installs lack) is for the clock run (Q-050).
- **On the launcher** after the yes walk: the 2 × 1 widget with the streak (1) and "Come back soon!", and the default app icon (one screenshot).

Not walked yet, for Q-040's second slice: a no on Android's own dialog, the primer's variant after a denial for good, and a yes on the second ask.

### Asks while notifications stay off

The re-ask checks we read test only whether notifications are off now [confirmed: EV-0094, EV-0109]. None of them reads whether the user once turned them off. The app does report a block of all its notifications to Duolingo, though, so the server could use that history [confirmed: EV-0110 for the report; inferred for its use].

- **End of a lesson, control arm.** "Turn on reminders for when your streak is in danger!" [confirmed: EV-0083].
  - Only 3 calendar days after both the onboarding primer and the last ask at a lesson's end, and 72 hours after a stored moment [confirmed: EV-0081, EV-0109].
  - At most twice, and only in the CONTROL arm of `notif_android_contextual_se_opt_in_v2`. Read as smali (Q-045): the screen is added only while the counter `notification_session_end_num_shows` is below 2, and one step adds one to it and stores the day [confirmed: EV-0153]. What runs that step was not traced, so that it runs at each showing is our reading of the names [inferred from EV-0153]. It also needs 3 days since the home message about notifications was last seen [confirmed: EV-0153]. Besides the check that notifications are off, three more yes-or-no gates in that branch did not resolve: two that must be false and one that must be true [confirmed: EV-0153]. A step that removes both keys exists, and what runs it was not traced, so "never a third time" is our reading [inferred from EV-0153].
- **End of a lesson, the other arms.** A screen with a mock push for one of four hooks [confirmed: EV-0086, EV-0095, EV-0096, EV-0110]:

  | Hook | Headline | Mock push |
  |---|---|---|
  | Friend streak | "Don't miss Friend Streak Reminders from {name}!" | "Friend Streaks" / "I'm carrying this streak, {name}" |
  | Streak freeze | "Let Duo warn you when you're out of Streak Freezes!" | "Zero freezes left!" / "Come back today to protect your streak…" |
  | Streak extended | "Build a stronger habit with practice reminders" | "Hey, it's Duo!" / "I'm ready to practice {course}. How about you?" |
  | Leaderboard | "Get reminders to stay on top of your leaderboard!" | "You fell to #5!" / "Practice now to catch up in the {league}." |

  - The "#5" is fixed text, not the user's rank [confirmed: EV-0109].
  - The buttons differ between two readings. The hook screens carry "Turn on notifications" and "NOT NOW" (EV-0086), and the pager that shows them carries "Turn On" and "NOT NOW" (EV-0096). Both are in the code, and which pair a user sees was not resolved [confirmed: EV-0086, EV-0096, EV-0110].
  - The turn-on button opens the system's notification settings for the app, not the permission dialog [confirmed: EV-0109].
- **The cadence by arm** [confirmed: EV-0094, EV-0095, EV-0109, EV-0110]:
  - SPREAD_OUT allows up to 8 asks, 2 per hook, and SHOW_MORE up to 12, 3 per hook. A friend-streak exception allows one more, so 9 or 13.
  - In both, the hooks take turns in the order friend streak, streak freeze, streak extended, leaderboard, skipping one that does not apply.
  - The first ask needs no gap. Before each later one, the gap is 2 days up to the 4th ask, then 7 days up to the 6th (or the 8th), then 14.
  - PARITY shows the one hook that the user's state picks, with caps of its own: leaderboard 2, streak freeze 1, streak extended 2, each 2 days apart. If that hook is used up, nothing shows.
  - Outside the two global arms, a friend-streak ask stays: at most 3, at least 7 days apart.
  - The server assigns the arm, and the app does not show which one a user has (Q-044).
- **On the home screen.**
  - A home message, `NOTIFICATION_SETTING`, needs notifications off, more than 5 days since the last such dialog, the dialog not hidden, and the 3-day cooldown above [confirmed: EV-0109, EV-0158].
  - A bottom sheet of the same name says "We'll send you reminders so you don't forget to practice." [confirmed: EV-0109]. That the message is shown as this sheet is our reading of the names [inferred from EV-0109].
  - A home banner says "You're missing out on Duo's reminders!". What triggers it was not traced [confirmed: EV-0109].
- **The widget instead.** The widget promotion has a variant with the title "Don't like notifications? Try our widget instead!" and the internal name `NOTIFICATIONS_DISABLER` [confirmed: EV-0086, EV-0096]. That it goes to users with notifications off is our reading of the title and the name; what triggers it is in no evidence entry yet (`REPORT.md`, unknown 8) [inferred from EV-0086, EV-0096].
- **On a device, so far.** Two opens of the no install, offline, 6.7 and 14.7 days after its two asks, showed no ask for notifications on the home screen. The second showed a welcome-back screen and then the profile ask [observed: EV-0150]. The ask at a lesson's end was out of reach, because no lesson starts offline [observed: EV-0148]. The details and what an offline open cannot say are under "Two opens of the install that said no".
- **The settings route.** One method builds the intent to the app's notification settings, falling back to the app's details page, and 12 places call it [confirmed: EV-0082].

This checks H-22: the 8 or 12 asks (9 or 13 with the exception) at 2, 7 and 14 days are in the code, but only in two arms of one experiment. By headline, two of the four hooks are a loss or a warning, one a habit and one about status. The mock pushes lean to loss, as in "You fell to #5!" (`copy-templates.md`, `findings/prior-art.md`).

### The streak alarm's opt-in (Q-038)

- **Who is offered it** [confirmed: EV-0097, EV-0109]:
  - It is a slide at the end of a lesson.
  - The phone must be made by Samsung, Google or Motorola.
  - Notifications must be on.
  - The user must be in the EXPERIMENT arm of `momentum_android_streak_alarms`.
  - The alarm must not be set already.

  These are the checks found, so they are necessary, not proven sufficient. The code checks no streak length and no limit on how often the slide shows [inferred from EV-0097, EV-0110: absence in the check].
- **The steps** [confirmed: EV-0098, EV-0101, EV-0110]:
  1. "Set a Streak Alarm in case you forget to practice!" (SET UP ALARM / MAYBE LATER)
  2. "First, pick a time for your Streak Alarm."
  3. "Next, allow alarms and reminders." This opens the system page for exact alarms. It is skipped below Android 12, or when exact alarms are already allowed.
  4. "Final step! Allow full screen alerts." This opens the system page for full-screen alerts. It is skipped below Android 14, or when they are already allowed.
  5. "Your Streak Alarm is all set!"
- **The time.** The default picker offers 20:00, 21:00, 22:00 and 23:00 [confirmed: EV-0098]. In one arm of `momentum_android_streak_alarm_scroll_time_picker`, a scrolling picker starts at 21:00 [confirmed: EV-0109]. Its range, and the range of the picker in Settings, were not traced (EV-0110).
- **When it goes off.** At the set time every day, it goes off only if all of these hold: the user is logged in, the streak is known, above 0 and not yet extended today, and notifications are allowed. Otherwise it skips and logs why [confirmed: EV-0099]. It sets itself again for the next day while it stays on and exact alarms stay allowed [confirmed: EV-0109].
- **The alert** [confirmed: EV-0100, EV-0109, EV-0110]:
  - A notification titled "Do my Duolingo", after an emoji that the decoded text lost. It is insistent and shows over the lock screen.
  - Its channel has no sound. It vibrates by the strength chosen.
  - Its buttons: "Save Duolingo Streak", which opens the app, and "Close".
  - The alarm screen offers "Save Duolingo Streak" and "slide to stop". There is no snooze.
  - It stops by itself after about five minutes.

So the alarm goes only to users who already allow notifications. It asks for the two permissions that let it go off on time and full screen, like an alarm clock [inferred from EV-0097, EV-0098].

## Experiment flags and telemetry (Q-036, Q-037)

### Flags

- **The notifications team's experiments.** They are 13 ids in one definitions class, plus `notif_android_received_latency` in another [confirmed: EV-0087, EV-0089]. About 50 more notification- or streak-related ids sit in other teams' classes [confirmed: EV-0109].
- **What the 13 gate,** where the code shows it:
  - `notif_android_contextual_se_opt_in_v2` (CONTROL, PARITY, SHOW_MORE, SPREAD_OUT): the re-asks above [confirmed: EV-0094].
  - `notif_resend_use_exact_alarm_v2`, `notif_resend_expire_past_midnight_v2` and `notif_remove_and_resend_streak_saver_window_android_v2`: the follow-up re-sends [confirmed: EV-0080, EV-0092].
  - `notif_expire_pushes_after_streak_extension` (CONTROL, ALL, EXCEPT_SOCIAL): no reader in the decompiled app. Its name suggests that the server drops waiting pushes once the streak is extended, except social ones [inferred from EV-0087, EV-0109].
  - Not traced (`notif_android_targeted_local_resend`, once on this list, was read in Q-045: EV-0156): `notif_android_fallback_communication_assets_v2` and `_v3`, `notif_android_notification_preferences_link`, `notif_android_pokemon_onboarding_hook`, `momentum_android_sticky_notif_ungate_low_streak`, `tsl_android_leagues_notifications_deeplink_to_lesson`, and `tsl_targeted_energy_full_notifications_v2` (CONTROL, OPT_IN, ENGAGED_LEARNERS) [confirmed: EV-0087].
- **Elsewhere.** The streak alarm (`momentum_android_streak_alarms` and four more), the icons (`reng_android_*`), streak freezes from notifications (`retention_android_more_sf_from_duo_notifications`), the streak nudge, and the free streak freeze below [confirmed: EV-0093, EV-0104, EV-0108].

### The arms of two installs (Q-044)

The app keeps the server's experiment assignments as readable JSON in its own files. After each walk of Q-040 they were read by name [observed: EV-0114, EV-0118, EV-0119]. Each install held 554 entries, each with a `condition`, a `destiny`, and the flags `eligible` and `treated`. By the names, `destiny` is the arm drawn for the user and `condition` the arm that applies; where a user is not eligible the two can differ [inferred from EV-0119]. Two installs are two draws, not a rate.

- **The same on both installs, all "not eligible":**
  - `notif_android_contextual_se_opt_in_v2`: control. So neither install would get the 8 or 12 contextual re-asks; the control arm's "Turn on reminders" ask is what the code leaves them.
  - `momentum_android_streak_alarms`: control. This fits the yes walk, where no streak alarm was offered on a Google phone with notifications on.
  - `notif_android_targeted_local_resend`: control. Read as raw instructions (jadx's fallback mode), control does not turn the phone's one-hour copy off: it lets it cover every type, when the payload leaves the re-send to the phone [confirmed: EV-0156]. Version 1 of these notes read control as "copy off" [EV-0110].
  - The free streak freeze: `retention_android_sf_app_open_cooldown_v8` has the condition `cooldown` on both, with destinies `model_0_threshold` and `model_1_threshold`; its versions 5 and 7 are control. `retention_android_sf_app_open_refactor` is control, eligible and treated on both.
- **Different between the two installs,** eligible on both and not yet treated:
  - `notif_remove_and_resend_streak_saver_window_android_v2` and `notif_resend_expire_past_midnight_v2`: experiment on one, control on the other. In the code these are among the flags of the follow-up re-sends, the 23:50 copy of the streak saver among them [confirmed: EV-0080, EV-0092].
  - `notif_android_crying_duo_practice_reminder_v2`: experiment on one, control on the other.
  - `notif_port_android_remove_resend_to_backend_v2`: `backend_targeted` on one, `backend` on the other. By its name this experiment moves the remove-and-resend from the phone to the server. That would make the one-hour copy a server send for some users [inferred from EV-0119]. The phone never reads this experiment; it reads only the payload's `resend_driver`, so the arm can act only through what the server writes there [confirmed: EV-0155 for the absence; inferred for the server's part]. On the yes install, whose arm is `backend`, that is what happened on 2026-12-03: the first pushes said `resend_driver: backend`, and one hour after their delivery the server sent the re-post ("A received push, end to end", below) [observed: EV-0126, EV-0129]. The `backend_targeted` arm of the other install was not seen at work.
- **Not found:** no entry's name contains `local_practice`, so the flag behind the phone's own practice reminder is not among the 554 under that name.
- **What this does to the matrix** (`findings/longitudinal/README.md`): it treats every arm as independent and equally likely. On these two installs the three arms that add the most notifications are all control and not eligible. That is two draws, but "not eligible" on both suggests those experiments are closed to new users for now [inferred from EV-0119].
- **Not shown on a device:** the cadence of the re-asks. Both installs are control, where the code allows two asks at least 3 days apart, so it takes days. An offline clock run cannot show it: the ask comes at a lesson's end, and no lesson starts offline on these installs [observed: EV-0148]. The no install's asks are more than three days old on the real clock by now, so one lesson on it, online, would test for that screen (Q-040).

### Telemetry

The app's event registry holds 1,281 events [confirmed: EV-0109].
- **Per push.**
  - "notification received" carries whether notifications and the type's channel are on [confirmed: EV-0089].
  - "notification click" carries the type, the seconds from display to click, the streak, the template, and the campaign, sample and project ids of the sending system [confirmed: EV-0088].
  - Under some arms of an experiment, a delivery receipt also goes to the backend at `/users/{id}/notification-received/{type}`, with the phone's model, carrier and Wi-Fi state [confirmed: EV-0109, EV-0110].
  - "notification deleted" is logged through a delete intent [confirmed: EV-0110]. Two skeptics decompiled the push builder in jadx's fallback mode and found that it attaches this intent to every push it builds, so a swipe-away is reported [confirmed: EV-0110, from that fallback decompile]. This corrects batch 2, which read the event as never logged.
- **Per ask.** The permission request, and its result: granted, denied, or denied for good, and whether a rationale was due. Each primer, banner and opt-in screen is logged when shown and when tapped [confirmed: EV-0090, EV-0091, EV-0109].
- **Per channel, and for the whole app.** When a channel's importance changes, the app logs which channel was turned on or off [confirmed: EV-0090]. A block of all the app's notifications is logged too, with `is_all_notifications` set [confirmed: EV-0110]. This corrects batch 2's reading that an app-wide block does not show up.
- **The streak alarm.** The whole funnel, from the promotion to ring, stop and skip [confirmed: EV-0091].
- **Re-sends.** `notification_removed_and_resent` and `remove_and_resend_skipped` [confirmed: EV-0091].
- **Never logged.** Five events for local and remote practice notifications are defined but never logged [confirmed: EV-0091].

So Duolingo measures each push from arrival to click or swipe-away, and each ask from showing to answer. It sees opt-outs per channel and for the whole app [inferred from EV-0088 to EV-0091, EV-0110].

## Values the server computes for each user (H-23)

The app fetches per-user values from a features endpoint, `/v1/features` [confirmed: EV-0106, EV-0107]. Two bear on getting a user back.
- **`notification_response_rate_2h`.** For practice pushes, on a phone that supports haptics and while notifications are enabled, a rate of 0.3 or less puts the push on the `_haptic` form of its channel, which vibrates [confirmed: EV-0106, EV-0110]. A group that the code calls AR-WAU (streak 0, last XP 3 to 6 days ago) gets the haptic form for practice and passive-aggressive pushes regardless of the rate, and its rate is not fetched [confirmed: EV-0109, EV-0110]. One more flag gates the fetch and was not resolved [confirmed: EV-0109].
- **The probability of returning tomorrow,** and a predicted 7-day lift from a streak freeze [confirmed: EV-0107, EV-0108, EV-0109].
  - At app open, a five-arm experiment uses them in deciding whether to give a free streak freeze.
  - The thresholds, read as smali (Q-045): the test says yes at a probability of **0.5 or less**, so for the users least likely to come back, with more than 7 days since the last decision (3 in the arm `cooldown`); or, in the model arms, at a predicted lift of at least 0, or at least 0.01 [confirmed: EV-0152]. The decompiled tree printed the comparison the wrong way round, and version 1 of these notes said "above 0.5" from it [EV-0108]. A missing probability makes the test say no [confirmed: EV-0152].
  - That a yes hands a freeze over is our reading of the names: what the callers do with it was not read [inferred from EV-0152]. A user whose hash bucket falls under an override probability for app open takes a separate random path that skips the test, and the value of that probability was not read [inferred from EV-0152; the path is in the Q-045 notes in `workspace/`].
  - The user must have a streak of at least 1, fewer than 2 freezes equipped, and no decision yet that day [confirmed: EV-0108, EV-0110, EV-0152].
  - The arm comes from `retention_android_sf_app_open_cooldown_v8` (CONTROL, OLD_CONTROL, MODEL_0_THRESHOLD, MODEL_1_THRESHOLD, COOLDOWN), and `cooldown` is forced whenever `retention_android_sf_app_open_refactor` is in its experiment [confirmed: EV-0152].
    - OLD_CONTROL and COOLDOWN fetch the probability when it is missing.
    - The model arms read the lift from a saved file, `streak_freeze_optimization_variables_<…>.json`, at the index of the freezes held (0 or 1), from its latest or previous record by the UTC date.
    - CONTROL runs the 0.5 test with a 7-day wait only on a probability its caller passes in, and fetches none.
    - What the callers do with a yes, and so whether CONTROL ever hands a freeze over, was not read [inferred from EV-0152].
  - The probability goes back to Duolingo in sampled events.

Both values are computed on Duolingo's side. Whether the server also uses them to choose what to send and when cannot be seen from the app [inferred from EV-0106, EV-0107]. This checks H-23 (`findings/prior-art.md`).

## What the phone tells the server about the user's day

The streak saver goes out at 22:00 by the user's own clock [published: EV-0042], and the phone can check the day a push is meant for [confirmed: EV-0068, EV-0080]. So the server needs the user's timezone. On the one install we watched, the app brought it up to date twice without being opened.

- **In the code.** In its start-up code the app subscribes a handler to the stream of the logged-in user. Each time that stream emits, at most once in 5 seconds, the handler compares the timezone saved on the user with the phone's own zone. When they differ, it queues a change of the user's `timezone`, a PATCH to `/users/{id}` [confirmed: EV-0125]. Two limits: one step between the comparison and the request did not decompile, and whether the queued request waits for a network condition was not read (EV-0125). Android runs an app's start-up code for every process of the app, so the handler can exist in a process that Android started for the widget, a job or a receiver, with the app never on screen. That is our reading of where the code sits [inferred from EV-0125]. It does not follow that every such process reports the zone: the stream has to emit first.
- **On a device, twice, in both directions, and not at every start.**
  - On 2026-12-02 the test phone's zone changed to GMT at about 19:07, by a fault of the emulator, and the app was never opened [observed: EV-0123]. Android started the app's process three times after that. The first two, at 19:07 and 20:28, queued nothing. The third, at 21:30:35, scheduled the worker for queued requests 0.6 seconds after its start, and the app's saved copy of the user object, which held the old zone at the sign-up, was written one second later with GMT [observed: EV-0123, EV-0128]. So the change took 2 hours 23 minutes to reach the saved user. Why the first two processes did not make it was not read.
  - The two pushes received the next day carry `timezone: GMT` in their payload, the zone the phone had been on [observed: EV-0126]. Which request first told the server was not seen: the widget's request carries the zone too, and the widget refreshed in all three processes [observed: EV-0128].
  - On 2026-12-03 the phone was booted offline with its zone set right again. Within two seconds of its start, the app's process scheduled its worker for queued requests. The phone came online at 20:01:02, and the saved copy written at 20:01:34 held the phone's zone again [observed: EV-0126]. That the queued request was the timezone change is our reading of the code; the queue could also have held older requests [inferred from EV-0125, EV-0126]. The outcome had been written down from the code 16 minutes before the phone came online [observed: EV-0126].
- **The widget's request carries the day too.** It has ten fields, among them the zone, the streak with its dates, the day the app was last opened, the streak freezes held and when the widget was installed [confirmed: EV-0125]. For the one new trial user we watched, about 20 hours after its sign-up, it said a streak of 1 and two freezes held [observed: EV-0123].
- **What follows for timing, as far as it goes.** The server's record of the user's zone follows the phone, within hours on this one emulator, without the app being opened [observed: EV-0123, EV-0126, EV-0128]. That the server then times what it sends by that zone is likely and not shown [inferred from EV-0126]. No send was seen to move: the first push came 24 hours after the lesson whatever the zone, and the second fits a round hour in either zone ("A received push", below). The streak record has a zone field of its own (`updatedTimeZone`), which held the phone's first zone in the copy read on 2026-12-03 [observed: EV-0127]. By its name it is set when the streak is updated, so it probably stayed on that zone while the user record said GMT; the server may count the streak's day by it [inferred from EV-0127]. For our own work it means that a wrong zone on a test phone reaches the server, and has to be ruled out before a send time is read.

## A received push, end to end (Q-043)

Real pushes were read end to end on 2026-12-03, on the one yes install: two practice reminders, their re-posts an hour later, and a streak saver. The two reminders had been sent while the phone was offline, so they arrived together and late, 17 and 3 hours after they were first sent [observed: EV-0126]. The re-posts and the streak saver arrived as they were sent [observed: EV-0129, EV-0131]. Everything in the parts that follow is that one install on that one evening.

### What the server sent

The phone came back online at 20:01:02. Between 11 and 16 seconds later Firebase delivered 12 messages. All were data messages of type `practice`, with normal priority, no collapse key and a lifetime of 28 days [observed: EV-0126]. They were two notifications, each sent six times [observed: EV-0126]:

| | First sent | Sent again after | Title and body | Marked |
|---|---|---|---|---|
| A | 03:07:12 EST on 2026-12-03 | 5, 16, 17, 32 and 80 minutes | "Don’t skip a day 😏" and "Let’s get practicing in Spanish today!" | no extra flag |
| B | 16:52:37 EST the same day | 5, 16, 17, 32 and 80 minutes | "Ready to practice?" and "Dive into your Spanish lesson now!" | `is_churn_prevention_extra` |

- **The first reminder came 24 hours after the lesson, to within two seconds.** The lesson's XP event is stamped 03:07:11 on 2026-12-02, and push A was sent at 03:07:12 the next day [observed: EV-0127]. Duolingo's retention PM gave the delay as 23.5 hours in 2024, as its VP of Growth had in 2017 [published: EV-0042, EV-0043]. This is one first reminder for one new user with one lesson. It cannot tell "24 hours after the last practice" from "at the clock time of yesterday's practice", and it does not show the delay for a learner with a history (Q-055).
- **The server sent each push six times.** Inside each group the messages differ only in their send time, their message id and a `retry_count` that runs from 0 to 5 [observed: EV-0126]. The phone was offline through all of them and could confirm none, and the sends still ended after the sixth, 80 minutes after the first. Both pushes had the same gaps. So this is a schedule of up to five repeats [inferred from EV-0126]. With these two it could not be seen whether a receipt cuts it short. Later that evening three pushes that the phone confirmed were not repeated (below) [observed: EV-0129, EV-0131].
- **The second push was an extra practice reminder.** B's type is `practice`, its words do not mention the streak, and the payload flags it as a churn-prevention extra [observed: EV-0126]. It was sent at 16:52:37 EST, which is 21:52:37 in GMT, the zone the user record held [observed: EV-0126, EV-0127]. What slot that is cannot be told from one day:
  - It is 7 minutes before 17:00 on the phone's own clock, and 17:00 is the reminder time this install stores [observed: EV-0118].
  - It is also 7 minutes before 22:00 in the user record's zone.

  No message of type `streak_saver` was among the 12 [observed: EV-0126]. One came later that evening, at 22:28 on the phone's own clock, with a type, a look and a channel of its own ("Later that evening", below) [observed: EV-0131]. So B was not the streak saver under another name. It was an extra practice reminder, sent to a user with a streak of 1, not extended that day, and two streak freezes [observed: EV-0123, EV-0126].
- **What every payload carried:** 29 keys, seven of them Firebase's own [observed: EV-0126]. Besides the type and the words:
  - the look: an icon URL, a template id, and two layouts for Android 12 and later (`collapsed_payload_12plus`, `expanded_payload_12plus`) with green text and a picture at the end
  - the user as the server saw it: `timezone` (GMT), `num_streak_freezes` (2), `streak_frozen` (false), `streak_earnback_eligible` (false)
  - switches for the phone: `resend_driver` (backend), `stale_notif_condition` (after_two), `notif_grouping_condition` (type), `show_all_notifications`, `in_custom_notif_sound_experiment_arm`
  - tracking: `notification_id`, and a `track` object with the properties of the "received" and the "click" event

  No payload had `intendedReceiveDate`, `client_hint` or `actions` [observed: EV-0126]. So the phone's check of the day a push is meant for ("Push pipeline", above) had nothing to compare.

### What the phone did with them

- **Two channels, created at that moment.** Both are named "Practice Reminder", with default importance and vibration: `id_practice_reminders_v2_haptic` for A, with the sound `right_answer`, and `id_practice_wobble_ding_haptic` for B, with the sound `wobble_ding` [observed: EV-0126]. That is the code's rule at work: the churn-prevention flag picks the wobble-ding channel, and a channel is created with the first notification on it ("Notification channels and groups", above) [confirmed: EV-0072, EV-0073]. Two small gaps: the code calls the default sound da-ding and the phone names the file `right_answer`, which we take to be the same sound; and which of the code's two conditions put this user on the `_haptic` form was not read (EV-0126).
- **That evening the second replaced the first.** A was posted at 20:01:16 under the tag `practice` and id 0, with a group summary, and the phone's log has an alert with sound and vibration for it. One second later, when B arrived, the app cancelled the summary, which took A with it, and posted B under the same tag and id. The log has no alert line for B [observed: EV-0126]; Android muted it as "recently noisy", 0.87 seconds after A's alert, so the pair made one sound [observed: EV-0159]. So the shade never held both. This is one pair of pushes. The fixed tag and id may come from the payload's grouping switch (`notif_grouping_condition: type`), and another value might let two show [inferred from EV-0126].
- **The ten repeats showed nothing.** The phone posted only the first delivery of each notification id [observed: EV-0126]. The code's rule is narrower than "any repeat": it shows nothing for a push whose `notification_id` equals the last one [confirmed: EV-0068, EV-0080]. Here every repeat followed its own first delivery, so this run cannot tell the two rules apart. The reconnect of 2026-12-06 could, and it was the narrower rule ("The rest of that evening", below) [observed: EV-0135].
- **A receipt for each delivery.** The app's receipt worker ran 12 times, and its worker for a shown notification twice, each with success [observed: EV-0126].
- **No follow-up of the phone's own.** The app's follow-up scheduling worker ran once for each of the two notifications. In the same second the app looked up the intents of the one-hour copy and of the late streak saver without creating them, and it set no alarm [observed: EV-0126]. Read as raw instructions since, in jadx's fallback mode (Q-045): a payload whose `resend_driver` is set and is not `client` sends the worker down a branch that only looks up both kinds of copy, without creating them, and cancels any it finds [confirmed: EV-0156]. That is the step seen, and the payload said `backend` [observed: EV-0126]. The copy then came from the server (next part).
- **A clean-up at 04:00.** With the first push the app set the job that expires stale pushes, for 04:00 local [observed: EV-0126], as read in the code [confirmed: EV-0079].
- **How it looked.** One notification: the title "Ready to practice?" and the body in Duolingo's green, a waving Duo at the right, and one button, "Remind me later" [observed: EV-0126].

### One hour later: the server posted it again

- **Two more pushes came at 21:01, this time with the phone online.** Their type is `remove_and_resend_silent`, one for each of the two notification ids [observed: EV-0129]. Each was sent one hour after the phone had reported that id's first delivery as received, to within a second [observed: EV-0129].
- **They carry no words.** Each has 17 keys: the id of the notification to post again, `resend_index: 1`, `has_decorators`, the same switches as before, and tracking fields that mark it silent [observed: EV-0129].
- **The showing notification was taken down and posted again.** For B, which was still in the shade, the app cancelled the notification and posted it again under the same tag and id, on the same channel, with the same words. The phone's log has an alert with sound and vibration for the new post, and the shade showed it as "now" [observed: EV-0129]. For A, which B had replaced an hour before, the app posted nothing [observed: EV-0129].
- **So the one-hour copy is real on this install, and the server drives it.** The install's arm of `notif_port_android_remove_resend_to_backend_v2` is `backend` [observed: EV-0119], the payload of the first pushes said `resend_driver: backend` [observed: EV-0126], and the copy came from the server while the phone's own one-hour scheduler had set nothing [observed: EV-0126, EV-0129]. The reading of that experiment's name ("The arms of two installs", above) is now seen at work on one install.
- **The push started the app.** No process of the app was running; Android started one to deliver the push [observed: EV-0129].
- **No repeat followed.** By 21:07, almost six minutes after they were sent, neither of these two pushes had come again, and at 21:19 the hooks still counted no further delivery. Each of the first two pushes had been sent again after 5, 16 and 17 minutes, while the phone was offline [observed: EV-0126, EV-0129]. The phone had acknowledged these two within four seconds. By 22:23 all five marks of the schedule had passed with no repeat [observed: EV-0131]. That points to a receipt ending the repeats, and the streak saver later that evening fits it (below) [inferred from EV-0129, EV-0131].

### Later that evening: a streak saver, at its own hour

- **At 22:28:34 a push of type `streak_saver` arrived, in the second it was sent** [observed: EV-0131]. It is the first push received at the hour it was meant for. The hour Duolingo names is 22:00 [published: EV-0042]; this one came 28 minutes after it. The user held two streak freezes, and the payload says so (`num_streak_freezes: 2`) [observed: EV-0131]. So on this one evening a held freeze did not hold the streak saver back (H-14).
- **What it carried.** 27 keys: the title "Your streak is in danger!" and the body "Complete a lesson now to keep your 1 day streak alive"; `client_hint: streak_saver_live`; a `timer` with the words "Do a lesson!" that runs out at 00:00; two layouts in red, with a picture named `duo_walking_on_fire` and an animation named `terminator_duo`; normal priority, and the same lifetime of 28 days as the reminders [observed: EV-0131].
- **How it looked.** Expanded in the shade: a red countdown to midnight (1:29:42 at 22:30:16), the words "Do a lesson!", a dark red Duo with an angry face, and one button, "Save Streak". The title and the body are in the notification's record and were not on that view [observed: EV-0131].
- **What the phone did.** It created a channel for it, "Streak Saver" (`id_streak_saver_wobble_ding_haptic`), with high importance [observed: EV-0131], as the code says for this type [confirmed: EV-0072]. The phone's log has an alert with sound and vibration. The practice reminder stayed beside it: two notifications of different types showed together, where two of the same type had replaced each other. The app also set the icon's midnight check anew, for 00:45:30. It looked up its one-hour copy and its 23:50 copy without creating them and set no alarm for either [observed: EV-0131].
- **Its button opens the app.** By the phone's record, "Save Streak" starts an activity, and among the intents the app created is a pair for the launch activity with the action `streak_saver_cta` [observed: EV-0131]. The reminder's "Remind me later" started a service instead.
- **It was not sent again.** Six minutes later no repeat had come; the phone's receipt had gone out within a second [observed: EV-0131]. With the two re-posts before it, that makes three acknowledged pushes without a repeat, against two unacknowledged ones with five repeats each. So a receipt very probably ends the repeats [inferred from EV-0126, EV-0129, EV-0131].
- **What this settles about the evening, and what it leaves open.** The streak saver has its own type, and the practice push of 16:52 was something else: an extra reminder flagged churn prevention. No streak saver had been sent during the hours in which the user record said GMT: this one carries a lifetime of 28 days, so Firebase would have kept an earlier one, and none came at the reconnect [observed: EV-0126, EV-0131]. It came on the evening of the phone's own zone, the zone the streak's record had named all along [observed: EV-0127, EV-0131]. Whether the server times it by the streak's zone or by the zone it holds at that moment cannot be told, because by 22:28 both were the same [inferred from EV-0127, EV-0131]. And why 22:28 and not 22:00 is open: one evening does not show whether that is a spread across users, a queue, or this user's own minute (Q-055). It was not this user's own minute: on the next two evenings the streak saver was sent at 20:03:33, two minutes after that day's reminder [observed: EV-0134].

### The rest of that evening, and three more days read in one reconnect (Q-055)

Everything here is the same one install. The first two points are the last two hours of the watch of 2026-12-03 [observed: EV-0132]. The others are one reconnect on 2026-12-06, from 21:10:45 to 21:23:39, after the emulator had been off for almost three days: Firebase handed over 53 messages in five seconds, each with the time it was sent [observed: EV-0134]. What the server sent on which day, set against the simulator, is in `findings/longitudinal/README.md` ("Real sends to our own install"). The app was not opened and nothing was tapped.

- **The streak saver got the server's one-hour copy too.** At 23:28:35, one hour and one second after the phone had received the streak saver, a `remove_and_resend_silent` came for it, and the app posted the streak saver again under the same tag and id [observed: EV-0132]. By Android's own log the app cancelled the entry and posted a new one, which buzzed and beeped as the first post had; after each of the two posts the entry was visible for 5.8 seconds from one second on, which we read as a heads-up (no screenshot was taken in those seconds) [observed: EV-0159; the heads-up inferred]. Nothing was posted at 23:50, the minute of the phone's own last streak saver; this install is control for that [observed: EV-0119, EV-0132].
- **The streak saver leaves the shade at midnight.** Its record carried a timeout of 1 hour 31 minutes 25 seconds from the post at 22:28:35, which ends at midnight, and both of its entries were gone at the watcher's first read after midnight. The reminder's timeout is two days [observed: EV-0132]. The copy posted at 23:28:35 carried the same length, which from then would have run to 01:00 [observed: EV-0132]. Android's own log shows how it left: at 00:00:00.070 the group summary, which had not been posted again, was cancelled by its timeout, and the copy went with it in the same tenth of a second, as a child of a cancelled summary. The log has no cancel by the app at that minute [observed: EV-0159]. One evening, one install.
- **Nine notifications in 53 messages.** Seven of type `practice` and two of type `streak_saver`. Eight had been sent six times and the last one five times, all with a lifetime of 28 days and the switches of 2026-12-03 [observed: EV-0134]. New in the payloads:
  - a `communication` object on four practice pushes, with a name and an avatar URL, which shapes the push as a message from a sender
  - the streak saver's `timer` words, which follow the freezes held: "Do a lesson!" with two [observed: EV-0131], "Don't use your last Streak Freeze" with one, "0 Streak Freezes left" with none
  - `streak_frozen: true` on the pushes of 12-04 and 12-05, after a freeze had covered the day before
- **The phone drops a repeat only when it follows itself.** The code shows nothing for a push whose `notification_id` equals the last one [confirmed: EV-0068, EV-0080], and the first reconnect could not tell that from "any repeat". This one could. A delivery was posted unless the delivery just before it, of either type, carried the same id. Six sends in a row gave one post. The 20:01 reminder and the 20:03 streak saver of one evening follow the same schedule two minutes apart, so their sends arrived interleaved, and each of the four was posted five times. In all the app posted 27 notifications in five seconds [observed: EV-0135]. Whether each one made a sound was not observed: the emulator runs without audio.
- **A receipt for every delivery, shown or not.** The receipt worker ran 53 times and the worker for a shown notification 27 times, each with success [observed: EV-0135]. The last reminder had been sent five times before the phone connected. Its sixth send, due eleven minutes after the receipt, did not come while the phone stayed online [observed: EV-0134]. That is the fifth confirmed push without a repeat, and the first whose repeats were cut off part-way.
- **The channel rule held for all nine.** The code puts a practice push on the wobble-ding channel when the payload flags churn prevention or a frozen streak ("Notification channels and groups", above) [confirmed: EV-0072, EV-0073]. The four flagged pushes went there, and so did the two unflagged reminders of 12-04 and 12-05, which carry `streak_frozen: true`. The last one, with neither, went to the plain Practice Reminder channel [observed: EV-0134, EV-0135]. So the frozen-streak half of the rule is now seen at work as well.
- **Nothing of the phone's own, again.** The follow-up scheduling worker ran 26 times. The hooks saw no job with a delay of an hour, and no alarm except the icon's [observed: EV-0135].
- **What stayed in the shade** (at 21:16) [observed: EV-0135]:
  - The last reminder, as a message: "Lily · Duolingo · 5m", the text "You still doing this?", the character's avatar with a small Duolingo mark, and the button "Remind me later". Its record uses Android's messaging style with a person as the sender.
  - The streak saver that the server had sent the evening before, at 20:03 on 12-05: a red countdown (2:43:40), "0 Streak Freezes left" and a dark red Duo. The app gave it a timeout that ends at 23:59:59 on 12-06. So the phone counted down to a midnight one day after the one the push was sent for, on a day whose own payloads say the streak is no longer frozen and no freeze is left [observed: EV-0134].
- **The phone's own picture of the user was three days old.** The app's saved user was last written at 20:01:34 on 12-03 and was not written in 13 minutes online: a streak of 1 and two freezes. The launcher icon was still the streak saver's alarm clock of 12-03 [observed: EV-0135]. The app posts what the server sends without checking it against the day; the payloads carried no intended day to check ("What the server sent", above) [inferred from EV-0126, EV-0134, EV-0135].
- **At boot, before any network,** the app ran its worker that expires stale pushes and five icon workers, and set icon checks for 00:35:30 and 00:39:30 [observed: EV-0135]. What `stale_notif_condition: after_two` asks of that worker is still unread: the key is not in the decompiled code, where the worker cancels what was posted more than 48 hours before [confirmed: EV-0138].

### What a tap, a swipe and the button would do

These are read from the intents the app created as it built each notification, set beside what the phone's record says of the posted one: its tap starts an activity, its swipe and its button each start a service [observed: EV-0126]. Which created intent belongs to which is matched by content, not by an id, so the matching is ours [inferred from EV-0126]. Nothing was tapped: a tap opens the app, and this install is being watched as a user who stays away (Q-055).

- **A tap.** The only activity intent the app created is a pair: the app's launch activity, with a small trampoline activity on top of it. The trampoline gets the type (`practice`), the notification's id, the time it was shown and its template. The launch activity gets the type and a flag that the user came in through a notification. Neither carries a link.
- **A swipe.** One service intent carries the same ids and `handle_delete`: a proxy service, so a dismissal is reported.
- **"Remind me later".** Two service intents carry it. One goes to the app's notification service with the action `REMIND_LATER`, the title and the body. The other goes to the same proxy service with the type `practice_remind_me_later` and wraps the first. That the button fires the proxy, which reports the tap and passes the first one on, is our reading of that wrapping. Either way the button starts a service and no activity.

### A tap on the reminder, made offline (Q-050)

One tap, on 2026-12-08, on this install as the snapshot of 22:07 on 2026-12-03 holds it: the reminder "Ready to practice?" in the shade, the network off, the clock the snapshot's own [observed: EV-0148]. It is one tap on one install.

- **The pair is what the tap starts.** Android started the launch activity in a new, cleared task and the trampoline on top of it with the action `practice` [observed: EV-0148]. That is the pair read from the intents above [inferred from EV-0126].
- **Then the app starts a lesson by itself.** The trampoline closed itself after 0.65 seconds. 2.0 seconds after the tap, with no further touch, the app started its lesson screen (`SessionActivity`) [observed: EV-0148]. So a tap on this reminder leads into a lesson and not onto the home screen [inferred from EV-0148: one tap, offline].
- **Offline the lesson closed at once.** The lesson screen finished itself 0.33 seconds after it was drawn and left the home path under a bar "YOU ARE OFFLINE". A tap on the path's current lesson gave "Go online to take this lesson" [observed: EV-0148]. Which lesson a tap opens with a network was not seen.
- **The shade emptied.** Android cancelled the reminder at the click and its group's summary 0.6 seconds later. The app posted nothing [observed: EV-0148].
- **The icon stayed.** The streak-saver icon was still on after this open without a lesson. The app set the icon's alarm anew, for 00:50:30 where it had been 00:59:30, and set an alarm of its own for the widget [observed: EV-0148].

### Against the simulator

The simulator's side of this table is simulated, from its rules; the other side is the one install [observed: EV-0124, EV-0126, EV-0127, EV-0129, EV-0130, EV-0131].

| The simulator has, for this install | Seen |
|---|---|
| the first reminder 23.5 hours after the lesson, at about 02:37 | sent at 03:07:12, 24 hours after it |
| the icon checked at 12:00, 18:00 and 21:00 | at 19:26 the icon of the 18:00 row; the 21:00 check ran at 21:09:01 and set the streak-saver icon; the next check set for 00:59:30 |
| a streak saver at 22:00 | a streak saver at 22:28:34 on the phone's clock, received live [observed: EV-0131] |
| nothing else from the server that day | a second practice push, flagged churn prevention, at 16:52 US Eastern, the Mac's zone (the phone was off), which was 21:52 in the zone the user record then held [observed: EV-0126; the phone off: EV-0123, EV-0124] |
| no one-hour copy for a control install | none set by the phone; the server sent one, and the showing reminder was posted again an hour after its delivery [observed: EV-0129] |

The simulator has the day's shape right for this one install: a reminder, the icon's steps, a streak saver in the late evening. Four things differ: the delay before the first reminder (24 hours, not 23.5), the streak saver's minute (22:28, not 22:00), the one-hour copy, which the simulator ties to an arm of the phone and which came from the server, and the extra practice push, for which it has no rule (Q-055). The three days after it, read from Firebase's queue, are compared in `findings/longitudinal/README.md`: there the reminder and the streak saver both left the hours the simulator gives them [observed: EV-0134].

### Before the first push

- **Nine hours after the sign-up, nothing had come.** The yes install's lesson ended about 03:07 on 2026-12-02, and the emulator was off from about 03:30 [observed: EV-0117]. It was booted at 12:06:53, online and on the real clock, and stayed up for about 10 minutes. In that time nothing was posted, nothing that Firebase might have queued was delivered, and the app still had no channel [observed: EV-0120]. This is one install watched for 10 minutes. It says nothing about the first reminder, which the simulator expects at about 02:37 the next night (Q-055).
- **Five hours online across 17:00 on the day of the lesson, and nothing came.** The same install was booted again at 12:34 on 2026-12-02 and stayed online, on the real clock and never opened, until the read at 17:35. The app posted nothing, the hooks saw no delivery from Firebase, and the app still had no channel [observed: EV-0122]. The phone could have received a push: at 17:35 Google Play services held its connection to Firebase's servers, and the app's Firebase settings held one token entry from the sign-up [observed: EV-0122]. Three limits. The hooks were down for an hour (about 13:18 to 14:18), and for that hour only the phone's log was read. The Mac slept twice for a few minutes. And 17:00 is the reminder time the install stores [observed: EV-0118], but the day already had a lesson, so this window does not test a reminder on a day without one. With smart scheduling on, as this install has it [observed: EV-0118], the simulator expects the first reminder 23.5 hours after the lesson, at about 02:37 on 2026-12-03 (Q-055).
- **The rest of that evening, to 23:24, and still nothing.** The install stayed online until 23:24 on 2026-12-02. The app posted nothing and the hooks saw no delivery [observed: EV-0123]. Two limits: the hooks were off from 17:43 to 18:09, and from about 19:07 the test phone was on GMT, which the app passed on ("What the phone tells the server about the user's day", above) [observed: EV-0123].
- **Then 20 hours that nobody watched.** The emulator's process ended at 23:24, and the phone was booted again at 19:23 on 2026-12-03 [observed: EV-0123, EV-0124]. The hour for which the simulator has the first reminder, about 02:37 on 2026-12-03, lies in that gap (Q-055). What the server sent in those hours was read when the phone came back online, because Firebase had kept it (above).
- **The restart cost the install six of its seven alarms.** At the end of the walk it held seven [observed: EV-0117]. About eight minutes after the boot broadcast had been delivered it held one, the `UNEXTENDED_STREAK_APP_ICON_UPDATE` alarm, set again for another minute after midnight: 00:43:30, where the walk had 00:16:30. The five `UNHINGED_APP_ICON_UPDATE` alarms and the widget's refresh alarm were not set again [observed: EV-0120]. Whether the next app open sets them again was not tried. For the clock run it means: advance the clock from a snapshot, never across a restart (Q-042).
- **The app runs after a boot without being opened.** Android started its process five seconds after the boot, to deliver a broadcast to the streak widget [observed: EV-0120].
- **Still no reminder of the phone's own.** The pending WorkManager work was the same five workers as right after the sign-up: two clean-ups, the calendar events, the recommendation hints and the speech upload [observed: EV-0117, EV-0120].

### The rig

Each part only reads [observed: EV-0120 for what was tested first, EV-0126 for the pushes it caught]:
- `scripts/harvest-watch.sh` checks the posted notifications once a minute and records a filtered logcat. It powers the emulator off cleanly when the Mac's battery or disk runs low. It ended at the first notification, as built; since then it notes every change of the app's notifications and goes on.
- `scripts/frida/observe-spawn.py` keeps the observe-only hooks of `notify-observe.js` on every process of the app, including one that a push wakes. The hooks log the delivery's extras (the payload), each channel as it is created, each notification as it is posted, each alarm and job as it is set, the launcher alias the app enables, and the intent inside every PendingIntent it creates, which is how a tap was read without tapping.
- The build renames Firebase's own methods, so the hooks sit on the names that cannot change: the manifest's receiver for the delivery, and the message's constructor [observed: EV-0120].
- After time offline the phone is booted with its network held back, so that the hooks are attached before Firebase delivers what it kept (`docs/03-environment.md`). That is how the 12 messages were caught [observed: EV-0126].

Not seen yet: a tap itself and the screen it lands on; a practice reminder at the hour it was meant for; what the streak saver's countdown does at midnight, and whether the server posts a streak saver again after an hour or at 23:50; a streak freeze being used; and what comes on the days that follow (Q-055).

## The phone by itself, three days offline: the clock-run pilot (Q-042)

One run on 2026-12-06, on the one yes install: a streak of 1 from 2026-12-02, two freezes held, no lesson since, never opened since the sign-up. It started from the snapshot saved at 22:07 on 2026-12-03. **The network was off from the first second to the last, and the clock was not the real one.** The snapshot came up 3 days and 32 minutes behind real time and was moved forward in eleven hops to 22:00 on 2026-12-06, in 14 minutes of real time [observed: EV-0136]. Nothing here says what the server sends. It says what the phone does when no server speaks to it.

### What makes a schedule fire when the clock is moved

- **The app hears a clock move.** Android broadcasts the time change, and the app has a receiver of its own for it, `StreakAlarmReceiver`. In ten of the eleven hops Android started a new process of the app for that receiver [observed: EV-0136]. The manifest lists the time change in the receiver's filter, beside a zone change, a boot, an app update and a change of the exact-alarm permission; what the receiver then does did not decompile [confirmed: EV-0140]. A night on a real clock has no time change, so each hop adds a start of the app that the real night would not have had at that minute [inferred from EV-0136].
- **WorkManager's jobs follow the hop without a forced run, when the process is new.** At each process start WorkManager scheduled its unfinished work again, with delays counted from the new clock. A job past its due time then ran within a second: the hourly calendar job after a 17-minute hop, and the stale-push job at 04:00:06 after a hop to 04:00:05 [observed: EV-0136]. In the one hop where the app's process had survived from the hop before, no job was scheduled again [observed: EV-0136]. So `scripts/clock-run.sh` drops the app's cached process before each hop, the way Android drops one (`am kill`, never a force-stop). The forced run the plan had expected to need (`cmd jobscheduler run`) was not needed [observed: EV-0136].
- **An inexact alarm does not fire on a hop past its time. It fires on a hop past the end of its window.** The icon's alarm is inexact, with a window of one hour [observed: EV-0124, EV-0136]. Five seconds past its time it stayed pending for the 2 minutes 46 seconds we waited [observed: EV-0136]. One second past the window's end Android delivered it at once, and the six icon alarms after it the same way [observed: EV-0136]. So in this run each icon check ran one hour after its set time, the last minute at which a real phone could run it. On the real evening Android had delivered the same alarm eight and a half minutes into its window [observed: EV-0130].
- **What counts time since boot does not move.** The posted reminder carries a timeout of two days [observed: EV-0132, EV-0136], and it was still posted when the clock stood 2 days 5 hours 43 minutes after its post [observed: EV-0136]. Our reading is that Android counts a notification's timeout in time since boot, which a hop does not move [inferred from EV-0136]. A clock run therefore never shows a notification leaving by its timeout.
- **No exact alarm was in the run.** This install has none: it is control for the streak alarm and for the phone's own re-send (EV-0119). An exact alarm has no window, so it should fire on a hop past its time; that is not shown [inferred from EV-0136].

- **The control: the same alarm, left to Android.** From the same snapshot the clock was stopped five seconds past the alarm's time, inside its window. The alarm stayed pending through 8 minutes of real time. Then the clock was set to one minute before the window's end and left alone, and Android delivered the alarm in the second the window ended [observed: EV-0141]. The app did what it had done in the first run: a frozen icon of the same set (`StreakFrozenLauncher1FrozenFace` in the control, `StreakFrozenLauncher3FrozenFace` in the first run), the same next check at 21:00:30 and the same two workers [observed: EV-0137, EV-0141]. So on this one alarm a hop past the window's end and Android's own delivery at the window's end gave the same result. A delivery in the middle of a window was seen only on the real evening (EV-0130).

### What the phone did in three days without a server

The app posted no notification and created no channel [observed: EV-0137]. Every notification this install has shown followed a delivery from the server [observed: EV-0126, EV-0129, EV-0131, EV-0135]. What the phone did by itself was the icon, the widget and one clean-up.

| Check set for | Alias the app enabled | On screen, where captured | Next check the app set |
|---|---|---|---|
| 00:59:30 on 12-04, the night after the missed day | `StreakFrozenLauncher3FrozenFace` | 04:01: the icon is Duo's face in ice, named "Duolingo🥶". The widget is a blue card: a frozen flame with a red exclamation mark, the number 1, "Save your streak!", a Duo of ice. | 21:00:30 |
| 21:00:30 on 12-04 | `StreakSaverLauncherInterrobang` | not captured | 00:54:30 |
| 00:54:30 on 12-05 | `InactiveDarkLauncherLightBulb` | not captured | 21:00:30 |
| 21:00:30 on 12-05 | `StreakSaverLauncherEmojiQuestionMark` | 22:01: a Duo face going from green to red, with glowing red eyes, named "Duolingo❓". The widget is a dark red card: the flame, the number 1, "Save your streak!", an angry red Duo. | 00:44:30 |
| 00:44:30 on 12-06 | none: every launcher component back to its default | 01:45: a yellow Duo with wide sparkling eyes and lightning bolts, named "Duolingo". The widget has no number and says "Ignoring me?" over a sweating Duo holding a cup. | 21:00:30, twice: the usual alarm and a new one, `LOST_STREAK_APP_ICON_UPDATE` |
| 21:00:30 on 12-06 | `StreakSaverLauncher6ExclamationMarks` | 22:01: the red-eyed face again, named "Duolingo‼️". The widget says "Ignoring me?" with a crack across the card. | 00:07:30, and 00:29:30 under a new tag, `FLAKY_USER_MIDNIGHT_APP_ICON_UPDATE` |

All rows [observed: EV-0137]. Each check was `UnextendedStreakAppIconUpdateWorker` followed by the widget's `RefreshWidgetWorker`, the pair seen on the real evening [observed: EV-0130, EV-0137]. At the last one a third worker ran, `FlakyUserAppIconUpdateWorker` [observed: EV-0137].

- **The icon and the widget went on without a server, and dropped the streak on the server's night.** With no word from the server the phone showed a frozen icon and a frozen widget on the first night. It went back to a streak-saver icon at 21:00 on the two evenings that followed, with the widget still counting 1 on the second. On the third night it reset the icon, dropped the number from the widget and set a lost-streak alarm [observed: EV-0137]. The server's pushes to this same install named two freezes on 12-03, one on 12-04 and none on 12-05, and flagged the streak as frozen on 12-04 and 12-05 and no longer on 12-06 [observed: EV-0131, EV-0134]. So what the phone showed offline stopped counting the streak on the night the server's flag ended [inferred from EV-0134, EV-0137]. A push for a used freeze or a lost streak never came to this install (EV-0134); the icon and the widget are where the user was told.
- **How the phone knew is open.** The saved user held two freezes (EV-0123). One readable method of the phone's streak record returns 0 once today is more than one day past the streak's last day, and it has no term for freezes [confirmed: EV-0139]. By that method alone the streak would have read 0 from the first night; the device showed a frozen icon that night and a count of 1 until the second evening [observed: EV-0137]. The method that picks the icon did not decompile (EV-0139), so which record the check reads was not seen (Q-045). The run of 2026-12-07 read the saved files: the saved user kept its two freezes and no file marked a day as frozen, so the phone did the count by itself ("The widget, day by day", below) [inferred from EV-0146].
- **The widget needs no network at the moment it changes.** It changed four times offline: frozen, red, "Ignoring me?", and the same with a crack [observed: EV-0137]. Two readings fit, and the run cannot tell them apart. The phone may work the picture out from its own copy of the user. Or the server's last answer, from an endpoint that is named a timeline (EV-0125), may already have held the pictures for the coming days, and the phone plays them by its clock [inferred from EV-0125, EV-0137]. The run of 2026-12-07 found both: a saved timeline of cards from the server that ran out on the first night, and after it cards the phone built from its own saved data [inferred from EV-0143, EV-0146].
- **The icon table held, and the code behind the new steps was read afterwards.**
  - The frozen icon before 21:00 with the next check at 21:00, the streak-saver icons from 21:00 and the minute drawn after midnight are the code's table ("The home-screen icon", above) [observed: EV-0137].
  - The "inactive" icon of the second morning comes from the pool the code keeps for a streak of 0: five designs to start with, more or fewer by two experiments, the least shown first, and a random name where emoji names apply. The dark design's other name is the light bulb, which is the alias the device showed [confirmed: EV-0139]. That fits the readable streak method, which reads 0 by then; it does not fit the streak-saver icon and the count of 1 of that same evening [observed: EV-0137].
  - The alarm `LOST_STREAK_APP_ICON_UPDATE` is set for 21:00 and starts `FlakyUserAppIconUpdateWorker`. `FLAKY_USER_MIDNIGHT_APP_ICON_UPDATE` is set for a random minute after midnight and starts that worker and then the one for the "unhinged" icons [confirmed: EV-0139]. What the worker picks, for how many days, and what makes a user "flaky" did not decompile (EV-0139). On the device its first run came with a streak-saver icon [observed: EV-0137].
  - With every alias back to default the launcher shows this build's standard icon, which is the yellow one: its resources are named "electrified" [confirmed: EV-0140].
- **The phone clears an old notification itself, after 48 hours.** The stale-push job ran at 04:00 on the first two mornings and left the reminder, then 7 and 31 hours after its last post [observed: EV-0137]. At its third run the app cancelled the reminder's group summary in the same second, and the reminder went with it [observed: EV-0137]. In the code, each run of that worker reads the notifications the app has showing and cancels every one that was posted more than 48 hours before, whatever its type; it cancels a group's summary once every member of the group is that old [confirmed: EV-0138]. The push had carried `stale_notif_condition: after_two` [observed: EV-0126], but neither that key nor its value is in the decompiled code, where the 48 hours are fixed (EV-0138). Two limits. No cancel call is hooked, so on the device the worker is named by the second it ran in. And in this run the third job ran at 22:00, because the hop crossed 04:00; on a real clock it would have run at 04:00 on 2026-12-06, 55 hours after the reminder's last post [inferred from EV-0137, EV-0138].

### Limits of this run

- One install, one run and one control. Each alias is one draw from its pool.
- The phone's copy of the user never changed, and no server was asked. A phone that is online would have had its user refreshed, and its pushes.
- Each icon check ran at the end of its window, an hour after its set time.
- Not tried in this run: a tap on the reminder, the no install and an exact alarm. The days past the third are the next section; the tap and the no install came on 2026-12-08 ("A tap on the reminder, made offline", "The phone by itself after a tap, and on the install that said no"). An exact alarm waits for Q-046.

## The phone by itself, a month offline: the lapse to day 30, then one open (Q-050)

One run on 2026-12-07, on the same install and from the same snapshot as the pilot. **The network was off from the first second to the last, and the clock was not the real one.** The clock was moved from 22:07 on 2026-12-03 to 04:02 on 2027-01-02 in 41 hops and 17 minutes of real time, and every stop was named by the stepper from the app's own alarms and jobs [observed: EV-0145]. Then the app was opened once, and the clock was moved on to 2027-01-10 in 23 more hops [observed: EV-0147]. As in the pilot, each icon check ran at the end of its window, an hour after its set time [observed: EV-0145]. Nothing here says what the server sends.

### Thirty days without a lesson

- **The phone posted nothing in 30 days.** No notification and no channel [observed: EV-0145]. On this install, whatever reached the shade followed a push [observed: EV-0126, EV-0135, EV-0145]. The install is control for the streak alarm and for the phone's own re-send [observed: EV-0119], so this says nothing about those arms.
- **The first three nights repeated the pilot, with other draws from the same pools.** A frozen icon after the first midnight (`StreakFrozenLauncher3ExclamationMarks`; the pilot drew `StreakFrozenLauncher3FrozenFace`), streak-saver icons at the two 21:00 checks (`StreakSaverLauncherSiren`, `StreakSaverLauncher2Eyes`), an inactive icon after the second midnight (`InactiveBoneLauncherBone`; the pilot drew the light bulb), and after the third midnight every alias back to default with a lost-streak alarm beside the usual one [observed: EV-0137, EV-0145].
- **A lost streak got three evenings of its own.** On 12-06, 12-07 and 12-08 the 21:00 check ran `FlakyUserAppIconUpdateWorker` with the usual two workers and enabled a streak-saver alias (`Interrobang`, `3Hourglass`, `6Eyes`): the icons of a streak at risk, for a streak that was gone [observed: EV-0145]. Each of those checks set two alarms for two different minutes after midnight, `UNEXTENDED_STREAK_APP_ICON_UPDATE` and `FLAKY_USER_MIDNIGHT_APP_ICON_UPDATE`. Both were delivered together, the worker for the "unhinged" icons ran with them, and the icon went back to default [observed: EV-0145].
- **Then the phone went quiet.** The check after the midnight of 12-09, seven days after the lesson, set no alarm. From there to day 30 the app held none, in 25 daily dumps [observed: EV-0145]. Which condition makes a check set no next alarm was in methods that did not decompile [confirmed: EV-0144]; read since as raw instructions, it is the sixth day after the app last came to the foreground, or after the last day the streak was extended [confirmed: EV-0157]. The earlier reading of the code, "within 6 days of the last activity" [inferred from EV-0109], fits what the device did, here and after the open below [observed: EV-0145, EV-0147].
- **No "unhinged" timer was set.** The reading above has timers of 1, 3 and 7 days that restart whenever an inactive icon is set [inferred from EV-0109]. In this run an inactive alias was set on 12-05, and no `UNHINGED_APP_ICON_UPDATE` alarm was in any of the 42 dumps. The worker for those icons ran three times, started by the alarm after midnight, and each time the icon was left at default [observed: EV-0145]. What that worker decides is in the same unread methods [confirmed: EV-0144].
- **The clean-up ran at its own hour.** `ExpireStalePushesWorker` ran once a day, 30 times. At its third run, 04:00:17 on 12-06, Android's event log has the app's cancel of the reminder's group summary, and the reminder left with its group, 55 hours after its last post. At 7 and at 31 hours it had stayed [observed: EV-0145]. That is consistent with the code's 48 hours [confirmed: EV-0138] at the job's own hour, which the pilot's last hop had crossed [observed: EV-0137]; since the job runs once a day, any cutoff between 31 and 55 hours fits the device as well [inferred from EV-0138, EV-0145]. Each run is due 24 hours after the one before, so the job crept from 04:00:06 to 04:02 over the 30 days [observed: EV-0145].
- **Every hop started the app.** A process of the app started at each of the 41 hops [observed: EV-0145], as in the pilot.

### The widget, day by day

The card was rebuilt at each icon check. The extras of the launch intent the app builds for it name a copy, a picture and a state, and each dump's screenshot shows the card [observed: EV-0146].

| Device clock | Copy id / picture / state | On the card |
|---|---|---|
| 22:08 on 12-03 (the snapshot) | not captured | red, a flame with "!", 1, "Do! Your! Spanish!" |
| 01:59 on 12-04 | `unfreeze_your_streak` / `streak_frozen` / `streak_frozen` | icy blue, a frozen flame, 1, "Unfreeze your streak!" |
| 22:00 on 12-04 | `dont_forget_me` / `chasing_v3` / `before_midnight_v3` | dark red, 1, "Don't forget me…" |
| 01:36 on 12-05 | `no_streak_freezes` / `blizzard` / `streak_frozen` | blue, "No streak freezes!", no number |
| 22:00 on 12-05 | `now_or_never` / `uno` / `before_midnight_v3` | dark purple, 1, "Now or never!" |
| 01:36 on 12-06 | `hello` / `anime_v3` / `no_streak` | pink, "Hello?", no number |
| 22:00 on 12-06 | the same, with `widget_crack=large_crack` | the same card with a crack across it |
| 01:05 on 12-07 | `abandoned` / `raining` / `no_streak`, 5 days | "5 days abandoned", a crying Duo in the rain |
| 01:20 on 12-08 | `come_back_to_duo` / `spotlight_v3` / `no_streak` | "Come back to Duo!", a slumped Duo in a spotlight |
| 01:16 on 12-09 | `without_you` / `coffee` / `no_streak`, 1 week | "1 week without you" |

All rows [observed: EV-0146]. On 12-07 and 12-08 the 22:00 build added the crack to the card of that morning [observed: EV-0146].

- **The widget is where the days away are counted.** After the streak was gone the card said "5 days abandoned" and "1 week without you" [observed: EV-0146], and later "33 days without you" and "37 days waiting for you" [observed: EV-0147]. No push told this user that the streak had ended (EV-0134).
- **The rule is in the code, and it has no end.** The count is the number of days since the streak was last extended. It is shown in weeks when that number divides by 7, and in days when it divides by 5, is 3, or is odd and above 3. On the other days the card has no count: a picture from the pool for an inactive user, with words of its own. A count draws its words at random from six: "abandoned", "ghosted by you", "since you left me", "without you", "without {course}" and one with the user's first name, which falls back to "missing you". Nothing in the rule stops at any number [confirmed: EV-0142]. The device fits the count on days 4 and 6 (no count), 5, 7, 31, 33 and 37 [observed: EV-0146, EV-0147]. The words do not all fit: on day 37 the card said "waiting for you" (`waiting_for_you`), which is not among the six, so the pool we read is incomplete [observed: EV-0147]. One card did not follow the count alone: on day 35 the hooks have a chess card, `try_chess`, where the count would give five weeks; why was not read [observed: EV-0147].
- **The crack comes by the hour,** on cards without a streak only: none before 12:00, small from 12:00, medium from 16:00, large from 20:00 [confirmed: EV-0142]. The run's builds were after midnight and at 22:00, and the large crack was on the 22:00 ones [observed: EV-0146].
- **What rebuilds the card.** Android's own widget update does: each one starts the refresh worker, and so does an alarm of the app's own, `APPWIDGET_UPDATE_REQUESTED` [confirmed: EV-0143]. The provider asks Android for an update every hour, and the icon's checks rebuilt the card too [observed: EV-0146]. The app's own alarm was set by the open below, for a minute after midnight [observed: EV-0147].
- **A limit of the method, found in this run.** Android's hourly update counts time since boot, which a hop does not move. So after the last icon check the card stayed at "1 week without you" to day 30 in the screenshots. That is the run's artifact, not the phone's rule. Given the update once by hand on day 31, still offline, the app built a new card in the same second: `missing_you`, 31 days, Duo's face pressed against the card [observed: EV-0146]. On a real phone the card would be rebuilt about every hour [inferred from EV-0143, EV-0146], as the refresh worker's hourly runs on the real evening suggest [observed: EV-0128].
- **Who decides the card: open.** The app had saved a file from the server, written at 22:47:59 on 12-02: a timeline for the small and the medium widget with 27 timed entries across the two sizes, each with its layout, copy, picture and state, and an expiry stamp of 2026-12-04T03:05:32 with no zone [observed: EV-0146]. Read as UTC it ran out at 22:05 on 12-03, before the run began; read as local time, at 03:05 on 12-04, after the first night's card. The card builder that could be read takes what the phone has saved: the user, the streak with its dates, the XP summaries, the last card and the clock. It reads no list of cards from the server [confirmed: EV-0143]. No reader of the saved timeline was found, so the phone may build every card itself and never play the timeline, or play it until it runs out [inferred from EV-0143, EV-0146]. The pilot's two readings both stay open.
- **How the phone knew of the freezes.** Its saved user said two freezes at the end of the run as at the start, and was never rewritten; of the three saved files read (the user, the XP summaries, the streak), none marked a day as frozen [observed: EV-0146]. Yet the card said "Unfreeze your streak!" on the first night, "No streak freezes!" on the second and showed no streak from the third [observed: EV-0146]. One reading is that the phone sets the freezes it holds against the days missed, by itself [inferred from EV-0146]. Others are not ruled out: stores that were not read (the app's datastore files, the widget's state), a repaired-streak override in the icon's decider (EV-0157), and, if the timeline's stamp is local time, the server's timeline for the first night [inferred from EV-0146, EV-0157]. The server's pushes went from two freezes to one to none over the same days, but said none only from 20:01 on 12-05, after the card had said none at 01:36 (EV-0126, EV-0134). The code that could be read asks for other inputs, a frozen flag in the XP summaries and a freeze count of 0 [confirmed: EV-0142], and the files read hold neither [observed: EV-0146]. So the step that does this is still unread (Q-045).

### One open on day 31

After 24 days without an alarm the app was opened once from the launcher, still offline, and nothing was tapped [observed: EV-0147].

- **The first screen** was a full-page Duo with the line "Am I dreaming? You came back!" and one button, "LET'S GO!" [observed: EV-0147]. The phone had no network, so the app chose that screen by itself [inferred from EV-0147].
- **The open re-armed the icon.** A minute later the app held a lost-streak alarm for 21:00:30 that day and the widget's own alarm for 00:37 the next day, and the widget said "Ready to start learning?" [observed: EV-0147].
- **The icon then ran for seven evenings and stopped again.** From 01-02 to 01-08 each 21:00 check enabled a streak-saver alias and each check after midnight set the icon back to default. The check after the seventh midnight set no alarm, and none was held on the two mornings after [observed: EV-0147]. The first leg had the same shape after the lesson: the last evening check six days after it, and no alarm from the seventh midnight [observed: EV-0145]. So on this install an open without a lesson started the icon's week again [inferred from EV-0145, EV-0147]. Three more legs on 2026-12-08 agree, one of them on the other install (the section after this one).
- **The count of days away went on.** After the open the widget still counted from the streak's last day: 33 and 37 days [observed: EV-0147].
- **Nothing was posted,** at the open or after it: no notify call and no channel in the 64 hops of the whole session [observed: EV-0145, EV-0147].

### Limits of this run

- One install and one run. Each alias and each card is one draw from its pool.
- The phone's copy of the user never changed, and no server was asked. A phone that is online would have had its pushes, its user refreshed and a new widget timeline every day.
- Each icon check ran at the end of its window, and each hop started the app, as in the pilot.
- Android's hourly widget update did not run with the hops. One update given by hand is the only card seen after day 7 without an open.
- One open, a warm start, the first screen only. No tap and no lesson were tried, and the no install was not run. Both came on 2026-12-08 (the section after this one).

## The phone by itself after a tap, and on the install that said no (Q-050)

Three runs on 2026-12-08. **In all three the network was off and the clock was not the real one,** except at the first open of the no install, where it was. The yes install, from the snapshot of 22:07 on 2026-12-03, after the one tap above: 8 days and 6 hours of clock in 23 hops [observed: EV-0149]. The no install, from its snapshot of 02:56 on 2026-12-02: its first week untouched, 18 hops [observed: EV-0151]; and, from a second load, two opens of the app 6.7 and 14.7 days after its two asks, with 16 hops between them [observed: EV-0150]. Each check ran at the end of its alarm's window, an hour after its set time. Nothing here says what the server sends.

### The icon's week counts from the last open

- **After the tap the icon went on as in the month's run, and stopped a day later.** Frozen icons after the midnights of 12-04 and 12-05, the default icon from 12-06, a streak-saver icon every evening to 12-09. The check at 01:35 on 12-10 set no alarm, and the app held none on the two days after [observed: EV-0149]. Without the tap, from the same snapshot, the last evening icon was on 12-08 and the alarms ended after the midnight of 12-09 [observed: EV-0145]. The tap is the one difference we made between the two runs. They were separate loads of the snapshot on different real days, and the tap started a process the other run did not have, so other causes are not ruled out.
- **Five legs now end the same way, on two installs.** The check after the seventh midnight following the day of the last open set no alarm: after the sign-up of 12-02 on the yes install and on the no install (12-09), after the open of 01-02 (01-09), after the tap of 12-03 (12-10) and after the no install's open of 12-08 (12-15) [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. So the icon runs until the check after the seventh midnight following the day of the last open, with or without a lesson at that open [inferred from the same five; two of them, EV-0145 and EV-0149, start from one snapshot]. When that open had a lesson, the streak-saver icons ran on the six days after it; when it had none, also on the day itself [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. That fits the code's "within 6 days of the last activity" if an open counts as activity [inferred from EV-0109], and the code read since counts 6 days from the last time the app came to the foreground [confirmed: EV-0157]. It is not seven times 24 hours: the tap came at 22:08, and the evening check of 12-10 was not set [observed: EV-0149]. The methods that decide it did not decompile [confirmed: EV-0144].

### The install that said no: the icon needs no permission

- **Its first week had nearly the shape of the yes install's.** Frozen icons after the first two midnights without a lesson, the default icon after the third, three evenings of streak-saver icons for a streak that was gone, and no icon alarm from the check after the midnight of 12-09 [observed: EV-0151]. The yes install's month run, from the same day of sign-up, also went quiet after the midnight of 12-09, but its second morning had an inactive icon, not a frozen one [observed: EV-0145]; its run after the tap had the two frozen mornings [observed: EV-0149]. The aliases differ, each one draw from its pool. Android's notification permission was not granted at any point, and nothing was posted [observed: EV-0151]. Without the permission, that does not show whether the app tried to post.
- **The day after the lesson had the three steps the code names.** The checks set for 12:00:30, 18:00:30 and 21:00:30 enabled `PreStreakSaver3Launcher`, `PreStreakSaver7Launcher` and `StreakSaverLauncherAlarmClock` [observed: EV-0151]. On the yes install the 18:00 icon had been seen in place and the 21:00 step as it ran [observed: EV-0124, EV-0130]; this is the whole day in one run.
- **The sign-up's five "unhinged" timers fired and showed nothing.** They were set for the next two midnights and for 1, 3 and 7 days after the first launch [observed: EV-0117, EV-0151]. Each started `UnhingedAppIconUpdateWorker` on its day, and none enabled an unhinged icon, also not the 7-day one, when the streak was 0 [observed: EV-0150, EV-0151]. What that worker tests is in the unread methods [confirmed: EV-0144]. The yes install lost these timers at its restart [observed: EV-0120], so this is the first run that had them.
- **An open started the week again here too.** After the open of 12-08, seven evenings of streak-saver icons, 12-08 to 12-14, each set back after midnight, then no alarm [observed: EV-0150].

### Two opens of the install that said no

Both offline, so both say what the app shows by itself, and neither can show a message that needs the server [observed: EV-0150].

- **6 days 17 hours after the two asks:** the home path, streak 0, the bar "YOU ARE OFFLINE". No sheet, no banner, no ask for notifications and no widget promotion in the 14 seconds watched [observed: EV-0150].
- **14 days 17 hours after them, 8 days after that first open:** a full screen "Welcome back! It’s so good to see you again!" with "START MINI REVIEW" and a close cross (`ReactivatedWelcomeActivity`). The cross led to "Let’s create a profile so you can keep learning!" with "CREATE PROFILE", the ask the sign-up had ended with [observed: EV-0150; the sign-up: EV-0112]. Its cross led to the home path. No ask for notifications [observed: EV-0150].
- **The home message did not show** [observed: EV-0150]. By the elapsed time it should have been due at both opens: notifications off, more than 5 days since the last such dialog and past the 3-day cooldown [inferred from EV-0109, EV-0158 and the time since the asks; the device's saved dates were not read]. The first open was watched for 14 seconds only. Offline that fits two readings equally: the message needs a connection or a gate we did not read, or it is not shown on this install.
- **The welcome-back screens differ.** The yes install, opened 31 days after its lesson, got "Am I dreaming? You came back!" [observed: EV-0147]; this one, 14 days after its lesson, got "Welcome back!" with a review. Two opens, two installs: which of days away, the earlier open or the install decides is not known.

### Limits of these runs

- One tap, two opens, one run each. Each alias is one draw from its pool.
- **No lesson starts offline on these installs** [observed: EV-0148]. So an offline clock run cannot hold an active day, and it cannot reach the ask at a lesson's end. Both need a lesson on an install that is online, on the real clock.
- The no install's snapshot was saved online, and a load sets its clock to the present within a second. Its first week was run after putting the clock back by hand, offline, before the overdue alarms were delivered [observed: EV-0151]. The app's live process saw both changes of the clock; the first hop dropped it.
- The opens were of an app whose process had been dropped. The extras of the tap's intents were not read. The widget's cards were not read in these runs.

## What the undecompiled code says (Q-045)

On 2026-12-08 the methods jadx could not decompile were read as raw instructions: `jadx -m fallback --single-class`, and an `apktool` smali tree, both kept in `workspace/`. The follow-up copies, the free freeze and the control-arm re-ask are written into their sections above. The icon and the rest:

- **What ends the icon's week: the last time the app came to the foreground** [confirmed: EV-0157].
  - Every icon worker ends in one decider. It routes a streak extended today to the midnight check only, a live streak to the hour ladder, and a streak that reads 0 to the lost-streak and inactive branch. It sets exactly the alarms that branch returns; an empty list sets none.
  - In the lost-streak branch a check sets the 21:00 lost-streak alarm while the user has had at least one session and the days from the last foreground to today are at most 6. Past that, with nothing else due, it returns nothing, and no alarm is set.
  - The last foreground is written by a startup task that runs when the app comes to the foreground. That nothing else writes it, a lesson included, is our reading: no full search for other writers was made [inferred from EV-0157].
  - That is the week the clock runs showed on five legs: the day of the last open and six more, an open with no lesson counting as much as one [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151].
  - So a tap on a notification or on the widget counts, because it brings the app forward. A push that wakes the app in the background, a boot or a clock change does not, because they start a process without bringing the app forward [inferred from EV-0157]. The 24 days without an alarm in the run to day 30, while Android started the app's process at every hop, fit that [observed: EV-0145].
- **What the frozen icon reads, in the branch that was read: yesterday's day summary, not a count of freezes** [confirmed: EV-0157]. Before 21:00, on a live streak, the frozen icon comes when the app's summary of yesterday says frozen and not extended. That branch reads no freeze count. The picker of the frozen alias and a repaired-streak override in the decider were not read [confirmed: EV-0157].
  - The saved files do not explain the device. At the check of 01:59 on 12-04 they held a streak last extended on 12-02 and no summary for 12-03, no day marked frozen, which reads as a lost streak, yet the frozen icon showed [observed: EV-0145, EV-0146]. So the decider's inputs come from somewhere the file reads did not reach, perhaps that override [inferred from EV-0146, EV-0157].
  - The inactive icon comes from the other branch, once the streak reads 0, on days that fall on a multiple of a cooldown that an experiment sets [confirmed: EV-0157].
  - So the second morning without a lesson, frozen on two runs and inactive on two, depends on two saved records: the streak's end date and whether yesterday's summary is marked frozen [inferred from EV-0157]. The install that showed the inactive icon was never opened after its lesson, and its saved files held no frozen day [observed: EV-0146]. Which record differed between the runs was not read: the open disagreement of the simulator stays open.
- **The "flaky user" and "unhinged" workers have no picker of their own** [confirmed: EV-0157]. Both run the same decider. A user with no sessions is never in the lost-streak week. It gets an icon only on a day of its account's age that falls on the cooldown, and otherwise nothing [inferred from EV-0157]. That fits the five timers that fired on the no install and showed no icon [observed: EV-0151]. The permission plays no part.
- **`StreakAlarmReceiver` on a clock change** hands every action to a step that did not decompile even as raw instructions. It holds the streak alarm's parts and none of the icon's, so a clock change sets the streak alarm again and runs no icon check [inferred from EV-0157].
- **`stale_notif_condition` is read nowhere by name.** The string is in no decompiled class or resource, and the worker's test uses its 48-hour constant directly [confirmed: EV-0138]. A search of the DEX files' strings found it in none of them either [the search is in the Q-045 notes in `workspace/`, with no evidence entry]. So nothing in the app seems to change the 48 hours. A generic read of the arms, or the server acting on the value itself, is not ruled out [inferred from EV-0138].
- **The widget's worker computes nothing itself.** It reads where the update came from, may report the job's state, and hands over to one call [confirmed: EV-0154]. Where the widget's count of freezes falls while the saved user keeps two was not reached.
- **The time-zone update.** After the comparison of zones, four gates were read: a saved zone, 5 seconds since the last try, a different zone, and a login that is not an impersonation. After them the request is queued with no further condition. So why two process starts after the zone change queued nothing (EV-0128) is upstream of that step, in what makes the user stream emit, and was not read [inferred from EV-0125, EV-0128; this reading has no evidence entry of its own, its notes are in `workspace/`].

## Open questions and limits of what we could see

- One build: everything here is 6.106.7 (2508). On a device, only this has been seen, on one emulator: the first launch, two walks of the sign-up, and one install in the two days after its one lesson. Five pushes of three types have been received, all on that one install on one evening: two practice reminders delivered hours late after the phone had been offline, their two silent re-posts, and one streak saver at its own hour (EV-0126, EV-0129, EV-0131).
- The phone's own one-hour copy is read in code (EV-0155, EV-0156) and has not been seen on a device: our yes install's payloads hand the re-send to the server (EV-0126, EV-0129). A payload of our own without `resend_driver`, delivered offline (Q-046), would show it.
- The cadence of 8 or 12 asks (9 or 13) is live only in two arms, and both test installs are control (Q-044). What "not eligible" means for a new user is read from the field's name.
- Whether CONTROL of the free freeze ever hands one over: the test is read, and what its callers do with a yes is not (EV-0152). The installs hold the condition `cooldown`, marked not eligible (EV-0119), and what the code makes of "not eligible" was not traced.
- What makes the second morning frozen on some runs and inactive on others: the saved streak end date and the saved day summaries of those snapshots were not read (EV-0157).
- From the sign-up (Q-040): a no on Android's own dialog, the primer's variant after a denial for good, what a yes on the second ask does (the dialog or the settings page), what computes `canShowNativeNotificationPermissionsModal`, and where the code's "MAYBE LATER" shows.
- What triggers the home banner and the widget promotion for users with notifications off, and where the control arm's "Turn on reminders" screen sends the user. Two offline opens of the no install showed none of them (EV-0150), which an open with a network has to repeat before it says anything about the triggers.
- An active day on a device. No lesson starts offline on these installs (EV-0148), so no clock run has held one: what the phone does after a lesson on a later day is known from the code and from the sign-up's lesson only.
- What a tap on the reminder opens with a network. Offline the app started a lesson screen that closed at once (EV-0148).
- Whether the local practice reminder runs (Q-050). In code, it stops 6 days after the last XP (`copy-templates.md`). In three days offline on the yes install it did not run: the app set no alarm but the icon's and posted nothing [observed: EV-0137].
- What the calendar and usage-stats permissions are for.
