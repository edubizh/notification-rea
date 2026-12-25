# Traffic: push registration and settings APIs (D5)

Questions: Q-041, with Q-005 for the capture's setup. Version 1: the code reading of 2026-12-09, and one capture, made on 2026-12-25.

## What this version is and is not

- **Code, and one capture.** Every Android statement below that is not marked `observed` is read from the code of 6.106.7 (2508), base.apk. The five readings of this slice were each made by one analyst and checked by a second reader [confirmed: EV-0210, EV-0211, EV-0224, EV-0227, EV-0228]; a few statements come from earlier readings of the same build, cited where they are used. It says what the code builds and when, not what a phone was seen to send. The few device facts are marked `observed`, and come from the one yes install on 2026-12-02, 2026-12-03, 2026-12-06 and 2026-12-09, read on the phone [observed: EV-0126, EV-0128, EV-0129, EV-0131, EV-0134, EV-0243], and on 2026-12-25, read on the wire (next section) and on the phone [observed: EV-0318, EV-0319, EV-0320, EV-0321, EV-0323, EV-0324].
- **One capture, of one reconnect.** On 2026-12-25 the yes install's requests were read on the wire for 15 minutes, in the background, with nothing opened [observed: EV-0318, EV-0319, EV-0320]. It is the next section. It holds the receipts and the tracker's batches. It holds no device registration, no settings change and no sign-up: those need the app in front, and that walk is the next slice of Q-041. The sections after it are still the code reading; where the capture bears on a sentence, the sentence says so with its EV id, and the checklist and the unknowns at the end sum it up. ADR 0002 stands, and nothing in the capture called on it.
- The web's side is in `findings/web/README.md`, and what the phone does with a push in `findings/android/README.md`.
- Our own offline deliveries (ADR 0005) should send no receipt: a receipt POST that fails offline is dropped when its worker ends, since the worker reports success on a failed POST; the HTTP layer may hold the POST and the tracker its event, neither of which was read; and the snapshot restore discards whatever is held [inferred from EV-0211]. A payload without `$target` builds no receipt request at all, but still logs the tracker event [confirmed: EV-0211].

## The first capture: a reconnect, read on the wire (2026-12-25, Q-005 and Q-041)

The yes install (one trial user, Duolingo 6.106.7 on the emulator) was online from 12:01:53 to 12:16:53 EST on 2026-12-25, after 8 days and 17 hours offline, and nothing was opened or tapped [observed: EV-0318]. The proxy's CA lay over the phone's system certificate store, in memory; the proxy opened the TLS of Duolingo's own domains only and passed every other connection through unread [observed: EV-0318]. In the first four seconds Firebase handed the phone 66 messages, eleven pushes received six times each [observed: EV-0321]. The capture holds 127 requests [observed: EV-0320]. What the 66 messages say about the notification flow is in `findings/longitudinal/README.md`, "The fifteenth to twentieth day". It is one capture of one install, in the background.

- **The app's TLS was read, and no handshake was refused.** The phone asked for three Duolingo hosts: `android-api-cf.duolingo.com` (three tunnels), `android-api.duolingo.com` (one) and `zombie.duolingo.com` (two). All six handshakes with the proxy's certificate were accepted, and none failed on either side [observed: EV-0318]. Two clients were read in the clear: the app's API client, with the user agent `Duodroid/6.106.7`, and the tracker's, with `okhttp/5.4.0` [observed: EV-0318]. So on these three hosts both clients accepted a certificate that only a CA in the system store vouches for, which a pin would have refused [observed: EV-0318]. The code reading had found no pin [inferred from EV-0227]. Three CloudFront hosts and every Google host were passed through unread, so the capture says nothing about them [observed: EV-0318]. The app was not opened, so the hosts of the Home screen, of a sign-up and of a purchase were not tested [observed: EV-0318].
- **Every delivery was reported, and every post a second time.** The capture has 66 requests `POST /users/{id}/notification-received/{type}`, exactly one for each of the 66 deliveries when matched on the notification id and the retry count, and 11 requests `POST /users/{id}/notification-shown/{type}`, one for each of the 11 copies the app posted and none for the 55 repeats it did not post [observed: EV-0319]. Both paths are on `android-api-cf.duolingo.com`, and the type was `practice` or `passive_aggressive` [observed: EV-0319]. Every answer was 200 with an empty body, in 34 to 89 milliseconds, and no delivery had a second request [observed: EV-0319]. With every answer a 200, the capture tests nothing about a failed receipt [observed: EV-0319].
- **What a receipt carries.** The body is one flat JSON object. The five keys of the payload's `track` object come back in every one: `android_notification_priority`, `device_id`, `is_silent`, `notification_id` and `retry_count` [observed: EV-0319]. The phone adds, in all 77: the type, `notification_dropped`, `locally_scheduled`, `was_locally_resent`, `resend_driver`, `notification_messenger` (FCM), `ringer_mode`, `streak_earnback_eligible`, the phone's model, maker, carrier and app version, whether it is on wifi, and three statements that notifications are on: `notificationsEnabled`, `notifications_enabled` and `notifications_type_enabled` [observed: EV-0319]. `notification_dropped` is false in the 11 posted copies and true in the 55 repeats [observed: EV-0319]. The posted copies add the sound's name and whether the sound and the haptics are custom; a shown receipt adds the display style and, in 10 of the 11, where the image came from and whether it loaded [observed: EV-0319].
- **Delay and order.** A received request left 0.63 to 3.37 seconds after its delivery's second on the phone, and a shown request 0.07 to 1.04 seconds after [observed: EV-0319]. By the run's watch log the phone's clock read the same second as the Mac's when the network came on [observed: EV-0324]. The received requests left in the order of the deliveries, one at a time and never overlapping; the shown requests ran beside them, and 10 of the 11 left before the received request of their own delivery [observed: EV-0319]. That the received requests pass through one serial work queue is a reading of that order [inferred from EV-0319, EV-0211].
- **The tracker reported each delivery too.** The tracker's requests go to `POST https://android-api.duolingo.com/api/1/sync/batch`, gzipped, with no authorization header and no cookie; each body is a list of 1 to 10 events [observed: EV-0320]. Of its 84 events, 66 are `notification received`, one for each delivery, with the same type, notification id and retry count as the receipts [observed: EV-0320]. So both of the reports that the code reading named as candidates for what ends the server's repeats left the phone for every one of the 66 deliveries [observed: EV-0319, EV-0320]. Which one the server acts on is not in a capture of the phone's requests [inferred from EV-0319, EV-0320]. The 60 events of the practice pushes left within about a second of their event's second; the six of the stop notice left 33.8 seconds after theirs [observed: EV-0320].
- **The tracker keeps events while offline.** The first batch carried three events dated 2026-12-16 and the events of the day's two offline boots [observed: EV-0320]. Two of the 19 answers counted fewer events than the request held: 2 of 10, and 1 of 3. Which events were not counted cannot be read [observed: EV-0320].
- **Whether notifications are on travels with every event.** Each of the 84 tracker events carries `notifications_enabled` and `notifications_enabled_compat`, both true on this install [observed: EV-0320]. No `permission_result` event, no per-channel event, no click and no dismissal is in the capture; nothing was tapped [observed: EV-0320].
- **A response rate is asked for just before the first receipt.** At 12:01:56.254 the app sent `POST /v1/features` and asked for one feature of the user, `notification_response_rate_2h`; the answer was 0.0 [observed: EV-0320]. That the name means the share of recent pushes this user answered within two hours is our reading of the name [inferred from EV-0320]. What the app does with the number is read in the code (`findings/android/README.md`, "Values the server computes for each user"): for a practice push, on a phone that supports haptics, a rate of 0.3 or less puts the push on the haptic form of its channel [confirmed: EV-0106, EV-0110]; this install's practice posts went to the haptic channels [observed: EV-0323].
- **The zone travels on more than two requests.** The widget's timeline request carried ten fields, the phone's zone and the date of the last app open among them [observed: EV-0320]. The zone's name is also on every tracker event, and the poll of `zombie.duolingo.com` carries the offset in hours [observed: EV-0320]. Four tracker events carry another zone's name: they were written during a first boot of that morning, which by our mistake ran for a minute, offline, in the Mac's zone [observed: EV-0320]. The capture has no `PATCH` [observed: EV-0320], so the zone patch that the code reading describes under "The zone", below, is not in it.
- **What is not in it.** No `PUT` or `DELETE` of `/users/{id}/devices`, no `PATCH`, and no `/batch` of the API client [observed: EV-0320]. The user request asked for the streak data only [observed: EV-0320]. After 12:02:32 the app sent nothing but a poll of `zombie.duolingo.com`, about once a minute, answered 404 each time [observed: EV-0320]. The app was not opened, so these absences say nothing about what an open sends [observed: EV-0320].

## Registering the device for push

### The upload

- **The code uploads a token with `PUT /users/{id}/devices/{token}`.** The token is the device id in the path [confirmed: EV-0210]; that it is the Firebase token rests on a step read in jadx only [inferred from EV-0210].
- **The body is JSON with four fields** [confirmed: EV-0210]:
  - `platform`: "ANDROID"
  - `os_version`: the Android SDK level
  - `version`: "6.106.7"
  - `manufacturer`
- Which host it goes to, and how the request is retried, were not read (EV-0210).
- The web registers in another way: `POST /me/register_device` with `registration_id` and the subscription [confirmed: EV-0035], seen once as `POST /api/1/me/register_device` on a browser whose permission was granted over CDP, with no user's click or Allow [observed: EV-0234].

### When it is sent

- **On a token change.** Firebase's new-token callback always runs the registration chain. The chain fetches the token again and does not use the one it was handed [confirmed: EV-0210].
- **From the Home screen and from the sign-up's welcome flow, gated to about once a day.** Both call a gated version of the chain (`uhe.b`). It uploads only while the counter `pref_key_fcm_token_saved` reads 0, and the counter goes back to 0 one day after it was set [confirmed: EV-0210]. The welcome flow calls it when it receives a user [confirmed: EV-0210].
  - Read with the step that sets the counter after an upload, Home re-registers at most once a day; that step was read in jadx only [inferred from EV-0210].
  - Both callers run it only when Google Play services is available [confirmed: EV-0210].
- **Not on a schedule.** The worker named `FcmTokenRefreshWorker` returns success and does nothing [confirmed: EV-0210].
- **We found no call at login itself.** The call sites in the reading are the token change, Home, the welcome flow and the logout. So after a login the next Home screen or token change would register the phone [inferred from EV-0210].
- **Not in the one capture.** In 15 minutes in the background on 2026-12-25 the phone sent no `PUT` or `DELETE` of `/users/{id}/devices` [observed: EV-0320]. Neither Home nor the welcome flow ran, so this fits the call sites read and tests none of them; that no token change ran the chain in those minutes is a reading [inferred from EV-0210, EV-0320].

### What removes it

- **The logout.** When Play services is available, the logout step sends `DELETE /users/{id}/devices/{token}` with a body that holds only `platform`. It then deletes the token in Firebase and logs `app_unregister_device`. It cancels all of the app's notifications either way [confirmed: EV-0210]. The event name and the Firebase deletion were read in jadx only (EV-0210).
- **Turning notifications off does not unregister, by this code.** The reading found the DELETE built at one call site, the logout [confirmed: EV-0210]. So the server keeps the token of a phone whose notifications are off, and learns their state in other ways, if at all (section "What else the phone tells the server") [inferred from EV-0210, EV-0211].

### The second messenger

- The code knows a second push service: the receipt body names the messenger as `FCM` or `GeTui` [confirmed: EV-0211].
- The reading found no GeTui SDK classes in this base.apk, so its registration request cannot be read here [inferred from EV-0210]. Where GeTui is wired in, whether another build or a split APK, which was not read, is not known [inferred from EV-0210, EV-0211].

## What the phone reports about a push

### The receipt after each display attempt

- **The report step runs after every display attempt.** The push handler (`tjt`) runs it after the display step, also when that step throws, and for the silent re-post `remove_and_resend_silent`. So it runs for duplicates and for pushes the phone drops or holds back [confirmed: EV-0211]. Seen for duplicates: each of the 55 repeats of 2026-12-25 was reported, with `notification_dropped` true [observed: EV-0319].
- **The request is `POST /users/{id}/notification-received/{type}`.** The id is the payload's `$target` and the type is the push's type [confirmed: EV-0211]. On the wire it went to `android-api-cf.duolingo.com` [observed: EV-0319].
- **A second path, `POST /users/{id}/notification-shown/{type}`, has the same shape** [confirmed: EV-0211]. On the wire its body also held the display style and, in 10 of the 11, the image's source, its address and whether it loaded [observed: EV-0319]. On the one install, 12 deliveries gave 12 runs of the received worker and 2 of the shown worker, for the 2 notifications the phone posted [observed: EV-0126], and on 2026-12-25 there was one shown request for each of the 11 posted copies and none for the 55 repeats [observed: EV-0319]. That fits a shown receipt only for a posted notification; the code's condition for it is not part of this reading [inferred from EV-0126, EV-0211, EV-0319].
- **When no receipt request is built** [confirmed: EV-0211]:
  - the payload has no `$target`
  - an exception escapes before the display step
- **All three arms of `notif_android_received_latency` send the same request.** Two go through the worker `TrackNotificationReceivedWorker`; the third (`BLOCKING_NOTIFY`) sends it in place while the handler waits [confirmed: EV-0211, EV-0089]. On the one install the worker ran to success 66 times for 66 deliveries [observed: EV-0319], so its arm is one of the two that use it [inferred from EV-0211, EV-0319].
- **What the body holds** [confirmed: EV-0211]:
  - from the handler: `notification_type`, `is push notification`, `notificationsEnabled`, `streak_earnback_eligible`, `locally_scheduled`, `notification_dropped`, `was_locally_resent`, `ringer_mode`, `notification_messenger`, `resend_driver`
  - every property the server put under "notification received" in the payload's `track` object, so the server's own tracking fields go back to it
  - added by the worker: `$model`, `$manufacturer`, `$wifi`, `$carrier`, `$app_version`, `notifications_enabled`, `notifications_type_enabled`, `android_notification_priority` (high or default)
  - seen on 2026-12-25: every key above in all 77 bodies, and in the received requests of the 11 posted copies and in the 11 shown requests also `notification_sound`, `has_custom_sound` and `has_custom_haptics` [observed: EV-0319]
- The web has a parallel report: its service worker posts a "notification received" event, to `excess.duolingo.com`, when the payload's `$target` is numeric [confirmed: EV-0034].

### The tracker events

- **The report step also logs the tracker event "notification received", also when the payload has no `$target`, but not for `remove_and_resend_silent`** [confirmed: EV-0211]. Under the `EVENT_TRACKER_FLUSH` arm it adds `notifications_enabled`, `notifications_type_enabled` and the priority, and flushes at once [confirmed: EV-0089, EV-0211]. On the one install's 66 events of 2026-12-25 the priority was there and `notifications_type_enabled` was not [observed: EV-0320]; which arm the install is in was not read, and that it is not `EVENT_TRACKER_FLUSH` is a reading of that absence [inferred from EV-0211, EV-0320].
- **A tap and a swipe send no request of their own.** Their handler only logs the tracker events "notification click" and "notification deleted" [confirmed: EV-0211, EV-0088]. The in-app messages' acknowledgement paths were not traced to it (EV-0211).
- How the tracker sends its events was not read in the code (EV-0211). On the wire, on 2026-12-25, it sent them to `POST https://android-api.duolingo.com/api/1/sync/batch`, gzipped, 1 to 10 events a request, with no authorization header and no cookie, and its first batch held events written offline on 12-16 [observed: EV-0320].

### What the worker's "success" does and does not show

- **The work request carries input data only,** and is queued as unique work with `APPEND_OR_REPLACE` [confirmed: EV-0211]. So it has no network condition and no backoff, and runs as soon as WorkManager lets it, after any earlier work under the same unique name [inferred from EV-0211]. The 66 received requests on the wire left one at a time, in the order of the deliveries [observed: EV-0319], which fits that [inferred from EV-0211, EV-0319].
- **The worker returns success also when the POST fails.** A success line in logcat shows that the worker ran, not that the request reached the server [confirmed: EV-0211]. On 2026-12-25 the 66 success lines matched 66 requests on the wire, each answered 200 [observed: EV-0319]; no failure was seen, so success on a failed POST is still read in the code only.
- So "the receipt worker reported success" in the device records means the worker ended, not that a receipt was seen to arrive [inferred from EV-0211, EV-0126, EV-0129]. And since a failed POST still ends in success, WorkManager does not run it again [inferred from EV-0211].
- Still, the server sent each one-hour re-post one hour after that worker's success, to within 0.2 seconds [observed: EV-0129]. That fits a request that reached the server at that moment: the POST, or the tracker event if it was flushed at once [inferred from EV-0129, EV-0211].
- Whether the HTTP layer waits for the network during the worker's run was not read (EV-0211).

### What stops the server's repeats (inferred)

- **What was seen.** Two practice pushes sent while the phone was offline were each sent six times, with `retry_count` 0 to 5, at 5, 16, 17, 32 and 80 minutes after the first [observed: EV-0126]. Two silent re-posts and a streak saver that reached the phone online, within a second of their sending, were not received again [observed: EV-0129, EV-0131, EV-0132]; the silent re-posts are a kind sent once in any case on this install [observed: EV-0243]. On 2026-12-06 a practice reminder received after its fifth send did not have its sixth received, neither in the 13 minutes the phone stayed online nor in the queue read on 12-09 [observed: EV-0134, EV-0243]. So two pushes of a repeating kind, the streak saver and the reminder, were received before their six sends were over and neither was received again. That fits a report from the phone ending the repeats and does not test it, and a ladder that starts only for a message Firebase could not deliver at once fits the streak saver too: two cases, one install [inferred from EV-0126, EV-0129, EV-0131, EV-0132, EV-0134, EV-0243]. The capture of 2026-12-25 does not test it either (below).
- **Two candidates in the code** for that report [inferred from EV-0211]:
  - the POST to `/notification-received/`
  - the tracker event "notification received"

  Both carry the server's `track` properties, so either could tell the server which message arrived [inferred from EV-0211]. Both did on the wire: every receipt carried the five keys of `track`, and each tracker event the type, the notification id and the retry count [observed: EV-0319, EV-0320].
- For the silent re-posts only the POST can have gone out: the tracker event is not logged for `remove_and_resend_silent` [confirmed: EV-0211], and the receipt worker ran for both [observed: EV-0129]. Neither was received again [observed: EV-0129, EV-0131]. That would favour the POST only if the server repeats silent re-posts at all. On the one install it did not: nine silent re-posts queued while the phone was off were each received once, where the practice pushes of the same queue came six times each [observed: EV-0243]; so the missing repeat says nothing of the POST [inferred from EV-0211, EV-0129, EV-0243].
- Which one it is cannot be read in the code. An online capture shows which of the two leave the phone and when; it does not show which one the server acts on [inferred from EV-0211]. The one capture, of 2026-12-25, showed both leaving for each of the 66 deliveries: the receipt 0.63 to 3.37 seconds after the delivery, and the tracker's event within about a second, the stop notice's 33.8 seconds after [observed: EV-0319, EV-0320]. All 66 came after their six sends were over [observed: EV-0321], so the capture tests nothing about what ends the repeats [inferred from EV-0319, EV-0321].

## Changing notification settings

### The one patch

- **A settings save builds one patch with only the fields that changed** [confirmed: EV-0224].
- **It is `PATCH /users/{id}`, API version 2023-05-23, with the changed fields as its body** [confirmed: EV-0224]. The time zone patch uses the same route [confirmed: EV-0224].
- **The batching.** The code wraps the patch, together with a course request when a course id or language is set, in one request to `/batch`, the same wrapping as the time zone patch [confirmed: EV-0224]. So on the wire the PATCH may travel inside a `/batch` request [inferred from EV-0224]. The one capture has neither a `PATCH` nor the API client's `/batch`; no setting was changed in it [observed: EV-0320].
- **Queued or direct.** A change without a password pair, username, email or name goes to the app's queue of requests; one with them is sent directly [confirmed: EV-0224]. What the queue step then does with it was not read (EV-0228).
- **Other writers of the same patch:**
  - The home message `SMART_PRACTICE_REMINDER` sends a direct patch with only the reminder-time key, set to null, which turns smart reminders on. `home_message` is only the origin in its analytics, not a field of the request. Which of its buttons runs it was not read [confirmed: EV-0228].
  - Two session-end steps write options outside the settings screen, by their callers, one traced in jadx only: the early bird and night owl step, and the friend-streak step [inferred from EV-0228].

### The reminder time: one key, two forms

- **Smart reminders and the reminder time travel in one key, `universalPracticeNotifyTime`** [confirmed: EV-0224]:
  - smart on: the key is JSON `null`
  - a fixed time: the key is an integer of minutes
  - unchanged: the key is left out
- **Which form the save sends** [confirmed: EV-0224]:
  - smart turned on: `null`
  - smart turned off: the chosen minutes
  - smart unchanged and a new time: the new minutes, whatever the smart state [confirmed: EV-0224]. So a time change with smart left on would send a fixed time, if the screen allows that change [inferred from EV-0224].
- Which of the save's two inputs is the old state and which the new was inferred from which side's values are sent (EV-0224).

### Push and email keys by category

The table holds the keys the evidence entry names; the reading behind it lists more categories (EV-0224). A dash means that no key for that channel is named here.

| Category | Push key | Email key |
|---|---|---|
| Practice reminder | `pushUniversalPractice` | `emailUniversalPractice` |
| Streak saver | `pushStreakSaver` | - |
| Early bird, night owl | `pushEarlyBird`, `pushNightOwl` | - |
| Leaderboards | `pushLeaderboards` | - |
| Energy full | `pushEnergyFull` | - |
| Streak freeze used | `pushStreakFreezeUsed` | `emailStreakFreezeUsed` |
| New follower | `pushFollow` | `emailFollow` |
| Friend passed you | `pushPassed` | `emailPass` |
| Promotions | `pushPromotion` | `emailPromotion` |
| Announcements | `pushAnnouncement` | `emailAnnouncement` |

All keys in the table [confirmed: EV-0224]. `smsAll` is the switch of the SMS reminder, a third channel [confirmed: EV-0224].

### How this differs from the web

- **The web page's code writes the reminder as a map per learning language.** A change sends the whole `practiceReminderSettings` map, with the new `timeInMinutes` or `emailEnabled` in every course entry [confirmed: EV-0049]; the entries also hold `useSmartReminderTime` and `pushEnabled` [confirmed: EV-0047], which the page's loaded scripts never name [confirmed: EV-0049].
- **The Android code writes flat keys.** The reminder is one time key and two switches, `pushUniversalPractice` and `emailUniversalPractice` [confirmed: EV-0224]. A search of base.apk's code found no `practiceReminderSettings` string; the web's four names occur only in toString text, all four in one class and `timeInMinutes` also in a second. Split APKs were not read [inferred from EV-0224].
- **The web page has no control for the push switch or for smart reminders** [confirmed: EV-0049]. The Android save writes both [confirmed: EV-0224]. That fits the web finding's guess that those two are changed in the apps [inferred from EV-0049, EV-0224].
- Same names on both: `emailAnnouncement`, `emailFollow`, `emailPass` and `emailPromotion` are on the web's user [confirmed: EV-0047] and in the Android writer [confirmed: EV-0224].
- Same path family: the web saves with `PATCH /users/{id}` and a `fields` parameter [confirmed: EV-0049]; the Android code with `PATCH /users/{id}`, API 2023-05-23, wrapped in `/batch` [confirmed: EV-0224].
- Whether the server keeps the web's map and the Android keys in step cannot be seen from either client [inferred from EV-0224, EV-0049].

## What else the phone tells the server that bears on notifications

### The zone

- **Two requests found in the code carry the zone** [confirmed: EV-0125, EV-0228]; on the wire on 2026-12-25 the zone's name was also on every tracker event, and the poll of `zombie.duolingo.com` carried its offset in hours [observed: EV-0320]:
  - the time zone patch, `timezone` in `PATCH /users/{id}`, queued by a start-up handler when the saved zone and the phone's differ, at most once in 5 seconds [confirmed: EV-0125]
  - the widget's request to `/widget/users/{id}/timeline`, whose ten fields include `timezone` [confirmed: EV-0125]; its builder did not decompile, so that this is the phone's zone is probable, not read [inferred from EV-0125]. On the wire the timeline request carried the phone's zone [observed: EV-0320].
- A settings save does not set the zone field, by the positions read in jadx [inferred from EV-0228]. About 20 other files hold a "timezone" string and were not followed, so "only these two" was not shown, and the capture shows more (EV-0228, EV-0320).
- **Why two process starts showed no queued-request worker is still open.** On the one install, after a zone change on 2026-12-02, the first two process starts showed no line of the queued-request worker, and the third scheduled it 0.6 seconds after its start [observed: EV-0128]. The log was filtered, so a queued request sent without WorkManager would not show in it [observed: EV-0128]. The code read so far does not settle it: the queue step only wraps the request, and what it then does was not read [inferred from EV-0228, EV-0125]. Candidates: when the stream of the user and the login state emits, the 5-second throttle, the queue step's case and the queue stores [inferred from EV-0228, EV-0125, EV-0128].

### Whether notifications are enabled

- **No user field seems to carry it.** The reading found no serializer key of the user's fields that names notification enablement [inferred from EV-0228].
- **The receipt body does.** The handler puts in `notificationsEnabled`, and the worker adds `notifications_enabled` and `notifications_type_enabled`, which is whether that type's channel is on [confirmed: EV-0211]. So the receipt reports both with each push that carries `$target` [inferred from EV-0211]. Seen in all 77 bodies of 2026-12-25 [observed: EV-0319].
- **The tracker reports changes per channel.** The app compares each channel's importance with a stored copy and logs `notifications_enabled` or `notifications_disabled` for each channel that changed [confirmed: EV-0090].
- Two more property maps hold `notifications_enabled` (`j3y`, `jit`); where they go was not read (EV-0228). Every tracker event of 2026-12-25 carried `notifications_enabled` and `notifications_enabled_compat` [observed: EV-0320]; which code puts them there was not read.

### The permission answer

- **Unknown.** No code was found that sends the sign-up's permission answer, or a reminder-time answer, as a field of the user [inferred from EV-0228].
- What was resolved: of the steps that patch the user outside the settings screen, two were identified, the early bird and night owl step and the friend-streak step [inferred from EV-0228]. Neither carries the answer [inferred from EV-0228].
- What was not: nine more callers of the same patch path, among them one that holds `alarm_time` and an onboarding origin (EV-0228).
- The tracker event `permission_result` logs the permission and the answer, `DENIED_FOREVER` included [confirmed: EV-0090]. How the tracker sends its events was seen on the wire (EV-0320); whether it sends `permission_result` was not, since nothing was asked (EV-0320).

## TLS

- **The release build trusts the system's certificate store only.** Its network security config trusts user certificates only under debug overrides, the manifest is not marked debuggable, and the config has no pin set and no base config. Cleartext is allowed only to 127.0.0.1 [confirmed: EV-0227].
- **No pin was found.** We looked in two places [inferred from EV-0227]:
  - the network security config, above
  - the app's own HTTP client (`OkHttpFactory`): its builder sets interceptors, an event listener, a cookie jar, a cache and a proxy selector [confirmed: EV-0227], and a search of the code outside the HTTP library found no call that sets a certificate pinner, a socket factory or a hostname verifier [inferred from EV-0227]
- **The client follows the system proxy,** and goes direct only when the proxy lookup throws [confirmed: EV-0227].
- **What a system CA on the rooted emulator should read:** the requests of the app's own client, since it accepts the system store and sets no pin [inferred from EV-0227]. This assumed that every Duolingo API call uses that client; the capture showed a second, the tracker's (`okhttp/5.4.0`), which accepted the proxy's certificate too, on its one host [observed: EV-0318]. Whether other clients exist was not read (EV-0227).
- **What it should not read** [inferred from EV-0227]:
  - anything, if the CA is installed only as a user certificate, on this release build
  - SDKs that set up their own TLS, which were not read
- **Firebase's own channel is outside it.** FCM's connection runs in Google Play services, not in the app. So the pushes themselves are read on the phone, as before, and not in the capture [inferred from EV-0227]. On 2026-12-25 no request in the capture carried a push, and Google's hosts, which the proxy passed through unread by design, were not read [observed: EV-0318, EV-0324]; so the capture does not test this [inferred from EV-0318].
- Cronet is reached by an ads SDK, by Play services' provider and by one caller not resolved, and not by the app's client [confirmed: EV-0227]. The two signature checks found belong to Play Core and the Play Store and hold a dev-keys string [confirmed: EV-0227]; a third check (ibg0), which the first reading took for a test-keys gate, was not re-read (EV-0227).
- **Tested on 2026-12-25, for three hosts and two clients.** With the proxy's CA over the system store of the rooted emulator, all six handshakes of the app's API client and of its tracker's client were accepted, on `android-api-cf.duolingo.com`, `android-api.duolingo.com` and `zombie.duolingo.com`, and their requests were read in the clear [observed: EV-0318]. The tracker has a client of its own (`okhttp/5.4.0`), and it was read as well [observed: EV-0318]. Not tested: the three CloudFront hosts and Google's hosts, which the proxy passed through, and whatever hosts an open, a sign-up or a purchase adds [observed: EV-0318]. ADR 0002 stands; nothing called on it.

## What the capture should look for

Setup under Q-005, as used on 2026-12-25: `scripts/emulator.sh ca-mount` (the CA over the system store, in memory, nothing written to the system image), `scripts/emulator.sh proxy on`, `scripts/mitm.sh <name>`, which sanitizes the HAR into `workspace/`, and `scripts/mitm-tls-log.py` for the handshakes (`docs/03-environment.md`, "Traffic capture"). Drive the app through its own screens, at human pace. Each item comes from the sections above.

- [x] Whether the app's requests decrypt with the system CA, and which hosts stay closed. Seen on 2026-12-25: three Duolingo hosts decrypted, for both of the app's clients, and none refused; the CloudFront and Google hosts were not read, by design (EV-0318).
- [ ] `PUT /users/{id}/devices/{token}`: host, headers, the four body fields, the answer. When it goes: on the welcome flow or the Home screen, and not again within a day. Not in the capture of 2026-12-25, in which neither Home nor the welcome flow ran (EV-0320).
- [x] `POST /users/{id}/notification-received/{type}` and `/notification-shown/{type}`: host, the `track` properties sent back, the time after the delivery, any retry. Seen on 2026-12-25 for 66 deliveries (EV-0319). No retry was seen, and none was called for: every answer was 200.
- [ ] The tracker's requests: their path, whether "notification received" leaves at once, and whether `permission_result` and the per-channel events are in them. The path and the timing were seen on 2026-12-25 (EV-0320). Still to see: `permission_result` and the per-channel events, which need a tap or a settings change.
- [ ] `PATCH /users/{id}`, and whether it travels inside `/batch`: one reminder-time change (minutes), smart on (`null`), one push switch, one email switch. Not in the capture of 2026-12-25: no `PATCH` and no `/batch`, and no setting was changed (EV-0320).
- [ ] The time zone patch and `/widget/users/{id}/timeline`: which one carries a changed zone first. The timeline request was seen with the install's own zone (EV-0320); no zone was changed online.
- [ ] At sign-up: any request that carries the permission answer. Not in the capture of 2026-12-25, which had no sign-up (EV-0320).
- [ ] `DELETE /users/{id}/devices/{token}`, only if a walk ends in a logout. Not in the capture of 2026-12-25, which had no logout (EV-0320).

## Unknowns

- The host and the headers of the device registration and of the settings patch, which the one capture does not hold (those of the receipts and of the tracker are in it: EV-0319, EV-0320), and the retry and connectivity defaults of the HTTP layer (EV-0210, EV-0211, EV-0227).
- What gives the welcome flow its user, and so when in the sign-up it registers (EV-0210).
- Why two of the tracker's 19 answers counted fewer events than were sent, and which events those were (EV-0320). How it batches and that it keeps events offline were seen in the one capture.
- Which of the two candidates the server takes as the report that ends its repeats (EV-0211). Both left the phone for each of the 66 deliveries of 2026-12-25 (EV-0319, EV-0320), and the install was not read again, so what the server did after them is not known; they arrived in four seconds, the oldest after a wait of 8 days 8 hours 50 minutes (EV-0321), and Q-089's read may show what followed them.
- Why the tracker's six events for the stop notice left 33.8 seconds after their event's second, where those of the practice pushes left within about a second (EV-0320).
- What `notification_response_rate_2h` measures, and what the server bases it on (EV-0320). What the app does with it is read in the code: for a practice push, on a phone that supports haptics, a rate of 0.3 or less puts the push on the haptic form of its channel (EV-0106, EV-0110; `findings/android/README.md`); this install's rate was 0.0 and its practice posts went to the haptic channels (EV-0320, EV-0323).
- What happens to a receipt whose request fails: every one seen was answered 200 (EV-0319).
- Whether the hosts that the proxy passed through, and the hosts that an open, a sign-up or a purchase adds, accept the proxy's certificate (EV-0318).
- Where the in-app messages' acknowledgement paths are called from (EV-0211).
- Why two process starts after a zone change showed no queued-request worker, and what the queue step does (EV-0128, EV-0228).
- Who sends the permission answer, if anyone: nine callers of the user patch are not resolved (EV-0228). The capture of 2026-12-25 has no `permission_result` event, and nothing was asked in it (EV-0320).
- Where the maps of `j3y` and `jit` with `notifications_enabled` go (EV-0228). In part: every tracker event of 2026-12-25 carried `notifications_enabled`, and which map put it there was not read (EV-0320).
- Which settings row sets which key, and the full list of keys by category (EV-0224).
- Whether the server keeps the web's reminder map and the Android keys in step (EV-0224, EV-0049).
- Whether any Duolingo call uses a client other than the app's and the tracker's (two seen on the wire, EV-0318), the TLS of the SDKs, and the test-keys check ibg0 (EV-0227).
- The split APKs, which were not read: GeTui's registration request, not in this base.apk, and any `practiceReminderSettings` writer (EV-0210, EV-0224).
