# Mission

**Reverse engineer Duolingo's notification system on web and mobile (Android in depth, iOS from public sources), working primarily with rea.**
The engineering has to be reconstructed well enough to explain the **flow**:
- what gets sent, and on which surface
- when it is sent, and why
- which user state and decisions trigger it
- when and how the user is **asked** for permissions and preferences
- what changes once the user ignores or declines

The point of all this is to understand the **psychological design behind Duolingo's retention**, in a form we can learn from.

## Who does the work

The chief engineer (the AI) completes the whole project end to end. Eli's only part is approving install prompts. There is no phone diary and no waiting on calendar time. The notification experience over time is **simulated** (ADR 0004): emulator clock runs show what the client does, and an evidence-cited reconstruction models what the servers do.

## End state (Definition of Done)

The project is done when **every item below exists, `make check` passes, and the P8 audit is complete.**

| # | Deliverable | File | Done means |
|---|---|---|---|
| D1 | Notification catalog | `findings/catalog/notifications.yaml` | Every notification type we found on any surface: trigger, timing, conditions, suppression, channel, copy examples, user controls, levers, confidence, evidence. Target ≥ 15 types, or a stated reason why there are fewer. |
| D2 | Ask catalog | `findings/catalog/asks.yaml` | Every permission or preference ask on Android and web (iOS from public sources): its exact moment, copy, what happens on accept and on decline, and the re-ask policy. |
| D3 | Lifecycle flow model | `findings/flows/lifecycle.md` | Mermaid state machines for the user journey: onboarding → new → active → streak-at-risk → lapsed → churned → resurrected. Each transition is labeled with the notifications and asks it fires, with ids linking to D1 and D2. The diagrams are generated from the simulator's rules (D10), so the model and the transcripts cannot drift apart. |
| D4 | Decision logic | `findings/flows/decision-logic.md` | The split between client and server; the best-evidenced model of selection and timing (templates, send-time, fatigue caps, stop rules); every point tagged with a confidence level. |
| D5 | Platform engineering notes | `findings/android/README.md`, `findings/web/README.md`, `findings/ios/README.md`, `findings/traffic/README.md` | How each platform implements it: channels, FCM/APNs/Web Push, payload schema, local scheduling, settings APIs, telemetry. |
| D6 | Simulated longitudinal record | `findings/longitudinal/README.md` | The day-by-day record of a synthetic user's journey, in three parts: (1) emulator clock runs (active days, a skipped day, a multi-day lapse) with every notification, alarm and job captured; (2) the reconstructed server-side schedule, labeled `inferred`; (3) the simulator's transcripts for at least the scenarios new user, active, at-risk, lapsed and returning. Plus the analysis of timing and copy escalation. |
| D7 | Psychology analysis | `findings/psychology.md` | Each lever, its mechanism, where Duolingo uses it (with ids), and the retention rationale. |
| D8 | Playbook | `findings/playbook.md` | Transferable principles for designing a notification system, each one backed by findings. |
| D9 | Final report | `findings/REPORT.md` | An executive summary, the flow diagrams, the key findings with confidence, and an explicit list of unknowns. Readable on its own. |
| D10 | Notification simulator | `src/nrea/sim/`, `findings/sim/` | A tested simulator that replays the reconstructed rules over a synthetic user's timeline (onboarding, active, at risk, lapsed, churned, back) and prints a day-by-day transcript of every notification and ask. Every event carries a confidence label and evidence ids. It reproduces the clock-run observations, and it generates D3's diagrams and D6's transcripts. |

"Done" does **not** require knowing Duolingo's server internals. Server-side logic is a black box. Model it from evidence, label it `inferred`, and explain the reasoning. Leaving a question unanswered but explicitly marked is acceptable. A confident guess is not.

A simulated event is never evidence. It carries the confidence label and the evidence ids of the rule that produced it.

## Confidence vocabulary (used everywhere)

- **confirmed**: seen in code, resources or traffic.
- **observed**: seen in app behavior (notifications received, screens, emails), including behavior under an advanced emulator clock, which the evidence entry must state.
- **published**: stated by Duolingo, or in a credible source about Duolingo.
- **inferred**: reasoned from the above. The reasoning has to be written down.

## Non-goals

- Cloning Duolingo's code, assets or copy at scale.
- Automating, load-testing or attacking Duolingo's services.
- Anything that touches other users' accounts or data.
- Bypassing paywalls or protections (see `docs/05-scope-and-ethics.md`).
- Faking activity on Duolingo's servers. An advanced clock stays offline (ADR 0004).
