# Web: duolingo.com notification engineering (D5)

Questions: Q-020, Q-021, Q-022, Q-023. Version 0, written 2026-11-30.

Everything here comes from two logged-out passes over `https://www.duolingo.com/` on 2026-11-30 (web version 1.343.0), and no request of our own was sent to Duolingo in either.
- **Pass 1, the home page:** the 21 scripts it loads, the service worker, and a 60-second passive capture. Nothing was clicked.
- **Pass 2, the onboarding:** one walk on a fresh browser profile from "Get started" to the screen after the notification primer, at human pace. It chose a course and answered the onboarding questions, which made the site create a trial user. No form was filled in, no lesson was started, and the walk stopped there.

The parts of the site behind an account were not seen.

## Push channel: Web Push? service worker? provider?

**Yes, the site uses Web Push** (Q-020).

- It is standard Web Push with Duolingo's own VAPID key. There is no Firebase SDK in the loaded scripts [confirmed: EV-0035].
- A service worker, `/gcm-service-worker.js` with scope `/`, is registered for every visitor when the app mounts. It was registered on a first, logged-out visit [confirmed: EV-0034; observed: EV-0037].
- **On a push,** the worker shows a notification with the title, body and icon from the payload. If they are missing it falls back to the title "Duolingo", a localized practice-reminder line (in English "Learning a language requires practice every day.") and the owl icon [confirmed: EV-0034]. So the server decides the content (`N-WEB-PUSH`).
- Every notification uses the same tag with `renotify` on, so a new push replaces the one before it and alerts again [confirmed: EV-0034]. A browser therefore shows at most one Duolingo notification at a time.
- **Delivery is tracked.** When the payload names a numeric target, the worker posts a "notification received" event to `excess.duolingo.com` with tracking properties taken from the payload [confirmed: EV-0034].
- **A click** closes the notification and focuses the open tab at `/`, or opens `/`. There is no deep link per notification [confirmed: EV-0034].
- The worker has no `pushsubscriptionchange` listener [confirmed: EV-0034].

## When and how notification permission is requested

- **One call site.** `Notification.requestPermission` is called in exactly one function, which takes a `via` argument naming where the ask came from. It tracks `chrome_notification_dialog_load` before the browser dialog, and `chrome_notification_dialog_tap` with the target `allow`, `deny` or `close` after it. On allow it subscribes [confirmed: EV-0036]. This is `A-WEB-OS-NOTIF-PERMISSION`.
- **A primer leads to it** (`A-WEB-NOTIF-PRIMER`). A wrapper calls the function with `via` set to `notification_primer`. It only shows while push is initialized and the permission is still `default` [confirmed: EV-0036].
- **In onboarding, the primer can come before sign-up.** The welcome flow has three step lists. Two of them put a `notificationPrimer` step between the daily-goal step and the account-link step. The third has no primer. What selects the list is not in the loaded code [confirmed: EV-0036].
- **A home message asks again** (`A-WEB-HOME-TURN-ON-NOTIFICATIONS`). A message named `turningNotificationsOn` is eligible on the home screen when a client state flag of that name is set, push is initialized, and the permission is still `default` [confirmed: EV-0036].
- **Subscribing.** The client subscribes through `pushManager` with the VAPID key. At app start it does so on its own only if the permission is already granted and a session token is present [confirmed: EV-0035].
- **On the home page, logged out, nothing asks.** During the 60-second capture the permission stayed `default`, and no prompt, modal or banner about notifications or streaks appeared. The landing page does promise "reminders from our friendly mascot, Duo the owl" [observed: EV-0037].

### The ask in onboarding, as served on 2026-11-30

- **The path to it.** A logged-out first-time visitor who clicks Get started sees, in this order: the course picker, two screens of Duo introducing himself, "How did you hear about Duolingo?", "Why are you learning Spanish?" (`A-WEB-MOTIVATION-QUESTION`), "How much Spanish do you know?", a course overview, "What's your daily learning goal?" (`A-WEB-DAILY-GOAL`), and then the notification primer [observed: EV-0039].
- **An account is not needed.** Choosing a course creates a trial user on the server before any form appears, and the answers about the acquisition source, the motivation and the daily goal are saved to it [observed: EV-0039]. No account-link step came before or right after the primer, and in this build the step filter always drops that step [observed: EV-0039; confirmed: EV-0041].
- **The promise comes first.** The course overview, one screen before the daily goal, lists "Develop a learning habit: Smart reminders, fun challenges, and more" [observed: EV-0039].
- **The primer** (`A-WEB-NOTIF-PRIMER`) is the screen right after the daily goal. Duo says "I'll remind you to practice so it becomes a habit!" Under him the page draws its own imitation of Chrome's permission bubble: "www.duolingo.com wants to", a bell with "Show notifications", the buttons BLOCK and ALLOW, and a close X. A blue arrow points at ALLOW, and the screen's green CONTINUE button sits below [observed: EV-0040].
- **It is the iOS primer, redrawn for the browser.** The sentence is word for word the one on Duolingo's iOS primer of December 2024, which also shows a mock of the system dialog with an arrow at Allow [observed: EV-0040; published: EV-0022]. Safari gets its own imitation, with Safari's wording [confirmed: EV-0041].
- **Two of the four controls lead to the real dialog, and one of them is the main button.** ALLOW and CONTINUE both call the permission request and then move on. BLOCK and the X only track the tap and move on [confirmed: EV-0041].
- **A decline on the primer leaves the browser untouched.** BLOCK was clicked. The site tracked `notification_primer_tap`, showed the next screen within about a second, never requested the browser's dialog, and registered no device. The permission was `default` before and after [observed: EV-0040].
- **So a "no" here costs Duolingo nothing.** A browser lets a site show its permission dialog only while the permission is `default`. The imitation takes the refusal in its place, and the home message can ask again later [inferred from EV-0040, EV-0036].
- **Which visitors get the primer.** The step is kept when a value computed once, as the flow mounts, is true. The value comes from the push module [confirmed: EV-0041]. That it stands for "push is initialized and the permission is still default" is inferred from the primer wrapper's own condition [inferred from EV-0041, EV-0036].

Not exercised: ALLOW, CONTINUE and the X; the browser's real dialog and what follows a grant; and whether the home message returns after a BLOCK (Q-022).

## Settings APIs: endpoints, fields, defaults

Device registration, by name only [confirmed: EV-0035]:

| Call | Fields | When |
|---|---|---|
| POST `/me/register_device` | `registration_id`, `subscription` | After subscribing |
| POST `/me/unregister_device` | `registration_id` | On logout and when resubscribing |
| POST `/dismiss_notification` | `message` | Unknown |

The user object that the site fetches for the trial user (`GET /2023-05-23/users/<id>`) has a `practiceReminderSettings` field, and the onboarding answers are written with `PATCH` to the same path [observed: EV-0039]. The fields inside it, their defaults and the settings page are TBD (Q-021).

## In-app nudges and modals related to reminders and streaks

- On the logged-out home page, none appeared [observed: EV-0037].
- In onboarding, reminders are promised before they are asked for: the course overview's "Smart reminders" line, then the primer two screens later [observed: EV-0039, EV-0040].
- The loaded code holds copy ids for a streak nudge at the end of a session, `se_streak_nudge_title_1` to `_3` with matching bodies [confirmed: EV-0038]. Their text and their trigger are TBD (Q-022).

## Experiment and flag names

- One experiment name in the loaded scripts touches notifications: `notif_fix_web_course_redirect_v2`, read on course redirects for signed-in users [confirmed: EV-0038].
- The loaded chunks contain only four experiment lookups in total, so this says little about how many notification experiments the site runs [confirmed: EV-0038].

## Open questions and limits of what we could see

- Only the logged-out home page and the onboarding up to the primer were loaded. The lesson, the home screen of a user and the settings page are outside these passes.
- One walk shows one variant. Twenty-one experiments were assigned to the trial user, and only `notif_fix_web_course_redirect_v2` is about notifications by name [observed: EV-0039]. Whether another visitor gets the primer elsewhere, or not at all, is unknown.
- Which notification types are sent over Web Push, and how often, is unknown. No push was received, and no browser has been subscribed yet.
- What `/dismiss_notification` does.
- Whether a declined permission is asked for again. A declined primer leaves the home message eligible [inferred from EV-0040, EV-0036]. What sets that message's flag has not been found.
- Why `notification_primer_tap` was sent twice for one click [observed: EV-0040].
