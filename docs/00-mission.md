# Mission

**Reverse engineer Duolingo's notification system on web and mobile (Android first, iOS where it can be observed), working primarily with rea.**
The engineering has to be reconstructed well enough to explain the **flow**:
- what gets sent, and on which surface
- when it is sent, and why
- which user state and decisions trigger it
- when and how the user is **asked** for permissions and preferences
- what changes once the user ignores or declines

The point of all this is to understand the **psychological design behind Duolingo's retention**, in a form we can learn from.

## End state (Definition of Done)

The project is done when **every item below exists, `make check` passes, and the P8 audit is complete.**

| # | Deliverable | File | Done means |
|---|---|---|---|
| D1 | Notification catalog | `findings/catalog/notifications.yaml` | Every notification type we found on any surface: trigger, timing, conditions, suppression, channel, copy examples, user controls, levers, confidence, evidence. Target ≥ 15 types, or a stated reason why there are fewer. |
| D2 | Ask catalog | `findings/catalog/asks.yaml` | Every permission or preference ask on Android and web (iOS observed): its exact moment, copy, what happens on accept and on decline, and the re-ask policy. |
| D3 | Lifecycle flow model | `findings/flows/lifecycle.md` | Mermaid state machines for the user journey: onboarding → new → active → streak-at-risk → lapsed → churned → resurrected. Each transition is labeled with the notifications and asks it fires, with ids linking to D1 and D2. |
| D4 | Decision logic | `findings/flows/decision-logic.md` | The split between client and server; the best-evidenced model of selection and timing (templates, send-time, fatigue caps, stop rules); every point tagged with a confidence level. |
| D5 | Platform engineering notes | `findings/android/README.md`, `findings/web/README.md`, `findings/ios/README.md`, `findings/traffic/README.md` | How each platform implements it: channels, FCM/APNs/Web Push, payload schema, local scheduling, settings APIs, telemetry. |
| D6 | Longitudinal record | `findings/longitudinal/README.md` | At least 14 days of real notifications under a scripted behavior protocol, plus analysis of timing and copy escalation. |
| D7 | Psychology analysis | `findings/psychology.md` | Each lever, its mechanism, where Duolingo uses it (with ids), and the retention rationale. |
| D8 | Playbook | `findings/playbook.md` | Transferable principles for designing a notification system, each one backed by findings. |
| D9 | Final report | `findings/REPORT.md` | An executive summary, the flow diagrams, the key findings with confidence, and an explicit list of unknowns. Readable on its own. |

"Done" does **not** require knowing Duolingo's server internals. Server-side logic is a black box. Model it from evidence, label it `inferred`, and explain the reasoning. Leaving a question unanswered but explicitly marked is acceptable. A confident guess is not.

## Confidence vocabulary (used everywhere)

- **confirmed**: seen in code, resources or traffic.
- **observed**: seen in app behavior (notifications received, screens, emails).
- **published**: stated by Duolingo, or in a credible source about Duolingo.
- **inferred**: reasoned from the above. The reasoning has to be written down.

## Non-goals

- Cloning Duolingo's code, assets or copy at scale.
- Automating, load-testing or attacking Duolingo's services.
- Anything that touches other users' accounts or data.
- Bypassing paywalls or protections (see `docs/05-scope-and-ethics.md`).
