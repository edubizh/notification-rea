# iOS: what public sources show (D5)

Questions: Q-060, Q-061. Version 0, written 2026-11-30 from the sources registered in P1.

There is no decryption and no jailbreak (`docs/05-scope-and-ethics.md`), and this project has no iPhone (ADR 0004). So nothing here was observed first-hand. Every statement is `published` or `inferred`, and each one names its source. The ask and notification entries are in the catalogs under the ids given below.

## The app as listed

- The App Store version on 2026-11-30 is 7.150.0, and the two before it came 7 and 12 days earlier, so releases are roughly weekly [published: EV-0009]. It requires iOS 17 or later [published: EV-0009].
- The listing's description does not mention notifications, reminders, widgets, Live Activities or the Apple Watch [published: EV-0009].
- The privacy label lists email address, name and phone number as linked to the user for analytics and app functionality. It has no category that maps to a push token [published: EV-0009].

## Permission ask: timing, primer, provisional authorization

- **A primer comes before the system dialog** (`A-IOS-NOTIF-PRIMER`). Duolingo's own walkthrough of December 2024 shows it: Duo says "I'll remind you to practice so it becomes a habit!" above a greyed-out mock of the iOS dialog, with an arrow pointing at Allow and a CONTINUE button [published: EV-0022].
- **It sits before the first lesson**, in the one capture that shows a full flow: a third-party recording, probably iOS and probably from about November 2026, on the path of a user who buys the trial [published: EV-0023]. Duolingo's walkthrough presents it there too, in editorial order [published: EV-0022].
- **The real system dialog** (`A-IOS-OS-NOTIF-PERMISSION`) is not shown as a step by any public source. That it follows the primer is inferred from the primer's mock of it [inferred from EV-0022].
- **Before the primer** come a motivation question and a goal-commitment screen (`A-IOS-MOTIVATION-QUESTION`, `A-IOS-GOAL-COMMITMENT`) [published: EV-0022, EV-0023]. In 2020 the answer to the motivation question decided whether at least one reminder template was eligible [published: EV-0003].
- **After it** comes a widget promotion (`A-IOS-WIDGET-PROMO`), and after the first lesson a streak goal (`A-IOS-STREAK-GOAL`) [published: EV-0023, EV-0014].
- **The copy was tested.** In 2021 an opt-in screen framed around building a habit got 5% more opt-ins than one framed around the danger of losing a streak [published: EV-0014]. The 2024 primer keeps the habit framing [published: EV-0022].
- **Provisional authorization:** unknown. No public source says whether the app requests quiet, provisional delivery before the dialog. The primer argues against it, since its whole purpose is to win the full permission [inferred from EV-0022].
- **Decline and re-ask:** unknown. No public source shows what happens after Don't Allow.

## Notification types seen, and how they compare with Android

The fullest public list is one screenshot of the iOS Reminders settings from December 2024 [published: EV-0022]:

| Settings row | Channels shown | Catalog id |
|---|---|---|
| Practice reminder | push and email | `N-PRACTICE-REMINDER` |
| Smart scheduling | a switch, on in the screenshot | controls the reminder time |
| Reminder time | greyed out while smart scheduling is on (5:00 PM shown) | the user-set fallback |
| Streak Freeze Used | push | `N-STREAK-FREEZE-USED` |
| Streak Saver | push | `N-STREAK-SAVER` |
| Early Bird Reward | push, off in the screenshot | `N-EARLY-BIRD-REWARD` |
| Night Owl Reward | push, off in the screenshot | `N-NIGHT-OWL-REWARD` |
| Weekly progress | email only | `N-WEEKLY-PROGRESS-EMAIL` |

- This list holds only what the user can switch. League, friend and Friend Streak notifications exist according to the help center and the blog, and are not on this screen [published: EV-0001, EV-0012].
- The comparison with Android is TBD (Q-061). It needs the Android channel list and settings from P3.

## Widgets, Live Activities and badges

- The home-screen widget launched on iOS in July 2022. It shows the streak and whether it is at risk, and Duo looks "more and more desperate as it nears midnight" while the day's lesson is not done (`N-WIDGET-STREAK`) [published: EV-0010]. A lock-screen streak widget followed [published: EV-0010].
- Duolingo calls the widget "just as effective" as its push notifications [published: EV-0010].
- **Live Activities:** no public source read so far mentions them [published: EV-0009, EV-0010]. That is an absence in two sources, not proof that the app has none.
- **Badges:** unknown.

## Unknowns

- First-hand iOS behavior of any kind: the real dialog, the decline path, re-asks, delivery times, the copy.
- Provisional authorization, Live Activities, badges, the Apple Watch.
- Whether the onboarding order in EV-0023 is what every user sees, or one test variant.
