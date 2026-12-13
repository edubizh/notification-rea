# Android: notification engineering (D5)

Questions: Q-030 to Q-039, Q-040 to Q-047, Q-050, Q-055 and Q-058. Version 3, written 2026-12-09 (version 2 the same afternoon; new in 3: days five to seven of the real sends, Q-058, and our own payloads set beside their predictions, Q-046).

This version covers the whole static sweep of the code:
- batch 1 (Q-030 to Q-033): the build, the manifest, the channels, the push pipeline, and what the phone schedules by itself
- batch 2 (Q-034 to Q-039): the asks and re-asks, the streak alarm's opt-in, the home-screen icon, the flags, the telemetry, and the values the server computes per user
- the readings in smali of what jadx left unread: the undecompiled methods (Q-045, 2026-12-08), the push pipeline from Firebase's receiver to the posted notification (Q-046's map, 2026-12-09), and the rest of the unread code (Q-047, 2026-12-09). Each was read by one analyst and checked by a second reader, and where the check corrected the analyst, the corrected sentence is what is written here.

The words of the notifications are in `copy-templates.md` (Q-035). On a device, in the order of the sections below: the first launch and the sign-up, walked twice on 2026-12-02 (Q-040); the pushes the server sent to one install over eight days, read end to end (Q-043, Q-055, Q-058); the phone by itself with its clock moved, offline (Q-042, Q-050); and payloads of our own, handed to the app offline, for every kind of push the code knows (Q-046).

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
- **Streak alarm.** `StreakAlarmReceiver` sets the alarm again after a reboot, an app update, a change of time or time zone, and a change in the exact-alarm permission. `StreakAlarmRingActivity` can show over the lock screen and turn the screen on [confirmed: EV-0064]. Read in smali (Q-047): on each of those five broadcasts the receiver cancels the streak alarm if the user has not turned it on, and otherwise sets it again with the alarm-clock call, only while the exact-alarm permission is held. It runs no icon check [confirmed: EV-0220].
- **Home-screen surfaces.** `AppIconUpdateBroadcastReceiver` takes actions for an unextended streak, the streak saver and an "unhinged" state, and it also runs at boot. There are two sizes of streak widget, with their own update receiver [confirmed: EV-0064].
- **Icon variants.** There are 216 activity aliases, and 213 of them open the launch activity [confirmed: EV-0080]:
  - one enabled default, `com.duolingo.app.LoginActivity`
  - 212 disabled variants: 121 streak saver, 42 streak frozen, 16 inactive, 10 seasonal, 9 pre-streak-saver, 6 unhinged, and 8 others (streak repair, backgrounded, streak society, fixed retention challenge, extended)

  The variants' labels add an alarm clock, an hourglass, "!!" or "?" to the name [confirmed: EV-0065]. Enabling one alias swaps the icon and the name on the home screen [inferred from EV-0065].
- **Settings link.** `NotificationPreferencesActivity` is the entry that the system's settings open for the app's notification preferences, and it is disabled in the manifest [confirmed: EV-0064]. In the treatment of the experiment `notif_android_notification_preferences_link`, the app enables it on some makers and Android versions while notifications are on ("Flags", below) [confirmed: EV-0222, EV-0214].
- **Links.** `LaunchActivity` takes 32 `duolingo://` hosts, among them practice, lesson, home, leaderboard and shared_streak. None of them is specific to notifications. A filter for `https://blast.duolingo.com/redirect/` also exists, which bears on links in emails (Q-052) [confirmed: EV-0064, EV-0080].
- **Permissions that bear on notifications:** `POST_NOTIFICATIONS`, `SCHEDULE_EXACT_ALARM` (not `USE_EXACT_ALARM`), `USE_FULL_SCREEN_INTENT`, `RECEIVE_BOOT_COMPLETED`, `WAKE_LOCK`, `VIBRATE`, Firebase's receive permission, and badge permissions for several launcher makers [confirmed: EV-0062, EV-0064]. Read in smali (Q-047), the calendar, usage-stats and badge permissions serve these ("What the rest of the unread code says", below):
  - `READ_CALENDAR` and `WRITE_CALENDAR`: the app can write events of its own, titled "Do my Duolingo" by default and carrying alert reminders, into the user's calendar, and an hourly job can rename the day's entry once the streak is extended [confirmed: EV-0215]. What writes the first event, and with which repeat rule, was not read (EV-0215).
  - `PACKAGE_USAGE_STATS`: it is checked and asked for by Focus Mode, and the only usage-stats call in the app's code asks for the app's own standby bucket [confirmed: EV-0221].
  - The app ships a launcher badge library, ShortcutBadger, and sets a count of 0 or 1 with it [confirmed: EV-0226]. That the badge permissions are there for it is our reading [inferred from EV-0064, EV-0226].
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
| `id_streak_saver` | `streak_freeze_used` |
| `id_resurrection` | `resurrected_quest` |
| `id_friend_leaderboard` | `passed` |
| `id_promotions` | `new_year_promo` |
| `download_progress_sync` | `preload`, `prefetch` |

The map is in code [confirmed: EV-0069, EV-0072, EV-0073, EV-0080]. Version 1 had the last five channels as not traced. Their rows were read in the smali of the map (Q-047), where the `streak_saver` type itself stays on the wobble-ding channel [confirmed: EV-0223]. Whether the server sends those types, and whether `preload` and `prefetch` post anything visible, was not read (EV-0223).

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

The path from Firebase's receiver to the posted notification was mapped in smali for Q-046 and checked by a second reader [confirmed: EV-0199]. What it settled is folded into the points below.

- **How a delivery reaches the app** [confirmed: EV-0199].
  - Firebase's receiver hands each message to `FcmIntentService`, which wins over Firebase's own service by priority (0 against -500).
  - For an app that targets Android 8 or later, as this one does, and a broadcast without the foreground flag, Firebase reaches the service by binding to it, not by starting it. A bound service is exempt from Android's limits on starting services in the background (platform behaviour, not read in the app) [inferred from EV-0199].
  - Firebase itself skips a message whose `google.message_id` is not empty and is one of the last 10 it saw in that process. It shows a notification message by itself only when `gcm.n.noui` is not set and the app is in the background; when the screen is unlocked and the app's process is in the foreground, it passes the message on.
  - `FcmIntentService` keeps only the string values of a message, minus Firebase's own keys (`google.*`, `gcm.*`, `from`, `message_type`, `collapse_key`).
- **The keys** [confirmed: EV-0067, EV-0068, EV-0073, EV-0080]:
  - `type` (`default` when absent) and `client_hint`, which is one of `arwau_live_prize`, `streak_saver_live`, `comeback_boost_live`, `new_years` or `pop_quiz`
  - `title` and `body`
  - media: `picture`, `avatar`, `icon` and `image_timeout_ms`
  - layout: `custom_notification_view_type`, `notification_template`, `collapsed_payload`, `expanded_payload`, `timer` and `communication`
  - buttons: `actions`, or `mistake_answers` when there are none
  - the sound and priority flags above
  - control keys: `notification_id`, `is_locally_resent`, `should_drop_notification` and `intendedReceiveDate`
  - and, from the map, `is_debug`, `is_cancel`, `has_decorators` and `$target`, whose uses are below [confirmed: EV-0199]
- **The words come from the server.** Title and body are taken from the payload. A practice or resurrection push with an empty title gets a local title instead, and several button labels are local strings [confirmed: EV-0067, EV-0080]. Which words the server sends is the copy topic of batch 2 (Q-035).
- **The gates, in order** [confirmed: EV-0199]. Each one can end the handling of a push:
  1. Firebase's own checks (above).
  2. The drop test ("What the phone holds back", below). It only marks the push here; a dropped push stops in its handler (step 6) or at step 9.
  3. A `remove_and_resend_silent` push takes its own branch and goes no further.
  4. A `streak_saver` before 20:00 local time, unless the payload says `is_debug`: no handler runs and nothing is shown (the clean-up job and the receipt, each under its own condition below, still go).
  5. An `intendedReceiveDate` that is not today's local date.
  6. The type's own handler, which returns early for a few types (next point).
  7. An empty title, after a `practice` or `resurrection` push has been given the local one.
  8. `is_cancel`: the app cancels the showing notifications of that type and stops. (`notification_type_to_delete` cancels the type it names and goes on.)
  9. A dropped push stops here, so it is neither shown nor given a follow-up.
- **The dispatch** [confirmed: EV-0199]. The `type` names one of 66 constants, the 65 kinds below and `default`. 23 have a handler of their own, and the other 43 go straight to the common display. A `type` that this build does not know is handled as `default`, while the tag and group of its post keep the raw string. Among the handlers:
  - `practice` and `resurrection` return when the push is dropped, and otherwise set the launcher badge unless one flag of the handler is set ("The launcher badge", under "What the rest of the unread code says") [confirmed: EV-0199, EV-0226].
  - `continuous_resurrection` returns when dropped or when notifications are off.
  - `app_icon_update` shows nothing. It hands its body to the worker that sets the icon of that name [confirmed: EV-0104, EV-0199].
  - `streak_saver` starts the worker for the unextended-streak icon, and `passive_aggressive` the worker for the "unhinged" icons, each before the display [confirmed: EV-0199]. Both workers run the icon's common decider and pick no icon of their own [confirmed: EV-0157, EV-0225]. After the real `passive_aggressive` push, the stop notice delivered on 2026-12-12, the app held no alarm for the icon and the icon stayed the default one, which fits the icon's week having ended on that install by 12-09 [observed: EV-0244, EV-0260; the fit inferred from EV-0157, EV-0244, EV-0260; within the week the same kind re-set both alarms: EV-0252].
- **Tag, id and the group summary** [confirmed: EV-0199].
  - Every push is posted with its type as the tag and id 0. A `follow` push takes the follower's id instead.
  - Before it posts, the app cancels what shows under the same tag and id. So a second push of one type replaces the first as a new post. That it also cancels the group's summary when that leaves the group empty was read in jadx only [inferred from EV-0199].
  - Each post also gets a group summary under the same tag, at id -1, unless its extras hold `miui.focus.param`.
  - A payload with `has_decorators` "false" is posted silently.
  - The shown event is logged only when the payload carries `$target` and the channel check does not give false.
- **Buttons** [confirmed: EV-0080, EV-0199].
  - A `practice` or `resurrection` push gets the app's own "practice later" button and ignores the payload's `actions`. Only the hint `pop_quiz` makes it use them, and the hint `arwau_live_prize` gives it no such button.
  - A `streak_saver` push gets one button, "Save Streak", which opens the app.
  - `follow` and `contact` get a follow-back or a follow button.
  - Every other type gets one button per entry of `actions`. A link button opens the app at that link. A "remind" button calls the app's service without opening the app.
  - On the device the "practice later" button of a reminder read "Remind me later", and the streak saver had its one "Save Streak" [observed: EV-0126, EV-0131].
- **A streak saver with the no-clear flag** [confirmed: EV-0199, EV-0222]. The app sets Android's no-clear flag (`FLAG_NO_CLEAR`) on a `streak_saver` push when all of these hold:
  - Android 13 or later, and not a Samsung phone on Android 15 or later
  - a maker other than Tecno, Infinix and Itel
  - notifications on
  - then either a streak of 7 or more (the field the code names `streak`; where its value comes from was not read), or, below 7, a phone by Xiaomi, Realme, ZTE, Lenovo, OnePlus, Motorola or Vivo (or Oppo on Android 14 or later) in the treatment of `momentum_android_sticky_notif_ungate_low_streak`

  On stock Android that flag keeps the notification through "clear all" and a swipe; that is the platform's behaviour, not read in this app [inferred from EV-0222: Android's documented flag, not code]. On our Google emulator, with a streak of 1, the code leaves the flag off [inferred from EV-0222, EV-0131].
- **The daily clean-up.** While notifications are on, each push that gets past the re-send branch enqueues the daily job that expires stale pushes, first due at the next 04:00 local; a job already queued is kept [confirmed: EV-0079, EV-0199].
- **What the phone holds back** [confirmed: EV-0068, EV-0080, EV-0110]:
  - It skips the handler and the display of a `streak_saver` that arrives before 20:00 local time.
  - It also skips the handler and the display of a push whose `intendedReceiveDate` is not today's local date, earlier or later.
  - It shows nothing for a push whose `notification_id` repeats the last one, or that carries `should_drop_notification`. The type's handler still runs: a chess push can still raise an in-app message. Only the single most recent id is compared, in the background as well [confirmed: EV-0199].
  - While the app is open, every type except 21 of the 66 shows nothing, whatever its id; the 21 follow the repeat rule above [confirmed: EV-0199]. The 21 are mostly social and quest types, plus a few streak and league items and one subscription upsell (`max_fp_upgrade`).
  - A debug flag bypasses the 20:00 and app-open checks. Copies that the phone re-sends itself are not held back again.
- **The server can re-post.** The type `remove_and_resend_silent` makes the phone cancel a notification that is still showing and post it again as new. A payload flag decides whether the new post alerts again [confirmed: EV-0080, EV-0110]. That this brings it back to the top of the shade is our reading, since Android orders by importance first [inferred from EV-0080]. Seen once, on one install: the showing reminder was cancelled and posted again, stamped as new, with an alert; it was the only notification in the shade, so its place among others was not seen [observed: EV-0129].
- **What the phone reports at receipt** [confirmed: EV-0080]:
  - the type, whether notifications are on, whether the push was dropped or re-sent
  - the ringer mode
  - the messenger, which is Firebase or GeTui (a Chinese push service)

  An approximate check of whether the type's channel is blocked is also sent [inferred from EV-0080].
- **A receipt after every display attempt.** Shown or not, each push is then reported to Duolingo's server when the payload carries `$target`. That request, and the registration of the push token, are in `findings/traffic/README.md` [confirmed: EV-0210, EV-0211].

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

**`passive_aggressive` is treated as a second practice reminder** [confirmed: EV-0121]. The code keeps a set of exactly two kinds, `practice` and `passive_aggressive`. A tap on a `passive_aggressive` push starts a practice session, with the origin `notification_passive_aggressive`. It is also one of the 15 kinds of the targeted re-send. What it says is not in the app. The CEO calls the last reminder before the stop "very passive-aggressive" (EV-0020), and the app's English strings hold none of that notice's words, so this kind may be the stop notice, sent by the server [inferred from EV-0020, EV-0121: a name, and an absence in one build's strings]. On our one install it was: on the eighth day without a lesson, at 19:01:35 on 2026-12-10, the server sent a push of this type, "Fine. I get it." with "You’re over Spanish. I’ll pause the reminders.", six times to the phone while it was off, and no practice push was received after it, to 21:11 on 12-12 [observed: EV-0259]. The phone posted it once for its six deliveries, on `duolingo_high_priority` with no button, and set its own one-hour follow-up alarm, as the payload's `resend_driver: client` asks; Android showed it as a heads-up for about 5.7 seconds, by its own log [observed: EV-0260; the rule confirmed: EV-0156]. Left on, offline and on the real clock, the phone posted the notice again with a new alert and a heads-up when Android delivered that alarm, at 22:54:43: 43 minutes after its time, inside its window of 45, and to a process other than the one that had set it [observed: EV-0262]. In our runs it is the first follow-up alarm seen to fire without a clock move [observed: EV-0262; the earlier ones fired at clock moves: EV-0239, EV-0245]; an icon alarm had been seen to, on the evening of 2026-12-03 [observed: EV-0130].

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

WorkManager runs a daily job that expires stale pushes, first at the next 04:00 local, and the per-tag scheduling of the follow-ups [confirmed: EV-0079]. The push handler enqueues the first while notifications are on ("Push pipeline", above) [confirmed: EV-0199]. When a server flag is on for a logged-in user, WorkManager also runs an hourly job for the calendar event the app may have written ("What the rest of the unread code says", below) [confirmed: EV-0215].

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
  - For a streak of 0, version 1 had "unhinged" icons on timers of 1, 3 and 7 days, restarted whenever an inactive icon is set [inferred from EV-0109]. Read in smali since (Q-047): the sign-up sets those timers and two more after midnight, as alarms only, and each one runs the icon's common decider when it fires [confirmed: EV-0225]. The only way to an "unhinged" icon found in the code is by its name, from an `app_icon_update` push, when a check its worker makes first (not read) passes [inferred from EV-0104, EV-0199, EV-0225: no other reference in a search of the smali]. An inactive icon needs a count of days that falls on a cooldown an experiment sets, and none is set when one was already set that day [confirmed: EV-0225]. Details under "What the rest of the unread code says", below. On the no install the sign-up's five timers each fired and enabled no icon, also the 7-day one with the streak at 0 [observed: EV-0150, EV-0151].
  - Within 6 days of the last activity, for a user with at least one session, a lost-streak icon at 21:00 or at midnight. On a device the icon ran on the day of the last open and the six days after it, in five legs on two installs [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151].
- **From the server.** The push type `app_icon_update` names an icon in its body, and the app applies it. One example in the code is a seasonal icon for a Pokémon promotion in late 2026 [confirmed: EV-0104]. The push itself shows nothing [confirmed: EV-0199]. Two other pushes start an icon worker before they are shown: a `streak_saver` the one for the unextended-streak icon, and a `passive_aggressive` the one for the "unhinged" icons, which runs the same decider ("Push pipeline", above) [confirmed: EV-0199, EV-0225].
- **Gates.** Experiments named `reng_android_*` govern the zero-streak icons: their cooldown, their pool and how many there are. Three icon conditions are pinned to CONTROL in this build [confirmed: EV-0104, EV-0109].
- **The badge.** The app sets a count of 0 or 1 through a badge library, which shows on the launchers it supports, when the home screen pauses and at a `practice` or `resurrection` push, and sets no badge number of its own on a notification ("The launcher badge", under "What the rest of the unread code says") [confirmed: EV-0226 for the count; inferred from EV-0226 for the absence].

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
- **The card.** Under Duo, a card imitates the system dialog: "Allow **Duolingo** to send you notifications?" with "Allow" and "Don't allow". The main button reads "Remind me to practice", and the code holds a "MAYBE LATER" for this machinery [confirmed: EV-0083, EV-0109]. In the two walks the onboarding primer showed no "MAYBE LATER" (below). Read in smali since (Q-047): the label is built in the state of the onboarding opt-in screen, and the branch that chooses it was not read [confirmed: EV-0214].
- **When the system dialog comes.** Only on Android 13 or later, while notifications are off and the permission has not been denied for good [confirmed: EV-0081]. A check that fails counts as off [confirmed: EV-0109].
- **Decline.** "Don't allow" and "MAYBE LATER" move on without launching the system dialog [confirmed: EV-0109, EV-0110]. So a no on the imitation does not use up the system's own ask, which is the web's design too [inferred from EV-0081, EV-0109]. The no walk saw exactly this for "Don't allow" [observed: EV-0112].
- **After a denial for good,** the primer becomes a variant that the code names `notification_re_opt_in` [confirmed: EV-0109]. What it shows was not traced and not seen. A value of the session-end code is true in exactly that state, on Android 13 or later with notifications off and the permission denied for good, and two screens read it; what they show was not read [confirmed: EV-0214].
- **For a returning user,** the resurrection onboarding uses the same machinery, with "remind me to practice" and "maybe later" [confirmed: EV-0109]. Its welcome screen says "Am I dreaming? You came back!" when a flag of the screen is off and no full name is set [confirmed: EV-0214], the screen the yes install showed at an open on day 31 ("One open on day 31", below).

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
- **The second ask, five minutes after the no.** At the end of the first lesson, right after "A streak is born!", the no walk met "Protect your **1 day streak** with daily reminders!", with the same imitation card, "TURN ON REMINDERS" and "NOT NOW". It came 5 min 12 s after the no. The static sweep had missed this screen. In the code it is `NativeNotificationOptIn`, a slide added to a lesson's end when three things hold: the lesson was started from onboarding, no other notification opt-in screen is queued, and a stored value named `canShowNativeNotificationPermissionsModal` is true [confirmed: EV-0115]. No experiment name appears in those conditions [confirmed: EV-0115], and what computes the stored value was not traced in that sweep (EV-0115). Read since (Q-047): the value is true on Android 13 or later while notifications are not enabled and the permission is not denied for good [confirmed: EV-0214]. That fits both walks: the no walk had left the system's ask unused, and the yes walk had notifications on [inferred from EV-0214, EV-0112, EV-0116]. "NOT NOW" changed nothing in the permission. The yes walk did not meet the screen.
- **Three asks had no way to say no:** the widget screen in onboarding (the no is Cancel in the launcher's own dialog), "A streak is born!" with its one button "I'M COMMITTED", and the streak goal, where Back did nothing.
- **The widget is asked for twice.** After a Cancel in onboarding, the lesson's end asked again, this time with "MAYBE LATER". After an add, it did not.
- **No reminder time is asked for.** Neither walk met a screen with a time of day, a calendar or an alarm, and the streak alarm was not offered. The new user's stored settings, read after each walk, held a reminder time of 17:00 with smart scheduling on, and practice reminders by push and by email on, the same on both installs [observed: EV-0118]. They are the defaults of the web's new user too (EV-0047). The permission granted on the phone did not change them [observed: EV-0118].
- **The account comes last.** Every ask above comes before the profile screen, and its X leads to the home screen. A user without a profile had a streak, settings on the server and, in the yes walk, a granted permission.
- **Texts that differed between the two installs:** the daily goal's four labels, and the widget screen's one button ("I'M IN" or "GIVE DUO A HOME"). Each matches an experiment in which the two installs had different arms, `android_onboarding_goal_labels` and `reng_android_widget_primary_cta_commitment_v2` [observed: EV-0118 for the arms; inferred from the names for the cause].

**What the phone held at the end of each walk**, 11 and 13 minutes after the first launch [observed: EV-0113, EV-0117]:

- **No channel, no notification.** With the permission granted, the app still had no notification channel and had posted nothing. This fits the code, where each channel is created when the first notification of its kind is built.
- **Alarms for the icon, in both walks:** five `UNHINGED_APP_ICON_UPDATE` alarms (the next two midnights at 00:00:30, and 1, 3 and 7 days after the first launch, within a minute) and one `UNEXTENDED_STREAK_APP_ICON_UPDATE` in the first hour of the next day. So the icon chain is armed whether or not notifications are allowed.
- **One alarm more in the yes walk,** for the widget (`APPWIDGET_UPDATE_REQUESTED`).
- **No alarm for a practice reminder or a streak alarm** in either walk, and no job for one in the yes walk, where the five WorkManager jobs were read by name: housekeeping and uploads, and one, `CalendarEventOTAWorker`, that runs every hour. In the code that job renames a calendar event of the app's own, and it is queued only when a server flag is on for a logged-in user (read since in Q-047) [confirmed: EV-0215]. The no walk had five jobs of the same shape, not read by name. So right after the sign-up, the phone itself had scheduled no reminder. Whether it schedules one later (after a push arrives, at the next start, or under a flag these installs lack) is for the clock run (Q-050).
- **On the launcher** after the yes walk: the 2 × 1 widget with the streak (1) and "Come back soon!", and the default app icon (one screenshot).

Not walked yet, for Q-040's second slice: a no on Android's own dialog, the primer's variant after a denial for good, and a yes on the second ask.

### Asks while notifications stay off

The re-ask checks we read test only whether notifications are off now [confirmed: EV-0094, EV-0109]. None of them reads whether the user once turned them off. The app does report a block of all its notifications to Duolingo, though, so the server could use that history [confirmed: EV-0110 for the report; inferred for its use].

- **End of a lesson, control arm.** "Turn on reminders for when your streak is in danger!" [confirmed: EV-0083].
  - Only 3 calendar days after both the onboarding primer and the last ask at a lesson's end, and 72 hours after a stored moment [confirmed: EV-0081, EV-0109].
  - At most twice, and only in the CONTROL arm of `notif_android_contextual_se_opt_in_v2`. Read as smali (Q-045): the screen is added only while the counter `notification_session_end_num_shows` is below 2, and one step adds one to it and stores the day [confirmed: EV-0153]. Read since (Q-047), that step is reached only from three places, one of them tied to the lesson's end screens; which screens they are was not read, so that it runs at each showing stays our reading of the names [confirmed: EV-0213; inferred from EV-0153, EV-0213 for the showing]. It also needs 3 days since the home message about notifications was last seen [confirmed: EV-0153].
  - Besides the check that notifications are off, the three gates that did not resolve in Q-045 were read since, in two of the branch's three copies [confirmed: EV-0212]: the lesson was not reached through onboarding; the user has a username; and the lesson gave a streak that now stands at exactly 1, on an account not created that day in the phone's zone. So it is a screen for a streak that stands at 1 on a day after the account was created: a streak started again, or a first streak started after the sign-up day [inferred from EV-0212]. What that means for a trial user is under "The re-asks", below.
  - The step that removes both keys runs only when the stored time of the user's last resurrection, a time the server sends, is less than 10 minutes old or in the future, and once for each such time [confirmed: EV-0213]. So the cap of two can start again only around a resurrection that the server records, and only if code that runs this check (not read) runs within those 10 minutes [inferred from EV-0213].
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
  - A home message, `NOTIFICATION_SETTING`, needs notifications off, more than 5 days since the last such dialog, the dialog not hidden, and the 3-day cooldown above [confirmed: EV-0109, EV-0158]. It also turns away a user whose field the code reads as "username is null", so a user without a username never gets it [confirmed: EV-0158, EV-0212].
  - A bottom sheet of the same name says "We'll send you reminders so you don't forget to practice." [confirmed: EV-0109]. That the message is shown as this sheet is our reading of the names [inferred from EV-0109].
  - A home banner says "You're missing out on Duo's reminders!". What triggers it was not traced [confirmed: EV-0109]. Its string is loaded in one place only, a large table of strings, and the smali reading of Q-047 did not reach the banner's trigger either [confirmed: EV-0214].
- **The widget instead.** The widget promotion has a variant with the title "Don't like notifications? Try our widget instead!" and the internal name `NOTIFICATIONS_DISABLER` [confirmed: EV-0086, EV-0096]. Read since (Q-047): it is an offer at a lesson's end, built only when system notifications are off and no widget of any kind is on the home screen, among other terms ("What the rest of the unread code says", below) [confirmed: EV-0219].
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
- **When it goes off.** At the set time every day, it goes off only if all of these hold: the user is logged in, the streak is known, above 0 and not yet extended today, and notifications are allowed. Otherwise it skips and logs why [confirmed: EV-0099]. It sets itself again for the next day while it stays on and exact alarms stay allowed [confirmed: EV-0109]. Read in smali since (Q-047) [confirmed: EV-0220]:
  - The receiver applies that rule unless the alarm carries `bypass_ring_policy`. The rule's inner test was not read.
  - A ring posts the alarm under the tag `streak_alarm` and id 0, with a full-screen intent, attached either way (the code logs a heads-up when full screen is not permitted), and sets the five-minute timeout. With notifications or the alarm's channel off it skips, even after the rule said ring.
  - Every skip is logged with its reason, and every firing sets the alarm again.
  - The alarm's own dismiss cancels the notification and the timeout. The timeout logs that the alarm "rang out undismissed" and cancels the notification.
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
  - `notif_android_targeted_local_resend` was read in Q-045 (EV-0156). The seven that version 1 left untraced [confirmed: EV-0087] were read in smali in Q-047 [confirmed: EV-0222]:
    - `momentum_android_sticky_notif_ungate_low_streak`: in its treatment, the no-clear flag on a streak saver also below a streak of 7, on seven makers ("Push pipeline", above).
    - `notif_android_notification_preferences_link`: in the treatment, the app enables its notification-preferences screen, the target of the link from Android's own notification settings. That is on Samsung, Google and Motorola phones from Android 12, Oppo and OnePlus from Android 14, and Xiaomi and Realme from Android 15, and only while notifications are on (the same check, `ujt.a`, read in smali for the widget offer and the native-modal flag) [confirmed: EV-0222, EV-0214, EV-0219]. Control sets the screen back to the manifest's default, disabled. That Android then shows the link is the platform's documented role for that screen, not code [inferred from EV-0222]. Our yes install, a Google phone on Android 13 with notifications on, meets these terms, so in the treatment it would have had the screen enabled; its arm of this experiment is not among those read (EV-0119) [inferred from EV-0222, EV-0116].
    - `notif_android_fallback_communication_assets_v2` and `_v3`: the first is read when the push's communication asset (its icon or avatar) is one of six names (`duo_crying`, `lily`, `frozen_duo`, `squint`, `eyebrow`, `big_eyes`), the second otherwise, within 5 seconds. What the arm changes was not read.
    - `tsl_android_leagues_notifications_deeplink_to_lesson`, `notif_android_pokemon_onboarding_hook` and `tsl_targeted_energy_full_notifications_v2` (CONTROL, OPT_IN, ENGAGED_LEARNERS): one reader each, and what they gate was not read.
- **Elsewhere.** The streak alarm (`momentum_android_streak_alarms` and four more), the icons (`reng_android_*`), streak freezes from notifications (`retention_android_more_sf_from_duo_notifications`), the streak nudge, and the free streak freeze below [confirmed: EV-0093, EV-0104, EV-0108].
- **Server feature flags outside pushes.** `android_calendar_event_ota_enabled` (default off) lets the hourly calendar job run, and `momentum_android_calendar_did_my_duolingo` renames the day's calendar entry [confirmed: EV-0215]. `android_enable_widget_sdui` and `android_widget_sdui_min_version_code` (default off and 100000) let the widget use the server's timeline of cards [confirmed: EV-0218].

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
  - A delivery receipt also goes to the backend at `/users/{id}/notification-received/{type}`; when it goes through the worker (two of the three arms) the worker adds the phone's model, carrier and Wi-Fi state [confirmed: EV-0109, EV-0110, EV-0211]. Version 1 had it under some arms of an experiment only. Read since, it goes in all three arms of `notif_android_received_latency`, after every display attempt, when the payload carries `$target`; the request is in `findings/traffic/README.md` [confirmed: EV-0211].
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
  - That a yes hands a freeze over is our reading of the names [inferred from EV-0152]. The callers were read since (Q-047) and do not settle it: one hides the "streak freeze used" message, and another runs jobs whose last step was not read ("What the rest of the unread code says", below) [confirmed: EV-0216].
  - Before any arm, a user-day whose hash falls under a constant 0.01 takes a random path that skips the test: a coin seeded by the user and the day decides, whatever the arm [confirmed: EV-0216].
  - The user must have a streak of at least 1, fewer than 2 freezes, and no decision yet that day [confirmed: EV-0108, EV-0110, EV-0152]. The smali check of Q-047 reads the freeze term as a count the code logs as `num_item_streak_freeze`, so whether it counts freezes equipped or held is our reading [confirmed: EV-0216 for the log name].
  - The arm comes from `retention_android_sf_app_open_cooldown_v8` (CONTROL, OLD_CONTROL, MODEL_0_THRESHOLD, MODEL_1_THRESHOLD, COOLDOWN), and `cooldown` is forced whenever `retention_android_sf_app_open_refactor` is in its experiment [confirmed: EV-0152].
    - OLD_CONTROL and COOLDOWN fetch the probability when it is missing.
    - The model arms read the lift from a saved file, `streak_freeze_optimization_variables_<…>.json`, at the index of the freezes held (0 or 1), from its latest or previous record by the UTC date.
    - CONTROL runs the 0.5 test with a 7-day wait only on a probability its caller passes in, and fetches none.
    - So, in the code read, CONTROL says yes on the random path, or on a probability its caller passes in [confirmed: EV-0152, EV-0216]. Whether any yes hands a freeze over is still unread (EV-0216).
  - The probability goes back to Duolingo in sampled events.

Both values are computed on Duolingo's side. Whether the server also uses them to choose what to send and when cannot be seen from the app [inferred from EV-0106, EV-0107]. This checks H-23 (`findings/prior-art.md`).

## What the phone tells the server about the user's day

The streak saver goes out at 22:00 by the user's own clock [published: EV-0042], and the phone can check the day a push is meant for [confirmed: EV-0068, EV-0080]. So the server needs the user's timezone. On the one install we watched, the app brought it up to date twice without being opened.

- **In the code.** In its start-up code the app subscribes a handler to the stream of the logged-in user. Each time that stream emits, at most once in 5 seconds, the handler compares the timezone saved on the user with the phone's own zone. When they differ, it queues a change of the user's `timezone`, a PATCH to `/users/{id}` [confirmed: EV-0125]. Two limits: one step between the comparison and the request did not decompile, and whether the queued request waits for a network condition was not read (EV-0125). Android runs an app's start-up code for every process of the app, so the handler can exist in a process that Android started for the widget, a job or a receiver, with the app never on screen. That is our reading of where the code sits [inferred from EV-0125]. It does not follow that every such process reports the zone: the stream has to emit first.
- **On a device, twice, in both directions, and not at every start.**
  - On 2026-12-02 the test phone's zone changed to GMT at about 19:07, by a fault of the emulator, and the app was never opened [observed: EV-0123]. Android started the app's process three times after that. The first two, at 19:07 and 20:28, showed no worker for queued requests. The third, at 21:30:35, scheduled the worker for queued requests 0.6 seconds after its start, and the app's saved copy of the user object, which held the old zone at the sign-up, was written one second later with GMT [observed: EV-0123, EV-0128]. So the change took 2 hours 23 minutes to reach the saved user. Why the first two processes did not make it was not read.
  - The two pushes received the next day carry `timezone: GMT` in their payload, the zone the phone had been on [observed: EV-0126]. Which request first told the server was not seen: the widget's request carries the zone too, and the widget refreshed in all three processes [observed: EV-0128].
  - On 2026-12-03 the phone was booted offline with its zone set right again. Within two seconds of its start, the app's process scheduled its worker for queued requests. The phone came online at 20:01:02, and the saved copy written at 20:01:34 held the phone's zone again [observed: EV-0126]. That the queued request was the timezone change is our reading of the code; the queue could also have held older requests [inferred from EV-0125, EV-0126]. The outcome had been written down from the code 16 minutes before the phone came online [observed: EV-0126].
- **The widget's request carries the day too.** It has ten fields, among them the zone, the streak with its dates, the day the app was last opened, the streak freezes held and when the widget was installed [confirmed: EV-0125]. For the one new trial user we watched, about 20 hours after its sign-up, it said a streak of 1 and two freezes held [observed: EV-0123].
- **What follows for timing, as far as it goes.** The server's record of the user's zone follows the phone, within hours on this one emulator, without the app being opened [observed: EV-0123, EV-0126, EV-0128]. That the server then times what it sends by that zone is likely and not shown [inferred from EV-0126]. No send was seen to move: the first push came 24 hours after the lesson whatever the zone, and the second fits a round hour in either zone ("A received push", below). The streak record has a zone field of its own (`updatedTimeZone`), which held the phone's first zone in the copy read on 2026-12-03 [observed: EV-0127]. By its name it is set when the streak is updated, so it probably stayed on that zone while the user record said GMT; the server may count the streak's day by it [inferred from EV-0127]. For our own work it means that a wrong zone on a test phone reaches the server, and has to be ruled out before a send time is read.
- **The other requests.** The push token's registration, the settings patch (which by a jadx reading does not set the zone), the receipts and the client's TLS setup are in `findings/traffic/README.md` (EV-0210, EV-0211, EV-0224, EV-0227, EV-0228).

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
- **That evening the second replaced the first.** A was posted at 20:01:16 under the tag `practice` and id 0, with a group summary, and the phone's log has an alert with sound and vibration for it. One second later, when B arrived, the app cancelled the summary, which took A with it, and posted B under the same tag and id. The log has no alert line for B [observed: EV-0126]; Android muted it as "recently noisy", 0.87 seconds after A's alert, so the pair made one sound [observed: EV-0159]. So the shade never held both. This is one pair of pushes. The pipeline read since (Q-046) has the code post every push under its type as the tag and id 0, follow excepted, after cancelling what shows there ("Push pipeline", above) [confirmed: EV-0199]. So the replacement needs no grouping switch, and no payload value read lets two of one type show [inferred from EV-0199, EV-0126].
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
- **What the phone did.** It created a channel for it, "Streak Saver" (`id_streak_saver_wobble_ding_haptic`), with high importance [observed: EV-0131], as the code says for this type [confirmed: EV-0072]. The phone's log has an alert with sound and vibration. The practice reminder stayed beside it: two notifications of different types showed together, where two of the same type had replaced each other. The app also set the icon's midnight check anew, for 00:45:30; in the code a `streak_saver` push starts the icon's worker before it is shown ("Push pipeline", above) [confirmed: EV-0199]. It looked up its one-hour copy and its 23:50 copy without creating them and set no alarm for either [observed: EV-0131].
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

### Days five to seven, read in one more reconnect (Q-058)

The same one install, on the real clock: a cold boot at 22:53 on 2026-12-09 with the network held, then online from 22:55:00 to 23:10:00, with nothing opened or tapped. What the server had sent is in `findings/longitudinal/README.md` ("The fifth to seventh day"); this is what the phone did.

- **At the boot of the seventh day, before any network,** the app held no alarm, and the launcher icon was the default one: the package dump lists no launcher alias as enabled or disabled, where the boot of 12-06 had shown the streak saver's alarm-clock alias [observed: EV-0244, EV-0135]. The app wrote its icon record during the boot [observed: EV-0244]. The last open was on 12-02, so the icon's week had ended, as the clock runs had it [observed: EV-0145, EV-0149].
- **64 messages, 16 notifications, 2 alerts.** Firebase handed over everything between 22:55:09 and 22:55:12. The app posted 16 notifications, each with a group summary: 15 for the nine practice pushes, one or two for each ladder of six sends, and one for `year_in_review` on the channel `duolingo` [observed: EV-0244]. Each practice post replaced the one before under the same tag and id. Android alerted for two of them and muted the others as recently noisy [observed: EV-0244].
- **The channel rule held again.** The six pushes flagged churn prevention went to `id_practice_wobble_ding_haptic`, the three evening pushes, with no flag and no frozen streak, to `id_practice_reminders_v2_haptic` [observed: EV-0243, EV-0244; the rule: EV-0072, EV-0073].
- **The nine silent re-posts posted nothing.** They named the nine pushes that the phone had been given at 21:10 on 12-06. Three days and one restart later the app logged for each "No resendable notification for notification_id=..., skipping" [observed: EV-0243, EV-0244]. On 12-03 the same kind of push, arriving an hour after its notification, had posted it again [observed: EV-0129].
- **The phone's own one-hour copy, for a push the server sent.** The three practice pushes of 12-09 were the first with `resend_driver: client` [observed: EV-0243]. Two seconds after the last of them was posted the app logged "Scheduled ONE_HOUR follow-up notification", once, and the alarm dump held one inexact alarm, `SHOW_FOLLOW_UP_NOTIFICATION`, for 23:55:13 with a window of 45 minutes: one copy for the tag, not one for each push [observed: EV-0244]. No such alarm had been set for any push with `backend` [observed: EV-0135, EV-0239]. The alarm was then tested offline: in airplane mode, with the clock moved by 1 hour 29 minutes to two seconds past the window's end, Android killed the app's idle process at the time change and started a new one for the alarm, and that process logged "Re-pinging user with follow-up notification (tag=practice, id=0)" and posted Lily's question again, with an alert [observed: EV-0245]. So the copy needs neither a network nor the process that received the push; the push handler itself, started cold without a network, shows nothing [observed: EV-0238]. The copy came after midnight on the device's clock: nothing in this run held it back for being a day late.
- **A button the payload names and the notification did not show.** From 12-07 the practice payloads carry `actions` with one entry, "Start lesson" and the link `duolingo://lesson` [observed: EV-0243]. The notification left in the shade had one button, "Remind me later" [observed: EV-0244]. Which code reads `actions`, and on what condition, was not looked up here.
- **The saved user is now six days old.** In 15 minutes online the app wrote its experiments, its XP summaries, a record of its notification response rate and one named for the bonus-chest push; it did not write its copy of the user, last written at 20:01:34 on 12-03 [observed: EV-0244].
- **Limits.** One install; the phone was off when the server sent all of this, so what a phone that is on would have shown at each hour is not seen. The follow-up's hour is the hop's.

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

The simulator's side of this table is simulated, from its rules as they were on 2026-12-03, before it had a rule for any of these sends; the other side is the one install [observed: EV-0124, EV-0126, EV-0127, EV-0129, EV-0130, EV-0131]. What its rules give since, for the same install, is in `findings/longitudinal/README.md`, "The simulator after these sends", "The simulator after the week" and "The simulator after the stop notice": the first reminder at 03:07, a churn-prevention push at 17:00 and the server's re-posts at 21:01.

| The simulator had, for this install | Seen |
|---|---|
| the first reminder 23.5 hours after the lesson, at about 02:37 | sent at 03:07:12, 24 hours after it |
| the icon checked at 12:00, 18:00 and 21:00 | at 19:26 the icon of the 18:00 row; the 21:00 check ran at 21:09:01 and set the streak-saver icon; the next check set for 00:59:30 |
| a streak saver at 22:00 | a streak saver at 22:28:34 on the phone's clock, received live [observed: EV-0131] |
| nothing else from the server that day | a second practice push, flagged churn prevention, at 16:52 US Eastern, the Mac's zone (the phone was off), which was 21:52 in the zone the user record then held [observed: EV-0126; the phone off: EV-0123, EV-0124] |
| no one-hour copy for a control install | none set by the phone; the server sent one, and the showing reminder was posted again an hour after its delivery [observed: EV-0129] |

The simulator had the day's shape right for this one install: a reminder, the icon's steps, a streak saver in the late evening. Four things differed: the delay before the first reminder (24 hours, not 23.5), the streak saver's minute (22:28, not 22:00), the one-hour copy, which the simulator tied to an arm of the phone and which came from the server, and the extra practice push, for which it had no rule (Q-055). Since 2026-12-06 the install's scenario states the delay that was measured, and the server's re-post and the extra practice push have rules; the streak saver's minute stays a named disagreement. The three days after it, read from Firebase's queue, are compared in `findings/longitudinal/README.md`: there the reminder and the streak saver both left the hours the simulator gives them [observed: EV-0134].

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

## Our own payloads, offline: what the phone does with each kind (Q-046)

The server sent our install three kinds of push in a week. The other kinds were tested without the server (ADR 0005): for each of the 65 type strings and the default, a payload we wrote from the keys the code reads was handed to the app's own Firebase receiver on the rooted emulator, with the network off. Nothing here says what Duolingo's server sends, or when.

### How it was done

- **One install, one state.** The yes install on `duo-root`, from the snapshot of 21:23 on 2026-12-06: a trial user without a username, notifications allowed, the streak lost, the app's process alive in the background and never opened. Airplane mode and a packet block throughout; the device on the snapshot's clock, three days behind the real date [observed: EV-0239, EV-0246, EV-0247, EV-0248, EV-0249, EV-0250, EV-0251, EV-0252, EV-0253].
- **A prediction first.** For each kind the code was read into a spec: the keys read, one payload, what the phone should do, and variants that change one key. A second reader checked every spec in smali before any delivery [confirmed: EV-0199, EV-0229, EV-0230, EV-0231, EV-0232, EV-0235, EV-0236, EV-0237].
- **The process has to be alive.** A payload handed to a process that the delivery itself starts was never shown offline: the handler waits in a state load that has no timeout, and later deliveries wait behind it [observed: EV-0238]. Every delivery below went to a warm process.
- **155 deliveries in seven sweeps,** after nine by hand [observed: EV-0239]. In a sweep the payloads follow each other about 12 seconds apart in one state, so what one leaves behind (a notification, a channel, a stored id, an alarm) is part of the next one's start. Each sweep was then set beside its spec by an analyst and checked row by row by a skeptic, who registered what survived [observed: EV-0246, EV-0247, EV-0248, EV-0249, EV-0250, EV-0251, EV-0252, EV-0253].
- **The count.** Of 155 predictions 115 held, 12 held in part and none failed outright; 28 could not be tested as delivered. The 12 have two causes, each then read in the smali by the analyst and again by the skeptic: eleven rows of one group expected no timeout where the default is 48 hours [observed: EV-0253], and the streak saver's countdown view needs the payload's layout keys (`collapsed_payload`), not only its `timer` [observed: EV-0252; the code lines are in the two entries' tables]. The 28: fifteen variants that need the app in the foreground were delivered in the background; ten carried a placeholder of the spec as a literal value (eight duplicate-id variants, one title to leave out, one day number), a fault of the sweep; one needed a clock before 20:00; one tested a write to a store that the hooks do not show; one met a leftover [observed: EV-0246, EV-0247, EV-0249, EV-0250, EV-0251, EV-0252, EV-0253].

### What every shown kind had in common

- **One notification per kind.** A post uses the type as its tag and id 0, with a group summary at id -1; `follow` alone uses the follower's id [observed: EV-0247, EV-0252]. The payload's `notification_id` rides along as an extra [observed: EV-0252, in its table of rows]. So a second push of a kind replaces the first.
- **A repeat alerts again.** When a notification of the same tag was showing, the app cancelled its group summary, Android removed the child with it, and the new pair was posted as new, so it sounded again, though the notification is flagged to alert only once [observed: EV-0249, EV-0250, EV-0251, EV-0252]. Android muted the summary's own alert every time, as "recently noisy": one sound for a delivery.
- **A timeout of 48 hours.** Every notification without a timer carried a timeout of 48 hours, on the child and on the summary (the field in its record; no removal at 48 hours was watched, and in the clock run the reminder left at the app's own clean-up, after 55 hours [observed: EV-0145]); a `timer` of 3,600 seconds gave one hour [observed: EV-0253, which also names the constant in the code]. The streak saver ended at local midnight only when the payload had both `client_hint` and `timer` [observed: EV-0252].
- **`is_high_priority` is a second channel.** The child went to a twin channel named `..._high_priority` at importance 4 (high, not the maximum); the summary stayed on the base channel. In four sweeps Android showed it over the screen for about six seconds [observed: EV-0247, EV-0248, EV-0249, EV-0251]; in two others that was not seen [observed: EV-0246, EV-0253]. The variant was not tried on `practice` itself. So the server chooses between a quiet and an intrusive delivery push by push, and the user sees two channels with the same name.
- **`has_decorators: false` makes it silent,** and `should_drop_notification: true` makes it nothing: no post, no work, no log line [observed: EV-0246, EV-0247, EV-0251].
- **The one-hour copy is not only for reminders.** After each post the follow-up worker ran. With `resend_driver: backend` it set nothing and removed a pending copy of the same tag; with `client`, or with no such key, it set an inexact alarm one hour ahead with a window of 45 minutes, for a reminder, a freeze notice, a friend-streak nudge and a return push alike [observed: EV-0246, EV-0248, EV-0252, EV-0253]. The alarm's intent carries the notification and an expiry at the next local midnight [observed: EV-0246, EV-0248]. In the one run in which such an alarm fired for a real push, the copy was posted 40 minutes after midnight ("Days five to seven", above; [observed: EV-0245]); whether that alarm carried the same expiry was not read.
- **Workers that need the server report success without it.** The feed, quest, user and widget refreshes started by a push failed on the name lookup and ended with "SUCCESS" [observed: EV-0247, EV-0249, EV-0250]. Whether anything retries them later was not seen.

### Where each kind was shown

- **On the General channel `duolingo`** (importance 3, a sound, no vibration), 49 kinds: `practice_remind_me_later`, `early_bird`, `night_owl`; `duo_streak_freeze_used`, `streak_freeze_gift`, `streak_freeze_gift_used`, `streak_freeze_gift_thank_you`, `streak_repair_gift`; `reactivation`, `continuous_resurrection`, `comeback_boost`, `friends_resurrection`, `energy_full`, `health_full`, the default and an unknown type string; `contact`, `follow back`, `feed_comment_android`, `feed_card_notification`, `kudos_offer`, `kudos_receive`, `daily_friends_gift`; the five friend-streak kinds and `chess_friend_pvp_invite_accepted`; the six `friends_quest_*`, the two `family_quest_*` and the five social-collaboration-event kinds; `leaderboards_friend_nudge`, `leagues`, `tournament`, the two `abandoned_cart_*`, `promo_video`, `nyp_live_activity`, `max_fp_upgrade` [observed: EV-0246, EV-0247, EV-0248, EV-0249, EV-0250, EV-0251, EV-0252, EV-0253].
- **On a channel of their own,** 15 kinds [observed: EV-0246, EV-0247, EV-0248, EV-0251, EV-0252, EV-0253]:
  - `practice` on `id_practice_reminders_v2_haptic` (the wobble-ding channel when the payload flags churn prevention or a frozen streak, as the real pushes showed), `streak_earnback` on `id_practice_reminders_v2`, `passive_aggressive` on `duolingo_haptic`. The real `passive_aggressive` push, the stop notice of 2026-12-10, whose payload said `is_high_priority: true`, was posted on `duolingo_high_priority` (named General, importance 4) as a message whose sender is the title, with no button [observed: EV-0259, EV-0260]
  - `streak_saver` on `id_streak_saver_wobble_ding_haptic` at importance 4, `streak_freeze_used` on `id_streak_saver`
  - `resurrection` on `id_resurrection_right_answer_ding`, `resurrected_quest` on `id_resurrection`
  - `follow` and `follow_back_nudge` on `id_followers`, `leaderboards` on `id_leaderboards`, `passed` on `id_friend_leaderboard`, `new_year_promo` on `id_promotions`
  - `chess_friend_pvp_invite_sent` on `id_chess_friend_pvp_haptic_high_priority` at importance 4, its summary too
  - `preload` and `prefetch` on `download_progress_sync`: they are visible notifications, not silent ones, and `preload` with an empty title showed nothing
- **Never shown:** `app_icon_update`. It switched the launcher icon at once to the one its body names (`inactive_blob_fish`, then `pre_streak_saver_5`), offline and with no activity open, and left the icon's alarms alone; a retired name did nothing [observed: EV-0252]. So the server can change the home-screen icon with one silent push.
- **`remove_and_resend_silent`** posted its original again, silently, when that was still showing, and logged one line when it was not [observed: EV-0239, EV-0253].
- **Buttons** on five kinds only: "Remind me later" on `practice` and `resurrection`, "Save Streak" on `streak_saver`, "Follow" on `contact` when the payload names a user, "Follow back" on `follow` unless already following [observed: EV-0247, EV-0252, EV-0253].
- **Conditions seen:** `kudos_offer` and `kudos_receive` showed only with a readable `aps` block, and the app logged a parse error without it [observed: EV-0247]. The lock screen shows the content of some kinds (the freeze gift and its thank-you, three friend-streak kinds, two quest kinds) and hides that of others [observed: EV-0246, EV-0248, EV-0250].
- **Side effects:** `passive_aggressive` and `streak_saver` set both of the icon's alarms again, for the coming night, and kept the icon [observed: EV-0252]. The real `passive_aggressive` push, delivered on 2026-12-12 to an install that had held no icon alarm and the default icon since its boot of 2026-12-09, set no icon alarm, and the icon stayed the default one [observed: EV-0244, EV-0260]; that the icon's week had ended is our reading [inferred from EV-0157]. The feed and kudos kinds start a feed refresh, the quest and event kinds a quest refresh, `friends_quest_gift` a user refresh [observed: EV-0247, EV-0249, EV-0250], and each icon switch a widget refresh [observed: EV-0252, in its table of rows].
- **A type the app does not know is shown anyway.** The default path took a made-up type string [observed: EV-0253]. The server used that for real: `year_in_review`, which arrived on 2026-12-08, is not among the 65 type strings of this version, and the phone showed it on `duolingo` [observed: EV-0243, EV-0244; the list of types: EV-0069]. So a new kind of push needs no app update. A second type the build does not hold arrived on 2026-12-12, `silent_tracking_push`: it has no title and no body, and the phone posted nothing for it [observed: EV-0259, EV-0260; the string is nowhere in the build: confirmed, EV-0258].

### What the sweeps did not test

- **The foreground.** 44 kinds are dropped while the app is open, by the code [confirmed: EV-0069, EV-0080]; no delivery was made with the app open.
- **A repeat of the last id.** The gate sits before the type switch [confirmed: EV-0068, EV-0080]. It was seen for `practice`, by hand and on real deliveries [observed: EV-0239, EV-0135]; the sweeps' repeats carried a placeholder and were posted.
- **The hour and the day.** A streak saver before 20:00 and a practice push meant for another day are dropped by the code [confirmed: EV-0080]; the second was seen by hand [observed: EV-0239], the first was not tried, with the clock at 21:25.
- **A tap, and anything that needs the server:** where each kind's tap leads was read from the intents and never tapped.
- One install and one state: a signed-in user, a live streak, or another experiment arm may give another channel or another branch.

## The phone by itself, three days offline: the clock-run pilot (Q-042)

One run on 2026-12-06, on the one yes install: a streak of 1 from 2026-12-02, two freezes held, no lesson since, never opened since the sign-up. It started from the snapshot saved at 22:07 on 2026-12-03. **The network was off from the first second to the last, and the clock was not the real one.** The snapshot came up 3 days and 32 minutes behind real time and was moved forward in eleven hops to 22:00 on 2026-12-06, in 14 minutes of real time [observed: EV-0136]. Nothing here says what the server sends. It says what the phone does when no server speaks to it.

### What makes a schedule fire when the clock is moved

- **The app hears a clock move.** Android broadcasts the time change, and the app has a receiver of its own for it, `StreakAlarmReceiver`. In ten of the eleven hops Android started a new process of the app for that receiver [observed: EV-0136]. The manifest lists the time change in the receiver's filter, beside a zone change, a boot, an app update and a change of the exact-alarm permission; what the receiver then does did not decompile [confirmed: EV-0140]. Read in smali since (Q-047): it sets the streak alarm again or cancels it, and runs no icon check [confirmed: EV-0220]. A night on a real clock has no time change, so each hop adds a start of the app that the real night would not have had at that minute [inferred from EV-0136].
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
- **How the phone knew is open.** The saved user held two freezes (EV-0123). One readable method of the phone's streak record returns 0 once today is more than one day past the streak's last day, and it has no term for freezes [confirmed: EV-0139]. By that method alone the streak would have read 0 from the first night; the device showed a frozen icon that night and a count of 1 until the second evening [observed: EV-0137]. The method that picks the icon did not decompile (EV-0139), so which record the check reads was not seen (Q-045). The run of 2026-12-07 read the saved files: the saved user kept its two freezes and no file marked a day as frozen, so the phone did the count by itself ("The widget, day by day", below) [inferred from EV-0146]. Run B then saw the count: the streak the app logs with each widget request ended on 12-03 with one freeze after the first midnight and on 12-04 with none after the second, with no saved file rewritten [observed: EV-0254].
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
- **No "unhinged" timer was set.** The reading above has timers of 1, 3 and 7 days that restart whenever an inactive icon is set [inferred from EV-0109]. In this run an inactive alias was set on 12-05, and no `UNHINGED_APP_ICON_UPDATE` alarm was in any of the 42 dumps. The worker for those icons ran three times, started by the alarm after midnight, and each time the icon was left at default [observed: EV-0145]. What that worker decides was then in the same unread methods [EV-0144]; Q-047 read it since (under "What the rest of the unread code says").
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
- **Who decides the card: open.** The app had saved a file from the server, written at 22:47:59 on 12-02: a timeline for the small and the medium widget with 27 timed entries across the two sizes, each with its layout, copy, picture and state, and an expiry stamp of 2026-12-04T03:05:32 with no zone [observed: EV-0146]. Read as UTC it ran out at 22:05 on 12-03, before the run began; read as local time, at 03:05 on 12-04, after the first night's card. The card builder that could be read takes what the phone has saved: the user, the streak with its dates, the XP summaries, the last card and the clock. It reads no list of cards from the server [confirmed: EV-0143]. No reader of the saved timeline was found, so the phone may build every card itself and never play the timeline, or play it until it runs out [inferred from EV-0143, EV-0146]. The pilot's two readings both stay open. Read in smali since (Q-047): a reader exists, behind two server flags that are off by default, and it compares the expiry with the phone's local wall time, in the one clock implementation read [confirmed: EV-0218]. Read as local time, the expiry falls at 03:05 on 12-04, after the first night's card at 01:59. So, if the flags were on for this install (their values were not read), the timeline could have been used that night at most, and only while its last entry had not ended (that end time was not read) [inferred from EV-0218, EV-0146] ("What the rest of the unread code says", below).
- **How the phone knew of the freezes.** Its saved user said two freezes at the end of the run as at the start, and was never rewritten; of the three saved files read (the user, the XP summaries, the streak), none marked a day as frozen [observed: EV-0146]. Yet the card said "Unfreeze your streak!" on the first night, "No streak freezes!" on the second and showed no streak from the third [observed: EV-0146]. One reading is that the phone sets the freezes it holds against the days missed, by itself [inferred from EV-0146]. Run B supports it: at each widget request the app logged a streak with one freeze fewer for each missed day (one left on the first morning, none on the second), while the saved user, the saved streak and the saved summaries were not rewritten [observed: EV-0254]. Where the app keeps that state was not found. Before that run, others were not ruled out: stores that were not read (the app's datastore files, the widget's state), a repaired-streak override in the icon's decider (EV-0157), and, if the timeline's stamp is local time, the server's timeline for the first night [inferred from EV-0146, EV-0157]. The server's pushes went from two freezes to one to none over the same days, but said none only from 20:01 on 12-05, after the card had said none at 01:36 (EV-0126, EV-0134). The code that could be read asks for other inputs, a frozen flag in the XP summaries and a freeze count of 0 [confirmed: EV-0142], and the files read hold neither [observed: EV-0146]. So the step that does this is still unread (Q-045). Read since (Q-047): the card takes "No streak freezes!" when the user record it is given holds 0 freeze items, and its random draw cannot give that copy [confirmed: EV-0217]. So the card of 12-05 still needs another source ("What the rest of the unread code says", below) [inferred from EV-0217, EV-0146].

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
- **The sign-up's five "unhinged" timers fired and showed nothing.** They were set for the next two midnights and for 1, 3 and 7 days after the first launch [observed: EV-0117, EV-0151]. Each started `UnhingedAppIconUpdateWorker` on its day, and none enabled an unhinged icon, also not the 7-day one, when the streak was 0 [observed: EV-0150, EV-0151]. What that worker tests was then in the unread methods [EV-0144]. Read since in smali (Q-047): it runs the icon's common decider, which sets an inactive icon only on certain day counts, and no code read picks an "unhinged" icon except by name from a push [confirmed: EV-0225; inferred from EV-0225 for the absence] ("What the rest of the unread code says", below). The yes install lost these timers at its restart [observed: EV-0120], so this is the first run that had them.
- **An open started the week again here too.** After the open of 12-08, seven evenings of streak-saver icons, 12-08 to 12-14, each set back after midnight, then no alarm [observed: EV-0150].

### Two opens of the install that said no

Both offline, so both say what the app shows by itself, and neither can show a message that needs the server [observed: EV-0150].

- **6 days 17 hours after the two asks:** the home path, streak 0, the bar "YOU ARE OFFLINE". No sheet, no banner, no ask for notifications and no widget promotion in the 14 seconds watched [observed: EV-0150].
- **14 days 17 hours after them, 8 days after that first open:** a full screen "Welcome back! It’s so good to see you again!" with "START MINI REVIEW" and a close cross (`ReactivatedWelcomeActivity`). The cross led to "Let’s create a profile so you can keep learning!" with "CREATE PROFILE", the ask the sign-up had ended with [observed: EV-0150; the sign-up: EV-0112]. Its cross led to the home path. No ask for notifications [observed: EV-0150].
- **The home message did not show** [observed: EV-0150]. By the elapsed time it should have been due at both opens: notifications off, more than 5 days since the last such dialog and past the 3-day cooldown [inferred from EV-0109, EV-0158 and the time since the asks; the device's saved dates were not read]. The first open was watched for 14 seconds only. Offline that fits two readings equally: the message needs a connection or a gate we did not read, or it is not shown on this install.
- **The welcome-back screens differ.** The yes install, opened 31 days after its lesson, got "Am I dreaming? You came back!" [observed: EV-0147]; this one, 14 days after its lesson, got "Welcome back!" with a review. Two opens, two installs: which of days away, the earlier open or the install decides is not known. The two strings were traced since (Q-047): the first belongs to the welcome screen of the onboarding for a returning user; the second is the no-name variant of the lapsed-user welcome and is also loaded by a class that was not read, which may be what `ReactivatedWelcomeActivity` showed; what picks between them was not read [confirmed: EV-0214; inferred from EV-0214, EV-0150 for the screen] ("What the rest of the unread code says", below).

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
  - The last foreground is written by a startup task that runs when the app comes to the foreground. That nothing else writes it, a lesson included, is our reading: no full search for other writers was made [inferred from EV-0157]. Q-047 found the writer's three calls all in that startup task; other holders of the same store were not read, so this stays our reading [confirmed: EV-0225 for the calls].
  - That is the week the clock runs showed on five legs: the day of the last open and six more, an open with no lesson counting as much as one [observed: EV-0145, EV-0147, EV-0149, EV-0150, EV-0151].
  - So a tap on a notification or on the widget counts, because it brings the app forward. A push that wakes the app in the background, a boot or a clock change does not, because they start a process without bringing the app forward [inferred from EV-0157]. The 24 days without an alarm in the run to day 30, while Android started the app's process at every hop, fit that [observed: EV-0145].
  - That was then tested directly (run B, offline, 2026-12-09). The time is kept in a small preferences file of its own; on the yes install it read 02:58:30 on 12-02, the first launch, and the lesson nine minutes later had not moved it. One payload of ours, handed to the app with no process running, started a process; 25 seconds later the value and the file's write time were unchanged and the icon's one alarm was the same [observed: EV-0254]. And on the real clock: at the boot of the seventh day the app held no icon alarm, it then handled 64 pushes in the background, and none came back; nor after the follow-up alarm had started a new process [observed: EV-0244, EV-0245]. One install; a push that the phone shows from a warm process was part of the second case, not of the first.
- **What the frozen icon reads, in the branch that was read: yesterday's day summary, not a count of freezes** [confirmed: EV-0157]. Before 21:00, on a live streak, the frozen icon comes when the app's summary of yesterday says frozen and not extended. That branch reads no freeze count. The picker of the frozen alias and a repaired-streak override in the decider were not read [confirmed: EV-0157].
  - The saved files do not explain the device. At the check of 01:59 on 12-04 they held a streak last extended on 12-02 and no summary for 12-03, no day marked frozen, which reads as a lost streak, yet the frozen icon showed [observed: EV-0145, EV-0146]. So the decider's inputs come from somewhere the file reads did not reach, perhaps that override [inferred from EV-0146, EV-0157]. Run B found where they are visible: with each widget request the app logs the streak it works with, and that streak has the freezes applied. After the first midnight it ended on 12-03 with one freeze left; after the second it ended on 12-04 with none; the saved streak file, the saved day summaries and the saved user (still two freezes) were not rewritten at either check [observed: EV-0254]. So the phone books a freeze for each missed day by itself, in a state that is in none of the files read, which is also where the widget's "No streak freezes!" of 12-05 came from while the saved user said two [inferred from EV-0146, EV-0254].
  - The inactive icon comes from the other branch, once the streak reads 0, on days that fall on a multiple of a cooldown that an experiment sets [confirmed: EV-0157].
  - So the second morning without a lesson, frozen on two runs and inactive on two, depends on two saved records: the streak's end date and whether yesterday's summary is marked frozen [inferred from EV-0157]. The install that showed the inactive icon was never opened after its lesson, and its saved files held no frozen day [observed: EV-0146]. Run B read the records at both mornings (Q-048): no saved file differed. The app rewrote only its icon record and its widget state, and in the icon record only the alias name changed; the streak it logged was alive on both mornings, covered by a freeze each time [observed: EV-0254]. What did differ on this install is the age of the last open: 47 hours at the frozen check, 71 at the inactive one [observed: EV-0254]. The run with a tap on the evening of 12-03 had the same freezes and a last open 27 hours old on the second morning, and showed the frozen icon [observed: EV-0149]. So on this install the inactive icon of the second morning goes with a last open more than two days old, not with a saved "frozen" day and not with the count of freezes [inferred from EV-0149, EV-0254]. Two things stay open: the no install showed frozen icons on both mornings without being opened [observed: EV-0150], so something else differs there (its arms for the inactive icons were not compared); and the branch of the decider that returns the inactive alias for a streak that is still covered was not found in the code read (EV-0157 has it for a streak that reads 0).
- **The "flaky user" and "unhinged" workers have no picker of their own** [confirmed: EV-0157]. Both run the same decider. A user with no sessions is never in the lost-streak week. It gets an icon only on a day of its account's age that falls on the cooldown, and otherwise nothing [inferred from EV-0157]. That fits the five timers that fired on the no install and showed no icon [observed: EV-0151]. The permission plays no part.
- **`StreakAlarmReceiver` on a clock change** hands every action to one step, which the Q-045 reading took for code that did not decompile; Q-047 found it readable in the smali (`og.o`). It re-arms or cancels the streak alarm and refers to no icon class [confirmed: EV-0220], as Q-045 had inferred from the parts it holds (EV-0157).
- **`stale_notif_condition` is read nowhere by name.** The string is in no decompiled class or resource, and the worker's test uses its 48-hour constant directly [confirmed: EV-0138]. A search of the DEX files' strings found it in none of them either [the search is in the Q-045 notes in `workspace/`, with no evidence entry]. So nothing in the app seems to change the 48 hours. A generic read of the arms, or the server acting on the value itself, is not ruled out [inferred from EV-0138].
- **The widget's worker computes nothing itself.** It reads where the update came from, may report the job's state, and hands over to one call [confirmed: EV-0154]. Where the widget's count of freezes falls while the saved user keeps two was not reached (Q-047's reading of it is in the next section).
- **The time-zone update.** After the comparison of zones, four gates were read: a saved zone, 5 seconds since the last try, a different zone, and a login that is not an impersonation. After them the request is queued with no further condition. So why two process starts after the zone change queued nothing (EV-0128) is upstream of that step, in what makes the user stream emit, and was not read [inferred from EV-0125, EV-0128; this reading has no evidence entry of its own, its notes are in `workspace/`].

## What the rest of the unread code says (Q-047)

On 2026-12-09 the parts of the code that the report's unknowns listed as unread and readable were read in the smali tree of Q-045, in four topics. Each topic was read by one analyst and checked by a second reader; where the check corrected the analyst, the corrected sentence is the one written here. All of it is code, read in one build, and none of it was seen on a device unless a label says so. The sections above point here for the details.

### The free streak freeze

- **The test's first gates.** It says no unless the streak is at least 1, a count the code logs as `num_item_streak_freeze` is below 2, and no override decision has been made that day [confirmed: EV-0216]. That the count is the freezes held is our reading of the logged name [inferred from EV-0216].
- **The random path.** Before any arm is read, the code hashes the user, the local date and a salt for app open into a value between 0 and 1, and compares it with the constant 0.01. The value is drawn anew each local day [confirmed: EV-0216].
  - Under 0.01, a coin seeded by the same user and day gives the answer, and the arms' test (EV-0152) is skipped. The arm decides only whether an event and two stamps go with the answer, not the answer itself. So a CONTROL user can get a yes [confirmed: EV-0216].
  - That this is about 0.5% of the eligible user-days assumes a fair coin and an even hash [inferred from EV-0216].
- **What a yes does.**
  - In the home message for a used freeze (logged as "StreakFreezeUsedDialogMessage"), a yes clears the stored "streak freeze used" notice and hides the message. It gives nothing there [confirmed: EV-0216].
  - In another caller (`yn1`), a yes runs a job that reads the streak, then two jobs, one writing the streak's saved settings and one stamping a date [confirmed: EV-0216].
  - On the branch with the event, the app stamps when it made an override decision and, when the coin is won, a second time under a key named for an equipped decision; the key names come from jadx, and whether anything is equipped is not read [inferred from EV-0216].
- **Still unread.** The last step of the job that reads the streak: whether it equips a freeze, asks the server for one, or only marks a screen. And whether the coin is fair (EV-0216).

### The widget

- **Where its count of freezes comes from.** The card's builder adds up five freeze items in the inventory of the user record it is given (which record `msd0.b` passes, the saved file or another copy, was not read); that the field it adds is the quantity is read from the field order [confirmed: EV-0217 for the sum; inferred from EV-0217 for the field]. At 0 it takes the copy "No streak freezes!". Otherwise it keeps the last copy, or draws from five other freeze copies such as "Unfreeze your streak!", minus those used that day [confirmed: EV-0217]. The choice then passes through a map to copies with the user's first name, and a renderer whose branches were not read [confirmed: EV-0217]. So the random draw cannot give "No streak freezes!" [confirmed: EV-0217]. The saved widget state has no field for freezes [confirmed: EV-0217, read in jadx].
- **Why the offline card is still unsettled.** On 12-05, offline, the card said "No streak freezes!" while the saved user held two (EV-0146). By the code read, that needs one of four things: a user from another source than the saved file, an added field that is not the quantity, a card from the server's timeline (next point), or one more place that names the copy and was not opened [inferred from EV-0217, EV-0146].
- **The timeline's reader and its gates.**
  - A reader of the server's timeline of cards exists. It runs only when two server flags allow it: `android_enable_widget_sdui` is true, and `android_widget_sdui_min_version_code` is at most this build's 2508. Their defaults are false and 100000, so it is off unless the server turns it on. Any error on the way gives no timeline [confirmed: EV-0218].
  - It compares the timeline's expiry, which has no zone, with the phone's local wall time [confirmed: EV-0218]. The clock read is `LocalDateTime.now` in the one implementation read; which of three is bound was not checked (EV-0218). Read as local time, the expiry falls at 03:05 on 12-04, after the first night's card at 01:59. So the timeline could have been used that night at most, and only while its last entry had not ended (that end time was not read) [inferred from EV-0218, EV-0146].
  - It uses the timeline only while each placed small or medium widget has an entry already due and the last entry has not ended [confirmed: EV-0218]. That it then shows the last entry already due, built from the server's parts, was read in jadx only [inferred from EV-0218]. Otherwise the phone builds the card itself (EV-0143).
  - The install had received a timeline, which suggests that the flags were on for that user; the values it held were not read [inferred from EV-0218, EV-0146]. So which path drew each card of the month's run is not settled, and the first night's card may have come from the server [inferred from EV-0218, EV-0146].
- **The offer at a lesson's end, `NOTIFICATIONS_DISABLER`.** "Don't like notifications? Try our widget instead!" [confirmed: EV-0086, EV-0096] is a slide at the end of a lesson, built only when all of these hold [confirmed: EV-0219]:
  - system notifications are off (a check that fails counts as off)
  - no widget of any kind is on the home screen
  - neither the onboarding primer nor the lesson-end ask about notifications was seen today
  - the offer was seen fewer than 2 times, and not in the last 4 days
  - no other widget promotion within 3 days, and a spacing of promotions per user (these two read in jadx only) [inferred from EV-0219 for these two]
  - two flags of its caller are false; what they mean was not read
  - no unlockable widget picture was due instead

  On our installs, the yes install has a widget and notifications on, so the code leaves it out. The no install has neither, so a lesson on it, online, would test the offer [inferred from EV-0219, EV-0112, EV-0116, EV-0148].

### The re-asks

- **The control re-ask's full gate.** In the two copies of the gate that were read, the "Turn on reminders" screen at a lesson's end needs all of these, in the CONTROL arm of `notif_android_contextual_se_opt_in_v2` [confirmed: EV-0153, EV-0212]:
  - no other notification ask queued, and notifications off
  - fewer than 2 showings, and the 3-day gaps ("Asks while notifications stay off", above)
  - a lesson not reached through onboarding
  - a user with a username
  - a lesson that gave the user a streak, which now stands at exactly 1
  - an account whose creation date, in the phone's zone, is not today

  The gate's third copy was not mapped (EV-0212).
- **What that means for a trial user.** It is a screen for a streak that stands at 1 on a day after the account was created: a streak started again, or a first streak started after the sign-up day [inferred from EV-0212]. A user without a username never gets it. That a trial user who closed the profile screen, as both walks did, has no username is our reading; it was not read on a saved user [inferred from EV-0212]. None of our runs met the gate: on the day of the sign-up the account was created that day, and the one later tap, offline, ran no lesson [inferred from EV-0212, EV-0148].
- **The counter and its reset.**
  - One step adds one to the count of showings and stores the day. It is reached only through one call with today's date, from three places, one of them tied to the lesson's end screens. Which screens they are was not read [confirmed: EV-0213].
  - The step that clears the count runs only when the app's stored time of the user's last resurrection, a time the server sends, is less than 10 minutes old (a time in the future also passes). It runs at most once per such time: the app stores the time it handled, and then sets two more flags, `delay_hearts` and `mistake_callout` [confirmed: EV-0213].
  - So a user whom the server marks resurrected can be asked twice more, if code that runs the reset's check runs within those 10 minutes [inferred from EV-0213]. Which screens run the reset's check was not read (EV-0213).
- **What computes the native-modal flag.** `canShowNativeNotificationPermissionsModal`, which lets the second ask follow the onboarding lesson ("The sign-up on a device", above), is true on Android 13 or later, while notifications are not enabled (or the check gives no value), and while the permission is not denied for good [confirmed: EV-0214]. The name comes from jadx (EV-0214). A sister value is true in the opposite state, with notifications off and the permission denied for good, where only the settings page can turn them on; two screens read it, and what they do was not read [confirmed: EV-0214].
- **MAYBE LATER.** The label is built in the state of the onboarding opt-in screen. The branch that picks it over the other label was not read, so where it shows is still open [confirmed: EV-0214].
- **The two welcome-back screens** [confirmed: EV-0214].
  - "Am I dreaming? You came back!" is the plain variant, with a flag of the screen off and no full name, of the welcome screen of the onboarding for a returning user. With a full name set it names the user. Under the flag it asks instead whether the user wants to learn something new (that wording read in jadx only) [inferred from EV-0214].
  - "Welcome back! It's so good to see you again!" is the plain variant, with no name, of the lapsed-user welcome; that the name it tests is the username comes from jadx. The string is also loaded by a class that was not read. On the device the screen was named `ReactivatedWelcomeActivity` [observed: EV-0150]; that the unread class is the one behind it is possible and not read [inferred from EV-0214, EV-0150].
  - What picks between the two was not read. The app stores two times from the server, a last reactivation and a last resurrection, and the screens' names match them; that the screens follow those times is our reading [inferred from EV-0213, EV-0214]. Both showed offline, so the choice was made on the phone, or from a stored record [inferred from EV-0147, EV-0150].
  - The yes install's open on day 31 thus entered the onboarding for a returning user, whose machinery holds a notification ask with "maybe later" (EV-0109). Android's own dialog comes from that machinery only while notifications are off (EV-0081), so on the yes install, with notifications on, it would not come; whether the in-app screen is skipped then was not read. For a returning user with notifications off, a later screen of that flow may ask; only its first screen was seen [inferred from EV-0214, EV-0109, EV-0081, EV-0147].

### The streak alarm's receiver

- `StreakAlarmReceiver` serves the streak alarm the user sets, and nothing else: no icon class appears in its handling [confirmed: EV-0220].
- On a boot, an app update, a change of time or zone, and a change of the exact-alarm permission, it cancels the alarm if the user has not turned it on. If the user has, it sets it again with the alarm-clock call, but only while the exact-alarm permission is held; otherwise it logs and sets nothing [confirmed: EV-0220].
- When the alarm fires it rings or skips, as under "The streak alarm's opt-in" above, and sets itself again [confirmed: EV-0220]. The ring rule's inner test was not read (EV-0220).
- So each hop of a clock run, which starts the app for this receiver, sets the streak alarm again where it is on and runs no icon check [inferred from EV-0220, EV-0136].

### The sign-up's "unhinged" timers, and the icons the server can name

- **The timers.** At the sign-up, the icon code sets alarms only and no icon: the "unhinged" update after 1, 3 and 7 days, and two more 30 seconds past the next two midnights, by the control arm's cooldown of 2 days [confirmed: EV-0225]. Those are the five alarms both walks left [observed: EV-0113, EV-0117].
- **What a timer does when it fires.** Its worker runs the icon's common decider, as four other icon workers do (EV-0157) [confirmed: EV-0225].
  - With a live or frozen streak, that is the ladder of hours.
  - With a streak that reads 0, the only special icon it can set is an inactive one, only on a count of days that is a multiple of a cooldown an experiment sets, and not when an inactive icon was already set that day (then the 1-, 3- and 7-day timers are set again). Otherwise it puts the standard icon back, except on a streak-state change with a non-seasonal icon, where another path runs [confirmed: EV-0225].
  - With a flag set and no count of days, a run started by an alarm puts the standard icon back and sets the two midnight timers again [confirmed: EV-0225].
- **The "unhinged" icons themselves.** A search of the whole smali found no reference to them outside the icons' own list [inferred from EV-0225]. The one way to them that was found is by name: the worker of an `app_icon_update` push, when a check it makes first (`bl1.i`, not read) passes, sets the icon whose name equals the push's body, and these carry names such as "unhinged_sick" [confirmed: EV-0104, EV-0199, EV-0225]. So the server can name one. Whether any other code passes such a name was not traced [inferred from EV-0225].
- **The no install's day 9.** On 12-09 its streak read 0 and no icon came [observed: EV-0151]. That fits a missing count of days, which an offline phone with no earlier streak record would have, but also an odd count, or an earlier return in the same method. Its saved streak was not read [inferred from EV-0225].
- **The last time in front** (EV-0157). Its writer is called at three places, all in the startup task that marks the user active [confirmed: EV-0225]. Other holders of the same store were not read, so whether a start that brings up no screen writes it is still open (EV-0225).

### The launcher badge

- The app ships the ShortcutBadger library and uses it for one count, 0 or 1 [confirmed: EV-0226].
- The count is 1 when the account was not created today and a number that defaults to 10, less another one, is above 0. That the two numbers are the daily goal and the day's XP is our reading; neither was resolved [confirmed: EV-0226; inferred from EV-0226 for the meanings].
- It is set at two places only: when the home screen pauses, and at a `practice` or `resurrection` push that passes the push's earlier gates, unless one flag of the handler is set (not read) [confirmed: EV-0226]. That leaving the home screen after reaching the goal clears it is our reading [inferred from EV-0226].
- A search of the smali found no call of the app's own code that sets a channel's badge, a badge number or a badge icon: those calls sit in Google Ads and in the androidx builder, fed by a default, by a copy of an existing notification and by Firebase's own count [inferred from EV-0226]. So the dot beside the icon on Android 8 and later would be Android's default for a channel while one of its notifications shows, not a choice of the app [inferred from EV-0226: Android's default, not code].
- This bears on H-18 (`findings/prior-art.md`). The red dot reported in 2017 [published: EV-0043], for a platform the source does not name, has two counterparts in this build: the app's own count of 1 through ShortcutBadger on the launchers that library supports [confirmed: EV-0226], and Android's notification dot, which comes with any showing notification and is not the app's choice [inferred from EV-0226]. Which of these, if any, continues the 2017 test is not known.

### The calendar event and its hourly job

- **The event.** The app has code that writes events of its own into the user's calendar; neither walk met a screen that leads to it (below). Each carries an alarm flag and the location "www.duolingo.com". With no title it is called "Do my Duolingo" with an emoji, and with no start it starts two minutes from now [confirmed: EV-0215].
- **Its alerts.** Each event gets an alert reminder at its start, and one more a number of minutes before, when the app passes such a number [confirmed: EV-0215]. By Android's calendar rules, the user's calendar app then alerts at each occurrence of the recurring event [inferred from EV-0215: Android's documented behaviour].
- **Outside the channels.** Those alerts are posted by the calendar app. So they sit outside Duolingo's notification channels and outside Android's block of Duolingo's notifications [inferred from EV-0215].
- **The hourly job.** `CalendarEventOTAWorker` runs every 60 minutes, with 5 minutes of leeway, only when the server flag `android_calendar_event_ota_enabled` (default off) is on and the user is logged in; otherwise its work is cancelled [confirmed: EV-0215]. On a day the streak was extended, in the EXPERIMENT arm of `momentum_android_calendar_did_my_duolingo`, it renames the day's entry "✅ Did my Duolingo", and the entry keeps its reminders [confirmed: EV-0215].
- **On our install.** The yes install held that job after its sign-up [observed: EV-0117], so the flag was on for that trial user, and the app counted it as logged in [inferred from EV-0215, EV-0117]. Neither walk met a calendar screen (EV-0112, EV-0116), so the job most likely had no event of ours to rename [inferred from EV-0116, EV-0117].
- **Unread.** Who writes the first event, with which time, repeat rule and minutes (a session-end calendar promotion exists; the call was not traced); six one-time triggers of the job; and whether the app offers a way to remove the event (EV-0215).

### Usage stats

- The usage-stats permission is checked beside Focus Mode's accessibility service, and Focus Mode's onboarding opens Android's usage-access page [confirmed: EV-0221].
- The only usage-stats call in the app's code asks for the app's own standby bucket. A search of the smali found no call that queries the use of other apps; calls by reflection were not checked [inferred from EV-0221].
- So the permission belongs to Focus Mode. That Focus Mode is not a reminder surface is our reading: its accessibility service and its snooze receiver were not read [inferred from EV-0221].

### The flags and the five channels

- The seven notification flags that version 1 listed as untraced were read ("Flags", above) [confirmed: EV-0222]. Two were read to their effect, the streak saver's no-clear flag and the link from Android's settings. For the two fallback-asset flags, only when each is read is known. The other three have one reader each, whose effect was not read.
- The five channels that version 1 had without a type each have one: `id_streak_saver` for `streak_freeze_used`, `id_resurrection` for `resurrected_quest`, `id_friend_leaderboard` for `passed`, `id_promotions` for `new_year_promo`, and `download_progress_sync` for `preload` and `prefetch` ("Notification channels and groups", above) [confirmed: EV-0223].

## Open questions and limits of what we could see

- One build: everything here is 6.106.7 (2508). On a device, only this has been seen, on one emulator: the first launch, two walks of the sign-up, and one install in the two days after its one lesson. Five pushes of three types have been received, all on that one install on one evening: two practice reminders delivered hours late after the phone had been offline, their two silent re-posts, and one streak saver at its own hour (EV-0126, EV-0129, EV-0131).
- The phone's own one-hour copy, read in code (EV-0155, EV-0156), has since been seen three ways: set and fired for a payload of our own without `resend_driver` (EV-0239), set for many kinds in the sweeps (EV-0246, EV-0248, EV-0252, EV-0253), and set and fired for a push the server sent with `resend_driver: client` on 2026-12-09 (EV-0244, EV-0245). Each firing was made by an offline clock move; when Android fires the alarm inside its 45-minute window on a phone left alone is seen only in the pilot's control, for another alarm. The experiment arm that sends the copy through a job instead of an alarm was not seen: this install is control for it (EV-0119).
- The cadence of 8 or 12 asks (9 or 13) is live only in two arms, and both test installs are control (Q-044). What "not eligible" means for a new user is read from the field's name.
- Whether a yes of the free-freeze test hands a freeze over. A CONTROL user can get a yes on the random path, and the step after the yes was not read (EV-0216). The installs hold the condition `cooldown`, marked not eligible (EV-0119), and what the code makes of "not eligible" was not traced.
- What makes the second morning frozen on some runs and inactive on others: the saved streak end date and the saved day summaries of those snapshots were not read (EV-0157).
- From the sign-up (Q-040): a no on Android's own dialog, the primer's variant after a denial for good, what a yes on the second ask does (the dialog or the settings page), and which branch picks the code's "MAYBE LATER" (EV-0214).
- What triggers the home banner "You're missing out on Duo's reminders!" (EV-0214), what the two caller flags of the widget offer mean (EV-0219), and where the control arm's "Turn on reminders" screen sends the user. Two offline opens of the no install showed no ask (EV-0150), which an open with a network has to repeat before it says anything about the triggers.
- The control re-ask: the third copy of its gate, the screens that count a showing, and the screens that run the reset's check (EV-0212, EV-0213).
- What picks between the two welcome-back screens, and whether the server's stored times decide it (EV-0214).
- The widget: whether the server's flags turned on its timeline for our user, which of the timeline and the phone's own builder drew each card, and where "No streak freezes!" came from while the saved user held two (EV-0217, EV-0218).
- The icon: what `AppIconUpdateBroadcastReceiver` does at boot, whether any code but an `app_icon_update` push names an "unhinged" icon, and whether a start that brings up no screen writes the last time in front (EV-0225).
- The streak alarm's ring rule (EV-0220). The badge's two numbers, and the flag that skips it at a push (EV-0226).
- The push pipeline: whether the state the handler waits for comes at all with no logged-in user, which could hold Firebase's thread; the builder's body; and the branch that re-posts on `remove_and_resend_silent` (EV-0199).
- What the fallback-asset arms change, and what the leagues, Pokémon and energy flags gate (EV-0222). Whether `preload` and `prefetch` post anything visible (EV-0223).
- An active day on a device. No lesson starts offline on these installs (EV-0148), so no clock run has held one: what the phone does after a lesson on a later day is known from the code and from the sign-up's lesson only.
- What a tap on the reminder opens with a network. Offline the app started a lesson screen that closed at once (EV-0148).
- Whether the local practice reminder runs (Q-050). In code, it stops 6 days after the last XP (`copy-templates.md`). In three days offline on the yes install it did not run: the app set no alarm but the icon's and posted nothing [observed: EV-0137].
- The calendar and usage-stats permissions are read (EV-0215, EV-0221). Still open: who writes the first calendar event, with which time and repeat rule, and whether the app offers a way to remove it (EV-0215); and what Focus Mode does with usage access (EV-0221).
