# Web: duolingo.com notification engineering (D5)

Questions: Q-020, Q-021, Q-022, Q-023. Version 0, written 2026-11-30.

Everything here comes from one logged-out visit to `https://www.duolingo.com/` on 2026-11-30 (web version 1.343.0): the 21 scripts the home page loads, the service worker, and a 60-second passive capture. Nothing was submitted, and no request of our own was sent to Duolingo. The signed-in parts of the site were not seen.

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
- **Logged out, nothing asks.** During the 60-second capture the permission stayed `default`, and no prompt, modal or banner about notifications or streaks appeared. The landing page does promise "reminders from our friendly mascot, Duo the owl" [observed: EV-0037].

Not observed yet: whether the primer step actually renders for a visitor who starts onboarding, which of the three step lists such a visitor gets, and what the primer says (Q-022).

## Settings APIs: endpoints, fields, defaults

Device registration, by name only [confirmed: EV-0035]:

| Call | Fields | When |
|---|---|---|
| POST `/me/register_device` | `registration_id`, `subscription` | After subscribing |
| POST `/me/unregister_device` | `registration_id` | On logout and when resubscribing |
| POST `/dismiss_notification` | `message` | Unknown |

The notification preferences themselves are TBD (Q-021). The settings page is a lazily loaded chunk, and it needs a signed-in session.

## In-app nudges and modals related to reminders and streaks

- Logged out, none appeared [observed: EV-0037].
- The loaded code holds copy ids for a streak nudge at the end of a session, `se_streak_nudge_title_1` to `_3` with matching bodies [confirmed: EV-0038]. Their text and their trigger are TBD (Q-022).

## Experiment and flag names

- One experiment name in the loaded scripts touches notifications: `notif_fix_web_course_redirect_v2`, read on course redirects for signed-in users [confirmed: EV-0038].
- The loaded chunks contain only four experiment lookups in total, so this says little about how many notification experiments the site runs [confirmed: EV-0038].

## Open questions and limits of what we could see

- Only the logged-out home page was loaded. Lazy chunks, the onboarding flow and the settings page are outside this pass.
- Which notification types are sent over Web Push, and how often, is unknown. No push was received.
- What `/dismiss_notification` does.
- Whether a declined permission is asked for again. No re-ask logic was found in the loaded code, which is not proof that there is none.
