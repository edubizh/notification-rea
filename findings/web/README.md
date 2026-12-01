# Web: duolingo.com notification engineering (D5)

Questions: Q-020, Q-021, Q-022, Q-023. Version 0, written 2026-11-30.

Everything here comes from three passes over `https://www.duolingo.com/` on 2026-11-30 (web version 1.343.0), none of them with an account, and no request of our own was sent to Duolingo in any of them.
- **Pass 1, the home page:** the 21 scripts it loads, the service worker, and a 60-second passive capture. Nothing was clicked.
- **Pass 2, the onboarding:** one walk on a fresh browser profile from "Get started" to the screen after the notification primer, at human pace. It chose a course and answered the onboarding questions, which made the site create a trial user. No form was filled in, no lesson was started, and the walk stopped there.
- **Pass 3, the settings:** one navigation of that trial user to `/settings/notifications`, with the body of the page's own request for the user object read and cut down to the notification fields.

The parts of the site behind an account were not seen.

## Push channel: Web Push? service worker? provider?

**Yes, the site uses Web Push** (Q-020).

- It is standard Web Push. The client subscribes through `pushManager` with an application server key that is written into the page, and there is no Firebase SDK in the loaded scripts [confirmed: EV-0035]. Who operates the sending side cannot be seen from the client.
- A service worker, `/gcm-service-worker.js` with scope `/`, is registered when the app mounts, in every browser that supports service workers [confirmed: EV-0035]. It was registered on a first, logged-out visit [observed: EV-0037].
- **On a push,** the worker shows a notification with the title, body and icon from the payload. If they are missing it falls back to the title "Duolingo", a localized practice-reminder line (in English "Learning a language requires practice every day.") and the owl icon [confirmed: EV-0034]. So the content is whatever the server puts in the payload, and a push without one would always show the fixed line (`N-WEB-PUSH`). No push has been received, so which of the two the server sends is not known.
- Every notification is created with the same tag and with `renotify` on [confirmed: EV-0034]. In a browser that implements both, a new push replaces the one before it and alerts again, so one Duolingo notification is visible at a time [inferred from EV-0034; browsers differ in their support for `renotify`].
- **Delivery is tracked.** When the payload names a numeric target, the worker posts a "notification received" event to `excess.duolingo.com` with tracking properties taken from the payload [confirmed: EV-0034].
- **A click** closes the notification and opens `/` in a new window. The code first looks for an open tab to focus, but it compares the tab's URL with the string "/", and a tab's URL is absolute, so that branch cannot match [confirmed: EV-0034 for the code; that it never matches is inferred]. There is no deep link per notification [confirmed: EV-0034].
- The worker has no `pushsubscriptionchange` listener [confirmed: EV-0034].

## When and how notification permission is requested

- **One call site in what was loaded.** In the scripts of the three passes, `Notification.requestPermission` is called in one function, which takes a `via` argument naming where the ask came from. It tracks `chrome_notification_dialog_load` before the browser dialog, and `chrome_notification_dialog_tap` with the target `allow`, `deny` or `close` after it. Then it tries to subscribe whatever the answer was, which can only succeed after a grant [confirmed: EV-0036]. This is `A-WEB-OS-NOTIF-PERMISSION`. Chunks that were never loaded, such as the home message's, may call the same function.
- **A primer leads to it** (`A-WEB-NOTIF-PRIMER`). A wrapper calls the function with `via` set to `notification_primer` [confirmed: EV-0036].
- **Who gets the primer step.** The step is kept when three things hold as the welcome flow mounts: the user has no username, push is initialized, and the permission is still `default` [confirmed: EV-0041, EV-0036, EV-0048]. So a registered user never gets this step, and the value is not recomputed during the flow.
- **The step lists.** The home-page scripts hold three welcome-flow lists. Two put a `notificationPrimer` step between the daily-goal step and the account-link step, and the third has no primer [confirmed: EV-0036]. The welcome chunk picks a list by the kind of course and drops steps by subject, and in this build it always drops the account-link step [confirmed: EV-0041]. One input to that choice comes from a caller that was not traced.
- **A home message can ask again** (`A-WEB-HOME-TURN-ON-NOTIFICATIONS`). A message named `turningNotificationsOn` is a candidate on the home screen when a client state flag of that name is set, push is initialized, and the permission is still `default` [confirmed: EV-0036]. The client posts its candidate messages to the server (`/2017-06-30/messaging/get-messages/`), so which message is shown is not decided by this condition alone [confirmed: EV-0036 scripts; observed: EV-0039 for the call].
- **Subscribing.** The client subscribes through `pushManager` with the VAPID key. At app start it does so on its own only if the permission is already granted and a session token is present [confirmed: EV-0035].
- **On the home page, logged out, nothing asks.** During the 60-second capture the permission stayed `default`, and no prompt, modal or banner about notifications or streaks appeared. The landing page does promise "reminders from our friendly mascot, Duo the owl" [observed: EV-0037].

### The ask in onboarding, as served on 2026-11-30

- **The path to it, in the one walk.** A logged-out first-time visitor on Chrome who clicked Get started and chose Spanish saw, in this order: the course picker, two screens of Duo introducing himself, "How did you hear about Duolingo?", "Why are you learning Spanish?" (`A-WEB-MOTIVATION-QUESTION`), "How much Spanish do you know?", a course overview, "What's your daily learning goal?" (`A-WEB-DAILY-GOAL`), and then the notification primer [observed: EV-0039]. The code drops or swaps some of these steps for other kinds of course, so this is one variant and not the rule [confirmed: EV-0041].
- **An account is not needed.** Choosing a course creates a trial user on the server before any form appears, and the answers about the acquisition source, the motivation and the daily goal are saved to it [observed: EV-0039]. No account-link step came before or right after the primer, and in this build the step filter always drops that step [observed: EV-0039; confirmed: EV-0041].
- **The promise comes first.** The course overview, one screen before the daily goal, lists "Develop a learning habit: Smart reminders, fun challenges, and more" [observed: EV-0039].
- **The primer** (`A-WEB-NOTIF-PRIMER`) is the screen right after the daily goal. Duo says "I'll remind you to practice so it becomes a habit!" Under him the page draws its own imitation of Chrome's permission bubble: "www.duolingo.com wants to", a bell with "Show notifications", the buttons BLOCK and ALLOW, and a close X. A blue arrow points at ALLOW, and the screen's green CONTINUE button sits below [observed: EV-0040].
- **It matches the iOS primer that Duolingo published in 2024.** The sentence is word for word the one in Duolingo's walkthrough of its iOS app from December 2024, whose screenshot also shows a mock of the system dialog with an arrow at Allow [observed: EV-0040; published: EV-0022]. That is a two-year-old iOS screen against today's web build. A third-party iOS capture from about November 2026 attaches other words, "Remind Me to Practice", to its notification screens, so the iOS screen may have changed [published: EV-0023]. Safari gets its own imitation on the web, with Safari's wording [confirmed: EV-0041].
- **Two of the four controls lead to the real dialog, and one of them is the main button.** ALLOW and CONTINUE both call the permission request and then move on. BLOCK and the X only track the tap and move on [confirmed: EV-0041].
- **A decline on the primer leaves the browser untouched.** BLOCK was clicked. The site tracked `notification_primer_tap`, showed the next screen within about a second, never requested the browser's dialog, and registered no device. The permission was `default` before and after [observed: EV-0040].
- **So a "no" here does not use up the browser's dialog.** A browser lets a site show its permission dialog only while the permission is `default`. The imitation takes the refusal in its place, and the real dialog stays available [inferred from EV-0040]. Whether Duolingo then asks again is not known: the home message is a candidate, the server takes part in choosing it, and the tap on BLOCK is reported to the server, which could use it [inferred from EV-0040, EV-0036].

Not exercised: ALLOW, CONTINUE and the X; the browser's real dialog and what follows a grant; and whether the home message returns after a BLOCK (Q-022).

## Settings APIs: endpoints, fields, defaults

Device registration, by name only [confirmed: EV-0035]:

| Call | Fields | When |
|---|---|---|
| POST `/api/1/me/register_device` | `registration_id`, `subscription` | After subscribing |
| POST `/api/1/me/unregister_device` | `registration_id` | After unsubscribing: on logout, and after a failed attempt to subscribe |
| POST `/dismiss_notification` | `message`, in lower case | Unknown. Nothing ties it to push. |

### Notification preferences (Q-021)

The preferences are fields of the user object. They were read from the trial user that the onboarding walk created, in a third pass on 2026-11-30: one navigation to the settings page, with the body of the page's own request read and filtered to the notification fields.

- **Read.** The site reads them with `GET /2023-05-23/users/<id>?fields=…`, the call the main app makes on load [confirmed: EV-0047, EV-0039].
- **The one new user we have had everything on** [confirmed: EV-0047]. It is one trial user, read about ten minutes after the onboarding walk created it. We take its values to be the defaults of a new web user [inferred from EV-0047].

| Field | Value for the new trial user |
|---|---|
| `practiceReminderSettings.es.timeInMinutes` | 1020, which is 17:00 |
| `practiceReminderSettings.es.useSmartReminderTime` | true |
| `practiceReminderSettings.es.pushEnabled` | true |
| `practiceReminderSettings.es.emailEnabled` | true |
| `emailAnnouncement`, `emailFollow`, `emailPass`, `emailWeeklyProgressReport`, `emailWeeklyReport`, `emailPromotion`, `emailResearch`, `emailEventsDigest`, `emailStreamPost`, and nine more `email*` switches for course editing and schools | true, all 18 |
| `emailVerified` | false |
| `timezone`, `timezoneOffset` | set, apparently from the browser |

- **The reminder setting is keyed by learning language.** `practiceReminderSettings` had one entry, under `es`, and the settings page writes its changes into every entry of that map [confirmed: EV-0047, EV-0049]. That there is one entry per language learned is inferred from that shape.
- **A user without an account cannot see or change any of it on the web.** `/settings/notifications` sent the trial user to `/settings/account`, and the settings sidebar had no Notifications entry. The route is shown only to a user who has a username [confirmed: EV-0048].
- **What the page offers a user with an account,** read in the code and not seen: email switches for "Product updates + learning tips", "New follower", "Friend activity", "Weekly progress", "Special promotions" and "Research participation opportunities"; under "Daily reminders", an email "Practice reminder" switch and a "Reminder time" list of the 24 whole hours, which is disabled while the email reminder is off; and a section for schools [confirmed: EV-0049].
- **The web page draws no control for `pushEnabled` and none for `useSmartReminderTime`** [confirmed: EV-0049]. Neither name appears in any loaded script. The iOS settings of December 2024 had a switch for each [published: EV-0022]. So on the web a user can move the reminder time and stop the reminder email, and those two switches have to be changed somewhere else, presumably in the apps [inferred from EV-0049, EV-0022]. The reminder time that the web page does write may itself steer the push when smart scheduling is off.
- **Write.** The page saves through `PATCH /users/<id>`, with a `fields` parameter that lists the keys it sends. A reminder change sends the whole `practiceReminderSettings` map, with the new value in every course entry. An email switch sends one boolean. Each change is tracked with its channel and its notification name [confirmed: EV-0049]. No write was observed, because the trial user cannot reach the page.
- **The 17:00 comes from the server.** No default reminder time was found in the loaded client code [inferred from EV-0049, EV-0047].

## In-app nudges and modals related to reminders and streaks

- On the logged-out home page, none appeared [observed: EV-0037].
- In onboarding, reminders are promised before they are asked for: the course overview's "Smart reminders" line, then the primer two screens later [observed: EV-0039, EV-0040].
- **The home message that asks again** (`A-WEB-HOME-TURN-ON-NOTIFICATIONS`). Its flag, `turningNotificationsOn`, is true in the client's initial state, and only dismissing or disabling the message clears it [confirmed: EV-0049]. So the message is a candidate from the first load of the app, as long as push is supported and the permission is still `default` [confirmed: EV-0036, EV-0049]. Being a candidate is not being shown: the candidates go to the server, other messages compete, and this one has never been seen on screen. The flag is not persisted in the client, so the candidate can probably come back on a later load, unless the server holds it back [inferred from EV-0049]. Its text is in a chunk that no pass has loaded.
- **A streak nudge** (`N-WEB-STREAK-NUDGE`). The strings: one of three titles is picked, "Can you make it to a {num} day streak?", "Day {num} of your streak starts tomorrow!" or "Come back tomorrow for streak day {num}!", and independently one of three tips, "Tip: Your streak will reset if you don't practice tomorrow. Watch out!", "Tip: Practice tomorrow to prevent your streak from resetting!" or "Tip: Skipping a day resets your streak. Don't forget tomorrow!" [confirmed: EV-0049, EV-0038]. That it is shown at the end of a session is inferred from its string ids, which begin with `se_`. That it is limited to streaks of 1 to 3 days is inferred from the bounds in a condition whose caller is not in the loaded scripts [inferred from EV-0049]. It was not seen on screen, because no lesson was played.
- **Callouts.** The trial user's object lists four persistent in-app callouts: `WEB_TO_APP_CONVERSION`, `WEB_LEADERBOARDS_INTRODUCTION`, `WEB_PROGRESS_QUIZ_INTRODUCTION` and `WEB_PLUS_TREE` [confirmed: EV-0047]. None is about notifications by name. The first steers a web user toward the app.

## Experiment and flag names

- One experiment name in the loaded scripts touches notifications: `notif_fix_web_course_redirect_v2`, read on course redirects for signed-in users [confirmed: EV-0038].
- The loaded chunks contain only four experiment lookups in total, so this says little about how many notification experiments the site runs [confirmed: EV-0038].

## Open questions and limits of what we could see

- Only the logged-out home page, the onboarding up to the primer, and the settings area as a trial user sees it were loaded. A lesson, the home screen of a user, and the notification settings of an account are outside these passes.
- The settings page for an account, and a write to it, were read in the code only. Seeing them needs a project test account.
- What `pushEnabled` and `useSmartReminderTime` do on the web, where no control writes them.
- One walk shows one variant. Twenty-one experiments were assigned to the trial user, and only `notif_fix_web_course_redirect_v2` is about notifications by name [observed: EV-0039]. Whether another visitor gets the primer elsewhere, or not at all, is unknown.
- Which notification types are sent over Web Push, and how often, is unknown. No push was received, and no browser has been subscribed yet.
- What `/dismiss_notification` does.
- Whether a declined permission is asked for again in practice. A declined primer leaves the home message eligible [inferred from EV-0040, EV-0036, EV-0049]. The message has not been seen on screen, and its text is unknown.
- Why `notification_primer_tap` was sent twice for one click [observed: EV-0040].
- A weak spot in the record: for EV-0037 the permission value, the service-worker registration and the landing-page sentence are in the analyst's notes, and not in the capture file whose hash is registered. The P2 audit found this.
- The P2 audit (2026-11-30, three skeptics per claim) flagged 12 of 25 claims in this file. Its corrections are applied above: scopes narrowed to the one walk and to the loaded scripts, the click behavior, the primer's third condition, the API paths, and the count of email switches.
