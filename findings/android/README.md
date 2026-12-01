# Android: notification engineering (D5)

Questions: Q-030 to Q-037 and Q-040 to Q-043. Started on 2026-12-01. So far it holds only the build, the permissions its manifest declares, and one first launch. The code has not been read yet (P3).

## The build under study

Duolingo for Android: `com.duolingo`, versionName 6.106.7, versionCode 2508, minSdk 29, targetSdk 36 [confirmed: EV-0062].

- **Where it comes from.** The Play split set of that release, posted on APKMirror on 2026-11-24 and downloaded by Eli on 2026-12-01 (Q-002, ADR 0004). It is `base.apk` with config splits for arm64-v8a, xxhdpi and xxxhdpi. The SHA-256 of each file is in EV-0062 [confirmed: EV-0062].
- **Why we trust it.** Every split declares the same signing certificate, SHA-256 `12:33:FF:6D:…:17:31`. That is the first fingerprint duolingo.com publishes for `com.duolingo` in its `assetlinks.json` [confirmed: EV-0062]. Android 13 installed the set on `duo-root`, which it does only when the signatures verify, and the installed files are byte for byte ours [observed: EV-0063].
- **Size.** 78,144 classes and 17,995 resources in `base.apk` [confirmed: EV-0062].

## Manifest surface: services, receivers, permissions

This is a first look, from rea's package summary. The full reading is Q-030.

- **Declared permissions that bear on notifications** [confirmed: EV-0062]:
  - `POST_NOTIFICATIONS`, `SCHEDULE_EXACT_ALARM`, `USE_FULL_SCREEN_INTENT`, `RECEIVE_BOOT_COMPLETED`, `WAKE_LOCK` and `VIBRATE`
  - Firebase Cloud Messaging's receive permission
  - `READ_APP_BADGE`, and the badge permissions of several launcher makers (Samsung, HTC, Sony, Huawei, OPPO and others)
  - `READ_CALENDAR` and `WRITE_CALENDAR`, `PACKAGE_USAGE_STATS` and `SYSTEM_ALERT_WINDOW`
- **A declared permission is not a used one.** What uses each of them is open (Q-030, Q-033, Q-034). Leads for the sweep [inferred from EV-0062]:
  - Exact alarms and the boot permission fit notifications scheduled on the device (H-06).
  - The badge permissions fit the dot on the app icon (H-18).
  - Full-screen intents and the calendar are new leads.
- **Components.** rea's inventory stopped at its cap of 512 declarations. Among those are 266 activities, 216 activity aliases, 10 services, 14 receivers and 6 providers [confirmed: EV-0062]. That many aliases fit an app icon that changes with the streak (H-19). The sweep checks it [inferred from EV-0062, EV-0051].

## Notification channels and groups
TBD (Q-031). Use a table: id, user-visible name, importance, group, where it is created.

- After a first launch to the welcome screen, without the permission, the app had created no notification channel [observed: EV-0063]. So the channels are created later. When, is part of Q-031.

## FCM pipeline: payload keys, then type dispatch, then builder, then deep link
TBD (Q-032)

## Local scheduling (WorkManager and AlarmManager)
TBD (Q-033, Q-042)

## Permission ask flow (Android 13+)
TBD (Q-034, Q-040)

- At the first launch, logged out, nothing asked. The app opened its welcome screen ("Learn for free. Forever.", GET STARTED, I ALREADY HAVE AN ACCOUNT), and the permission stayed not granted [observed: EV-0063]. This is one launch.

## Experiment flags and telemetry
TBD (Q-036, Q-037)

## Open questions and limits of what we could see

- One build. Everything here is 6.106.7 (2508).
- rea's component inventory is partial (the cap of 512 declarations), so the manifest view has to be paged in Q-030.
