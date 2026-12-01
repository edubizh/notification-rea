# ADR 0002: TLS pinning and protection measures

- Status: **the default below (option A) is in force.** Eli has not chosen option B. Since ADR 0004 (2026-11-30) the chief does not ask for this decision and does not wait on it. Only Eli can change it.
- This applies only if the app turns out to pin certificates (Q-005).

## Context
Seeing the Android app's API traffic helps with Q-041 (push-token registration and the settings API). Duolingo's ToS and rea's disclaimer both caution against circumventing technical protection measures.

## Default (until Eli decides otherwise)
- Do **not** bypass pinning. If interception fails, record that as evidence.
- Get the same facts by other routes:
  1. From the client code (P3): endpoint strings and payload shapes.
  2. From the web app's traffic (P2), which probably shares the same backend.
  3. From observe-only Frida hooks on `NotificationManager.notify` and `FirebaseMessagingService.handleIntent` (`scripts/frida/notify-observe.js`) on our own rooted emulator. These hooks read what the app does locally. They don't defeat TLS.

## Options for Eli
- **A. Keep the default.** Recommended.
- **B. Allow a pinning bypass**, only on `duo-root`, with traffic from our own account only, observe-only, and no replay.

Record the choice here, with a date.
