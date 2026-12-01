# The notification simulator (D10)

Question: Q-054. Decision: `docs/adr/0004-simulation-and-test-accounts.md`.

The simulator replays the reconstructed notification rules over a synthetic user's timeline. It prints a day-by-day transcript of everything the product would send or ask. Every event carries the confidence label and the evidence ids of the rule that produced it.

**A simulated event is never evidence.** The transcript shows what the rules imply. Whether the rules are right is a matter for the evidence they cite.

## Files

| Path | What |
|---|---|
| `rules.yaml` | The rules and their open parameters. Schema: `schemas/sim-rules.schema.json`. |
| `scenarios/<id>.yaml` | Synthetic users. Schema: `schemas/sim-scenario.schema.json`. |
| `../longitudinal/transcripts/<id>.md` | Generated transcripts, one per scenario. Do not edit them. |
| `src/nrea/sim/` | The engine (`engine.py`), the user state (`state.py`), the renderer (`transcript.py`). |

```bash
uv run nrea sim list                 # the scenarios
uv run nrea sim run lapsed           # print one transcript
uv run nrea sim run --all --write    # regenerate every transcript after changing a rule or a scenario
uv run nrea sim lifecycle --write    # regenerate findings/flows/lifecycle.md (D3) the same way
```

`make check` fails when a committed transcript no longer matches the rules, when a rule cites unknown evidence, when its label is not supported by the kind of evidence it cites, or when it emits an id that is not in the catalogs.

## How a rule works

A rule says what it emits, when it can fire, and what must be true of the user at that moment.

| Timing kind (`at`) | Fires |
|---|---|
| `after_last_session_hours: N` | N hours after the user's last session, then every 24 hours until the next session. The install counts as a session. N may be fractional. |
| `daily_at: 'HH:MM'` | Every day at that local time. |
| `after_install_minutes: N` | Once, N minutes after install. For onboarding asks the minute only encodes the order. |
| `after_first_lesson_minutes: N` | Once, N minutes after the first lesson. |

| Condition (`when`) | True when |
|---|---|
| `push_permission: true` | The scenario's profile has granted the notification permission. |
| `lesson_today: false` | There is no lesson yet on that calendar day. |
| `streak_min: N` | The streak is at least N. A streak stays alive through the day after the last lesson. |
| `inactive_days_min`, `inactive_days_max` | The number of calendar days since the last active day is inside the range. |
| `profile: {key: value}` | The scenario's profile has these settings. |

Every scenario's profile states two settings. `push_permission` says whether pushes can arrive at all. `smart_scheduling` is the switch that overrides the reminder time the user set [published: EV-0022], and it selects which of the two reminder rules applies. The one new web user we created had the switch on [confirmed: EV-0047], and so do the scenarios, except `fixed-time`, which tests the other path.

A value can be a parameter: `$stop_after_days`, or `$stop_after_days-1`. Parameters are the values the evidence leaves open. Each has its own label, and each event lists the parameters it depended on in its Assumes column.

The user's state uses Duolingo's own seven growth-model states [published: EV-0019]: new, current, reactivated, resurrected, at-risk WAU, at-risk MAU and dormant.

## What version 0 models

Version 0 holds what public sources say (`findings/prior-art.md` section 5), what Duolingo's public 2020 dataset shows (`findings/flows/decision-logic.md` section 2), and two defaults read from the live site on 2026-11-30: the reminder time and the smart-scheduling switch [confirmed: EV-0047]. No send has been observed yet, so no rule's behavior has been checked against the current product.

| Rule | Label | Open parameters |
|---|---|---|
| Daily practice reminder, 23.5 hours after the last session, while smart scheduling is on | published [EV-0042, EV-0043, EV-0020, EV-0003] | `reminder_delay_hours` (23.5; the CEO says 24), `stop_after_days` |
| Daily practice reminder at the fixed reminder time, while smart scheduling is off, unless a lesson came earlier that day | inferred [EV-0001, EV-0022, EV-0047, EV-0033] | `reminder_time` (17:00, confirmed as the default), `stop_after_days` |
| Stop notice on the stop day, at the time the reminders come, then no more practice reminders | published [EV-0004, EV-0020] | `stop_after_days` (5 in 2022, 7 in 2023); `reminder_time` on the fixed path |
| Streak saver at 22:00 for a user with a live streak and no lesson yet that day | published [EV-0042, EV-0013] | `streak_saver_time` (22:00, from a third-party transcript of the source) |
| Six onboarding asks on iOS, in their published order | published [EV-0022, EV-0023, EV-0014]; the system dialog is inferred | none |
| Three onboarding asks on the web, in the order seen on screen, and the browser's dialog if the primer is accepted | observed [EV-0039, EV-0040]; the dialog is confirmed in code and was not seen [EV-0041] | none; the scenario's `primer_answer` setting picks the path |

## What it does not model yet

Each item names the question that will supply it.

- **Android asks.** No public source covers them (Q-034, Q-040). The Android transcripts therefore show no asks.
- **Pushes to a web user.** The reminder rules have no platform condition, so a web scenario with the permission granted would receive them. Which types Duolingo sends as web push is unknown (Q-055), so the one web scenario declines the permission, as the walk did.
- **A declined permission and any re-ask** (Q-034, Q-040).
- **A reminder time other than the default.** The fixed-time rule gives every user the default, 17:00, which is itself inferred (Q-021, Q-033).
- **What the smart-scheduling switch really does.** It is modeled as the 24-hour timing. No source describes it (Q-021, Q-035).
- **Which copy is sent.** The bandit of the 2020 paper needs the template pool (Q-035, Q-053).
- **Streak freezes**, which change when a streak is at risk (Q-032, Q-035).
- **Email**: the weekly progress email, and any re-engagement emails after the push reminders stop (Q-052).
- **Social and league notifications** (Q-032).
- **The widget**, which is a surface with a state and not an event (Q-033).
- **A daily cap** across types (Q-055).
- **Client versus server.** `decided_by` is `unknown` for most rules until the code and the clock runs settle it (Q-032, Q-033, Q-050).

## How the rules get better

1. P3 reads the code and resources: types, channels, local schedules, copy. Rules become `confirmed` where the client decides.
2. The clock run (Q-050) replays the `clock-run` scenario on the emulator, offline. A replay test then compares its client-side events with the simulator's.
3. Real sends to the test installs (Q-055) calibrate the server-side rules, which otherwise stay `inferred` or `published`.
4. D3's lifecycle model (`findings/flows/lifecycle.md`) is generated from these rules and scenarios, so the diagram and the transcripts cannot disagree. A state in which no scenario fires a rule is listed as "nothing fires", which shows where the reconstruction is still empty.
