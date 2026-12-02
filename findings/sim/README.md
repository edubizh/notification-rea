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
| `after_each_lesson_minutes: N` | N minutes after every lesson: the end-of-lesson screens. |
| `before_each_lesson_minutes: N` | N minutes before every lesson: the app opening for it, before the lesson counts. |
| `follows: {rules: [R-…], minutes: N}` | N minutes after each event of the named rules. With `clock: 'HH:MM'` instead of `minutes`, at that time later on the same day. |

| Condition (`when`) | True when |
|---|---|
| `push_permission: true` | The scenario's profile has granted the notification permission. |
| `lesson_today: false` | There is no lesson yet on that calendar day. |
| `streak_min: N`, `streak_max: N` | The streak is at least, or at most, N. A streak stays alive through the day after the last lesson. |
| `inactive_days_min`, `inactive_days_max` | The number of calendar days since the last active day is inside the range. |
| `last_lesson_within_hours: N` | There is a lesson, and the latest one was at most N hours ago. |
| `after_rule: {rule: R-…, days_min: N}` | The named rule fired earlier, at least N calendar days before (0 if left out). |
| `profile: {key: value}` | The scenario's profile has these settings. A list means any one of its values; `{min: x}`, `{max: x}` or `{above: x}` compares a number. |

A rule can also remember its own events. `limit: {max: N, gaps_days: [a, b, …]}` allows at most N events, and after the n-th event it needs the n-th gap in calendar days before the next one; the last gap repeats. The re-ask ladder of 2, then 7, then 14 days is written this way. Rules that read other rules' events run after them, and rules that wait for each other in a circle are refused when the rules load.

A **channel rule**, under `channels:` in `rules.yaml`, moves the events of the rules it applies to onto another channel while its conditions hold, for example the `_haptic` form of a channel, which vibrates. The transcript names the channel in the event's row, adds the channel rule's id after a plus sign in the Rule column, and lists its label and evidence in a Channels table.

The surfaces are `push` for a notification the server sends, `local` for one the phone posts by itself, `app_icon` for the home-screen icon, and `in_app`, `os_dialog`, `email` and `widget`.

Every scenario's profile states two settings. `push_permission` says whether pushes can arrive at all. `smart_scheduling` is the switch that overrides the reminder time the user set [published: EV-0022], and it selects which of the two reminder rules applies. The one new web user we created had the switch on [confirmed: EV-0047], and so do the scenarios, except `fixed-time`, which tests the other path.

A value can be a parameter: `$stop_after_days`, or `$stop_after_days-1`. Parameters are the values the evidence leaves open. Each has its own label, and each event lists the parameters it depended on in its Assumes column. A parameter marked `setting: true` belongs to the user, such as the reminder time or the streak alarm's time: its value is the default, a scenario's profile may state its own, and then the event does not list it as an assumption.

The Android rules read these profile keys. A scenario that leaves a key out gets none of the rules that need it.

| Key | Values | What it stands for |
|---|---|---|
| `primer_answer` | `accept`, `decline` | The answer on the onboarding primer (Android and web). |
| `android_13_plus` | true, false | Android 13 or later, where the system's notification dialog exists. |
| `reask_arm` | `CONTROL`, `PARITY`, `SPREAD_OUT`, `SHOW_MORE` | The arm of `notif_android_contextual_se_opt_in_v2`. |
| `maker` | `samsung`, `google`, `motorola`, `other` | The phone's maker. The streak alarm is offered on the first three. |
| `streak_alarm_arm` | `CONTROL`, `EXPERIMENT` | The arm of `momentum_android_streak_alarms`. |
| `streak_alarm_answer`, `streak_alarm_time` | `accept` or `decline`; `'HH:MM'` | What the user does with the streak alarm's offer, and the time they pick. |
| `exact_alarm` | true, false | Whether Android lets the app set exact alarms. Below Android 12 it always can. |
| `targeted_local_resend` | true, false | In the arm of `notif_android_targeted_local_resend` that posts a push again an hour later. |
| `streak_saver_window_resend` | true, false | In the arm of `notif_remove_and_resend_streak_saver_window_android_v2`, the 23:50 copy. |
| `local_practice_reminder` | true, false | The local flags that let the phone post its own practice reminder. |
| `response_rate_2h` | a number from 0 to 1 | `notification_response_rate_2h`, which the server computes for each user. |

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

## What the Android rules model (P3, Q-056)

These come from the code of Duolingo 6.106.7 (2508), as the P3 gate audited it [EV-0110]. None has been seen on a device yet (Q-040, Q-050). Each is `decided_by: client`, because the code shows that the phone decides.

| Rule | Label | Open parameters and switches |
|---|---|---|
| The Android primer during onboarding, and Android's dialog after a yes on Android 13 or later | the primer inferred (its place in the flow was not traced) [EV-0081, EV-0083, EV-0109]; the dialog confirmed [EV-0081, EV-0109, EV-0110] | `primer_answer`, `android_13_plus` |
| The phone's own practice reminder: daily at a stored minute, only within 6 days of the latest XP and on a day without XP | confirmed [EV-0080, EV-0085, EV-0109, EV-0110] | `local_reminder_time` (inferred); `local_practice_reminder` |
| The one-hour copy of a practice reminder or a streak saver, while no lesson came since | inferred [EV-0078, EV-0079, EV-0080, EV-0110] | `targeted_local_resend` |
| The last streak saver at 23:50 | confirmed [EV-0078, EV-0080, EV-0110] | `streak_saver_window_resend` |
| The streak alarm's offer at the end of a lesson, then the alarm daily at the time picked, while the streak is alive and not yet extended | confirmed [EV-0077, EV-0080, EV-0097 to EV-0100, EV-0109, EV-0110] | `streak_alarm_time` (a setting); `maker`, `streak_alarm_arm`, `streak_alarm_answer`, `exact_alarm` |
| The home-screen icon at 12:00, 18:00 and 21:00 while the streak is alive and not yet extended | confirmed [EV-0102, EV-0103, EV-0104, EV-0109, EV-0110] | none; it needs no permission |
| The end-of-lesson re-asks while notifications are off: CONTROL at most 2, 3 days apart and 3 days after the primer; PARITY 2, 2 days apart; SPREAD_OUT and SHOW_MORE on the ladder of 2, 7 and 14 days | CONTROL and PARITY inferred; SPREAD_OUT and SHOW_MORE confirmed [EV-0081, EV-0083, EV-0086, EV-0094, EV-0095, EV-0109, EV-0110] | `reask_arm`; `reask_cap_spread_out` (8) and `reask_cap_show_more` (12), inferred, because they hold only when all four hooks apply |
| Channel rules: the practice push vibrates when the 2-hour response rate is 0.3 or less, or for the AR-WAU group (streak 0, last XP 3 to 6 days ago) | confirmed [EV-0106, EV-0109, EV-0110] | `response_rate_2h` |

The property tests in `tests/test_sim_properties.py` draw random combinations of these keys and random timelines, and check what must hold for every user: no notification while notifications are off, no re-ask while they are on, the cap and the ladder of each re-ask arm, no streak alarm after a lesson that day, a label and evidence ids on every event, events in time order and inside the scenario, and the same transcript for the same inputs. Further tests check that the generated users reach every Android rule and both caps.

## What it does not model yet

Each item names the question that will supply it.

- **The free streak freeze** at app open, from the return probability or a predicted lift [EV-0108]. It needs the streak freezes themselves first (Q-056, slice 2).
- **Pushes to a web user.** The reminder rules have no platform condition, so a web scenario with the permission granted would receive them. Which types Duolingo sends as web push is unknown (Q-055), so the one web scenario declines the permission, as the walk did.
- **On Android:** which hooks apply to a user, and so the real cap of the re-asks; the friend-streak asks and the friend-streak exception; the home message, the home banner and the widget's offer while notifications are off; the icon's check at a random minute after midnight, and the lost-streak, broken-heart and zero-streak icons; taps and swipes on a notification, which skip the one-hour copy; a second showing of the streak alarm's offer after a no; the drift of the phone's inexact alarms (Q-040, Q-044, Q-045, Q-050).
- **What the smart-scheduling switch really does.** It is modeled as the 24-hour timing. No source describes it (Q-021, Q-035).
- **Which copy is sent.** The bandit of the 2020 paper needs the template pool (Q-035, Q-053).
- **Streak freezes**, which change when a streak is at risk, and the frozen icon (Q-032, Q-035).
- **Email**: the weekly progress email, and any re-engagement emails after the push reminders stop (Q-052).
- **Social and league notifications** (Q-032).
- **The widget**, which is a surface with a state and not an event (Q-033).
- **A daily cap** across types (Q-055).
- **Client versus server** for the rules that public sources supplied: `decided_by` is `unknown` for some until the clock runs settle it (Q-050).

## How the rules get better

1. P3 reads the code and resources: types, channels, local schedules, copy. Rules become `confirmed` where the client decides.
2. The clock run (Q-050) replays the `clock-run` scenario on the emulator, offline. A replay test then compares its client-side events with the simulator's.
3. Real sends to the test installs (Q-055) calibrate the server-side rules, which otherwise stay `inferred` or `published`.
4. D3's lifecycle model (`findings/flows/lifecycle.md`) is generated from these rules and scenarios, so the diagram and the transcripts cannot disagree. A state in which no scenario fires a rule is listed as "nothing fires", which shows where the reconstruction is still empty.
