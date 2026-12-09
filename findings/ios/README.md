# iOS: what public sources show (D5)

Questions: Q-060, Q-061. Version 0, written 2026-11-30 from the sources registered in P1; corrected on 2026-12-08 after the Q-080 audit.

There is no decryption and no jailbreak (`docs/05-scope-and-ethics.md`), and this project has no iPhone: iOS comes from public sources only (ADR 0004). So nothing here was observed first-hand. Every statement is `published` or `inferred`, and each one names its source. The ask and notification entries are in the catalogs under the ids given below.

## The app as listed

- The App Store version on 2026-11-30 is 7.150.0. The listing's history shows 7.149.2 on Nov 23 and 7.149.1 on Nov 18, and about 25 releases since Aug 14 [published: EV-0009]. So a new minor version comes out about once a week, with patch releases in between [inferred from EV-0009]. It requires iOS 17 or later [published: EV-0009].
- The listing's description does not mention notifications, reminders, widgets, Live Activities or the Apple Watch [published: EV-0009].
- The privacy label lists email address, name and phone number as linked to the user for analytics and app functionality, and lists contact info among the data used to track the user [published: EV-0009]. Apple's label has no category for push tokens. If Duolingo declares one, it would fall under Device ID or Other Data, which the label lists [inferred from EV-0009].

## Permission ask: timing, primer, provisional authorization

- **The primer** (`A-IOS-NOTIF-PRIMER`). Duolingo's own walkthrough, published in December 2024 (capture date not given), shows it: Duo says "I'll remind you to practice so it becomes a habit!" above a greyed-out mock of the iOS dialog, with an arrow pointing at Allow and a CONTINUE button [published: EV-0022]. The post does not say "iOS"; the platform comes from the iOS-style dialog in the screenshot [inferred from EV-0022].
- **It sits before the first lesson**, in the one capture that shows a full flow: a third-party recording, probably iOS and probably from about November 2026, on the path of a user who buys the trial [published: EV-0023]. Duolingo's walkthrough presents it there too, in editorial order [published: EV-0022].
- **The system dialog** (`A-IOS-OS-NOTIF-PERMISSION`). In that capture, the screen after the primer is described by the site as a "system notification prompt", and the widget promotion follows it [published: EV-0023]. The site's descriptions are generated, they mention a system prompt on both notification screens, and the previews are blurred. So that this screen is the real dialog, and not the primer's mock, is our reading: the primer mocks the dialog and points at Allow, and on iOS alerts need that dialog [inferred from EV-0022, EV-0023].
- **Before the primer** come a motivation question and a goal-commitment screen (`A-IOS-MOTIVATION-QUESTION`, `A-IOS-GOAL-COMMITMENT`) [published: EV-0022, EV-0023]. In 2020 at least one reminder template ("Ready for your trip?") required a travel motivation in the user's profile; the paper does not name a platform [published: EV-0003]. That this profile field is set by the onboarding motivation question is our reading, since that question asks about motivation [inferred from EV-0003, EV-0023].
- **After it**, in the same one capture, comes a widget promotion (`A-IOS-WIDGET-PROMO`), and after the first lesson a 7-day streak goal (`A-IOS-STREAK-GOAL`) [published: EV-0023]. Whether every user sees this order is not known. A post of January 2021 reports an earlier, different post-lesson streak screen, with no platform given [published: EV-0014].
- **The copy was tested.** A post of January 2021 reports that the old opt-in screen "focused on getting reminders in order to keep your streak", and that copy about building a long-term habit got 5% more opt-ins; the post gives no platform and no test date [published: EV-0014]. The 2024 primer also uses habit framing [published: EV-0022]. Whether it descends from the 2021 test is not known.
- **Provisional authorization:** unknown. No source read says whether the app requests quiet, provisional delivery. The primer and the probable real dialog fit a direct request for full permission. But an app can hold provisional permission first and ask for full permission later, which shows the same dialog, so they do not settle it [inferred from EV-0022, EV-0023; Q-060].
- **Decline and re-ask:** unknown. None of the sources read shows what happens after Don't Allow; the capture does not include a decline [inferred from EV-0022, EV-0023; Q-060].

## Notification types seen, and how they compare with Android

The fullest list among the sources read is one screenshot of the iOS Reminders settings, published in December 2024 (capture date not given) [published: EV-0022]:

| Settings row | Channels shown | Catalog id |
|---|---|---|
| Practice reminder | push and email | `N-PRACTICE-REMINDER` |
| Smart scheduling | a switch, on in the screenshot | probably sets the reminder time (inferred) |
| Reminder time | greyed out while smart scheduling is on (5:00 PM shown) | probably the user-set fallback (inferred) |
| Streak Freeze Used | push | `N-STREAK-FREEZE-USED` |
| Streak Saver | push | `N-STREAK-SAVER` |
| Early Bird Reward | push, off in the screenshot | `N-EARLY-BIRD-REWARD` |
| Night Owl Reward | push, off in the screenshot | `N-NIGHT-OWL-REWARD` |
| Weekly progress | email only | `N-WEEKLY-PROGRESS-EMAIL` |

- The screenshot shows only the switch on and the time row in grey. The post does not say what smart scheduling does. That it overrides the set time, and that the set time is a fallback, is our reading of the grey row; the row may only be locked for editing [inferred from EV-0022; H-01, Q-050].
- The third-party capture of about November 2026 also has Reminders settings screens. The site's descriptions name a practice reminder, a smart scheduling switch, a time picker at 5:00 PM and a Restore Default button, which is too little to compare row by row [published: EV-0023].
- League, friend and Friend Streak notifications exist according to the help center and the blog, which do not name a platform [published: EV-0001, EV-0012]. That they exist on iOS is inferred from that [inferred from EV-0001, EV-0012]. They are not on this Reminders screen. The help center says leaderboard notifications have their own switch in the notification settings, so the Reminders screen is probably not the only notification settings screen on iOS [inferred from EV-0001, EV-0022].
- The comparison with Android is not done (Q-061). The Android channel list and the map of push types to channels now exist (`findings/android/README.md`, "Notification channels and groups"); the comparison with this iOS list is still to do.

## Widgets, Live Activities and badges

- The home-screen widget launched on iOS in July 2022. It shows the streak and whether it is at risk, and Duo looks "more and more desperate as it nears midnight" while the day's lesson is not done (`N-WIDGET-STREAK`) [published: EV-0010]. A lock-screen streak widget followed [published: EV-0010].
- Duolingo reports learner feedback that the widget was "just as effective" as its push notifications; no measurement is given [published: EV-0010].
- **Live Activities:** none of the sources read for this file mentions them [inferred from EV-0009, EV-0010, EV-0022, EV-0023]. That is an absence in four sources, not proof that the app has none. A wider search was not part of version 0 (Q-060).
- **Badges:** unknown for today's iOS app. A 2017 interview reports that a red dot on the app icon raised daily active users by 6%, with no platform given [published: EV-0043]. That says nothing about current iOS behavior (Q-060).

## Unknowns

- First-hand iOS behavior of any kind: the real dialog, the decline path, re-asks, delivery times, the copy (Q-060).
- Provisional authorization, Live Activities, badges, the Apple Watch (Q-060).
- Whether the onboarding order in EV-0023 is what every user sees, or one test variant.
