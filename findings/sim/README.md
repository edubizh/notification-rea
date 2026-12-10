# The notification simulator (D10)

Question: Q-054. Decision: `docs/adr/0004-simulation-and-test-accounts.md`.

The simulator replays the reconstructed notification rules over a synthetic user's timeline. It prints a day-by-day transcript of everything the product would send or ask. Every event carries the confidence label and the evidence ids of the rule that produced it.

**A simulated event is never evidence.** The transcript shows what the rules imply. Whether the rules are right is a matter for the evidence they cite.

## Files

| Path | What |
|---|---|
| `rules.yaml` | The rules and their open parameters. Schema: `schemas/sim-rules.schema.json`. |
| `scenarios/<id>.yaml` | Synthetic users. Schema: `schemas/sim-scenario.schema.json`. |
| `matrix.yaml` | The combination matrix: the profile dimensions, the combinations that cannot exist, and the timelines to replay. Schema: `schemas/sim-matrix.schema.json`. |
| `observed/<id>.yaml` | What a real install was sent, or what its phone did by itself in an offline clock run, entry by entry with its evidence: observation, not simulation. `tests/test_sim_replay.py` holds `q055-install` against the scenario of the same id, and `tests/test_sim_clock_run.py` does the same for every `clock-run-*`. |
| `../longitudinal/transcripts/<id>.md` | Generated transcripts, one per scenario. Do not edit them. |
| `../longitudinal/matrix.md` | The matrix, generated. Do not edit it. |
| `src/nrea/sim/` | The engine (`engine.py`), the user state (`state.py`), a push on its way to a phone that is off (`delivery.py`), the renderer (`transcript.py`), the matrix (`matrix.py`). |

```bash
uv run nrea sim list                 # the scenarios
uv run nrea sim run lapsed           # print one transcript
uv run nrea sim run --all --write    # regenerate every transcript after changing a rule or a scenario
uv run nrea sim lifecycle --write    # regenerate findings/flows/lifecycle.md (D3) the same way
uv run nrea sim matrix --write       # regenerate findings/longitudinal/matrix.md the same way
```

`make check` fails when a committed transcript, the lifecycle file or the matrix no longer matches the rules, when a rule cites unknown evidence, when its label is not supported by the kind of evidence it cites, or when it emits an id that is not in the catalogs.

## How a rule works

A rule says what it emits, when it can fire, and what must be true of the user at that moment.

| Timing kind (`at`) | Fires |
|---|---|
| `after_last_session_hours: N` | N hours after the user's last session, then every 24 hours until the next session. The install counts as a session. N may be fractional. Written `{hours: N, contacts: true}`, it also counts each contact that the scenario lists. |
| `daily_at: 'HH:MM'` | Every day at that local time. |
| `after_install_minutes: N` | Once, N minutes after install. For onboarding asks the minute only encodes the order. |
| `after_first_lesson_minutes: N` | Once, N minutes after the first lesson. |
| `after_each_lesson_minutes: N` | N minutes after every lesson: the end-of-lesson screens. |
| `before_each_lesson_minutes: N` | N minutes before every lesson: the app opening for it, before the lesson counts. |
| `follows: {rules: [R-…], minutes: N}` | N minutes after each event of the named rules reached the phone. With `clock: 'HH:MM'` instead of `minutes`, at that time later on the same day. With `latest: true` the named rules share one follow-up: a source is followed only if no other one reaches the phone before its follow-up is due, and of those that arrive together only the one sent last. |

| Condition (`when`) | True when |
|---|---|
| `push_permission: true` | The scenario's profile has granted the notification permission. |
| `lesson_today: false` | There is no lesson yet on that calendar day. |
| `streak_min: N`, `streak_max: N` | The streak is at least, or at most, N. A streak stays alive through the day after the last lesson, and through each missed day that a freeze covers. |
| `streak_frozen: true` | Yesterday was a missed day that a streak freeze covered. |
| `freezes_max: N` | The user holds at most N streak freezes. |
| `inactive_days_min`, `inactive_days_max` | The number of calendar days since the last active day is inside the range. |
| `last_lesson_within_hours: N` | There is a lesson, and the latest one was at most N hours ago. |
| `weekday: N` | The day of the week is N, where 0 is Monday and 6 is Sunday. |
| `days_since_install_min: N` | At least N calendar days have passed since the install. |
| `opened_within_days: N` | At most N calendar days have passed since the app was last opened: the install, a lesson, or an open that the scenario lists. A contact is no open. |
| `streak_lost: true` | The streak is 0 and there was a lesson before today, so a streak was lost. |
| `after_rule: {rule: R-…, days_min: N}` | The named rule fired earlier, at least N calendar days before (0 if left out). |
| `profile: {key: value}` | The scenario's profile has these settings. A list means any one of its values; `{min: x}`, `{max: x}` or `{above: x}` compares a number. |

A rule can also remember its own events. `limit: {max: N, gaps_days: [a, b, …]}` allows at most N events, and after the n-th event it needs the n-th gap in calendar days before the next one; the last gap repeats. The re-ask ladder of 2, then 7, then 14 days is written this way. Rules that read other rules' events run after them, and rules that wait for each other in a circle are refused when the rules load.

Two more keys came with the batch of 2026-12-10 (Q-070; "What a week of real sends and our own payloads added", below).

- `spacing: {rules: [R-…], minutes: N, step_minutes: M}`. The rule keeps its distance from the sends of the named rules, repeats to a phone that is off included. An event that is due while one of those sends is less than N minutes old is held M minutes and checked again, as often as needed. A send exactly N minutes old no longer holds it, and one that has not gone out yet does not either. A lesson during the hold ends it. Only a held event lists the two values among its assumptions.
- `silent: true`. A silent push: the server sends it once to a phone that is off, with no repeats, and it posts a notification again only if that is still showing. So one that arrives after the phone was off posts nothing, and its row says so; one that waited for the network alone still posts.

**Streak freezes (Q-057).** `freezes: {start: …}` in `rules.yaml` is the count a user holds at install, and a rule with `gives: streak_freeze` adds one with each event. A missed day while the streak is alive uses one up at its end and is frozen: the streak runs through it without growing. With none left, the streak ends [EV-0015]. Rules and channels that read the streak or the count run after the rules that give freezes. The count at install is read only when a missed day needs it, and an event whose streak ran through a frozen day lists `streak_freezes` among its assumptions.

**A phone that is off, and a contact (Q-054).** These came from the real sends to one install (Q-055), and a scenario without them runs as before.

- A scenario may list `phone_off` spans. Nothing the phone decides fires in one: no local notification, no icon change, no screen.
- A push the server sends in such a span waits. Firebase keeps it and hands it over when the phone is back [observed: EV-0126, EV-0134, EV-0243]. Until then the server sends it again at the minutes in `delivery: {resend_minutes: …}` after the first send: 5, 16, 17, 32 and 80, so six sends in all [observed on one install, on 19 of the 20 notifications of the types practice and streak saver that waited; the twentieth was confirmed after its fifth send: EV-0126, EV-0134, EV-0243]. The phone's receipt ends the repeats [inferred from EV-0129, EV-0131, EV-0132, EV-0134]. Not every kind is repeated: nine silent re-posts and one campaign push were each sent once to the phone while it was off [observed: EV-0243]. A rule marked `silent` has no repeats.
- Everything that waited arrives at once, in the order it was sent. The phone posts a delivery unless the one just before it was the same notification, a rule read from the reconnect of 2026-12-06 [inferred from EV-0135], where two pushes whose repeats interleaved were posted several times each [observed: EV-0135]. The reconnect of 2026-12-09 tests it: fed the observed send times, the rule gives each of that evening's ten notifications the number of posts the phone's log has, 16 in all [observed: EV-0243, EV-0244]. A silent push is left out of that order, which those reconnects cannot test, since every silent push in them was sent before the others.
- The event keeps the time of the first send. Its row says how often it was sent, when it arrived and how often it was posted, and the row of the phone coming back says how many messages arrive.
- A rule that `follows` a push counts from its arrival, and a push that never arrives is not followed.
- A rule with `timeout: midnight` is taken down by the phone at the first midnight after it is posted. One that arrives after its own day counts down to the wrong midnight, and its row says so [observed for the streak saver: EV-0132, EV-0135, EV-0159].
- A scenario may list `no_network` spans (Q-050): the phone is on and has no network, as in an offline clock run. What the phone decides still fires in one, and a push waits for the network as it waits for a phone that is off. A notification the phone posts itself does not wait. A contact inside such a span is refused, and so is an overlap with a `phone_off` span. The scenario `clock-run-pilot` uses one, and `findings/sim/observed/clock-run-pilot.yaml` holds what the phone did in the pilot [observed: EV-0137]; `tests/test_sim_clock_run.py` sets the two side by side and names every disagreement.
- A scenario may list `contacts`: moments at which the app reached the server without a lesson. A rule whose timing is written `{hours: N, contacts: true}` takes each as a new anchor. A contact is not an active day, so the stop still counts from the last lesson.

- A scenario may list `opens` (Q-050): moments at which the user opened the app and did no lesson, as with a tap on a notification. The phone knows of each, and the icon's week counts from the last one (`opened_within_days`). The server learns of an open only if the scenario also lists a contact at that moment. An open while the phone is off is refused.

Not modeled: Firebase's limit of 100 waiting messages, past which it drops a device's whole queue [published: EV-0133].

A **channel rule**, under `channels:` in `rules.yaml`, moves the events of the rules it applies to onto another channel while its conditions hold, for example the `_haptic` form of a channel, which vibrates. The transcript names the channel in the event's row, adds the channel rule's id after a plus sign in the Rule column, and lists its label and evidence in a Channels table.

The surfaces are `push` for a notification the server sends, `local` for one the phone posts by itself, `app_icon` for the home-screen icon, and `in_app`, `os_dialog`, `email` and `widget`.

Every scenario's profile states two settings. `push_permission` says whether pushes can arrive at all. `smart_scheduling` is the switch that overrides the reminder time the user set [published: EV-0022], and it selects which of the two reminder rules applies. The one new web user we created had the switch on [confirmed: EV-0047], and so do the scenarios, except `fixed-time`, which tests the other path.

A value can be a parameter: `$stop_after_days`, or `$stop_after_days-1`. Parameters are the values the evidence leaves open. Each has its own label, and each event lists the parameters it depended on in its Assumes column. A parameter marked `setting: true` is one a scenario's profile may state: the user's own choice, such as the reminder time or the streak alarm's time, or a value that was measured for the scenario's install, such as the reminder's delay. Its value is the default, and when the profile states its own, the event does not list it as an assumption.

The Android rules read more profile keys: the primer's answer, the Android version, the experiment arms, the phone's maker, the streak alarm's answer and time, the exact-alarm permission, the local flags and the 2-hour response rate. They are the dimensions of the combination matrix, so `matrix.yaml` lists them once, with their values and what each stands for, and the property tests draw their users from the same list. A scenario that leaves a key out gets none of the rules that need it.

## The combination matrix (Q-056)

`uv run nrea sim matrix --write` replays each timeline of `matrix.yaml` as an Android user, once for every combination of the dimensions that can exist, and writes `findings/longitudinal/matrix.md`. For each timeline it gives the number of distinct transcripts, which dimensions change which rules, each rule's different lists of events with the combinations that get them, and the combinations that are shown the most and the fewest notifications. What it shows, chain by chain, is in `findings/longitudinal/README.md`.

- **A timeline is a scenario's lessons.** The matrix keeps them and replaces the scenario's profile with each combination in turn, so a timeline's title in `matrix.yaml` describes only the lessons.
- **Excluded means impossible, not irrelevant.** `excluded` lists only the combinations that cannot exist, each with its evidence. A dimension that does not matter in some case, such as the re-ask arm while notifications are on, stays in: the matrix finds that by itself.
- **The counts are exact, without running every combination.** The engine gets a profile that holds values only for the dimensions chosen so far. A run that reads a dimension without a value stops, and starts again once for each of its values. A finished run has read only some dimensions, so its events hold for every value of the others. Each rule runs this way alone, with the rules it reads and its channel rules. Two combinations get the same transcript exactly when every rule gives them the same events. All six timelines take about 16 seconds with the 21 dimensions and the rules of 2026-12-10 (ten before the reminder read the churn-prevention pushes, which read the freezes).
- **A dimension changes a rule** when two combinations that can exist, and differ only in that dimension, get different events from it.
- **What it checks against.** Tests hold the matrix to plain runs of every combination on small matrices, and a property test holds it to plain runs of random combinations on random timelines. A one-off run of all 114,688 combinations on two timelines gave the same groups.
- **The counts weigh every value the same.** They count combinations, not users, and say nothing about how many users have a value.

The user's state uses Duolingo's own seven growth-model states [published: EV-0019]: new, current, reactivated, resurrected, at-risk WAU, at-risk MAU and dormant.

## What version 0 models

Version 0 holds what public sources say (`findings/prior-art.md` section 5), what Duolingo's public 2020 dataset shows (`findings/flows/decision-logic.md` section 2), and two defaults read from the live site on 2026-11-30: the reminder time and the smart-scheduling switch [confirmed: EV-0047]. No send has been observed yet, so no rule's behavior has been checked against the current product.

| Rule | Label | Open parameters |
|---|---|---|
| Daily practice reminder, 23.5 hours after the last session, while smart scheduling is on | published [EV-0042, EV-0043, EV-0020, EV-0003] | `reminder_delay_hours` (23.5; the CEO says 24), `stop_after_days` |
| Daily practice reminder at the fixed reminder time, while smart scheduling is off, unless a lesson came earlier that day | inferred [EV-0001, EV-0022, EV-0047, EV-0033] | `reminder_time` (17:00, confirmed as the default), `stop_after_days` |
| Stop notice on the stop day, at the time the reminders come, then no more practice reminders | published [EV-0004, EV-0020] | `stop_after_days` (5 in 2022, 7 in 2023); `reminder_time` on the fixed path |
| Streak saver at 22:00 for a user with a live streak and no lesson yet that day | published [EV-0042, EV-0013] | `streak_saver_time` (22:00, from a third-party transcript of the source) |
| Streak freeze used: a push on the day after each covered day | inferred [EV-0015, EV-0022, EV-0069, EV-0111] | `freeze_used_time` (00:00, a placeholder); `streak_freezes` (2 at install; observed on one new user, EV-0123) |
| Six onboarding asks on iOS, in their published order | published [EV-0022, EV-0023, EV-0014]; the system dialog is inferred | none |
| Three onboarding asks on the web, in the order seen on screen, and the browser's dialog if the primer is accepted | observed [EV-0039, EV-0040]; the dialog is confirmed in code and was not seen [EV-0041] | none; the scenario's `primer_answer` setting picks the path |

## What the Android rules model (P3, Q-056)

These come from the code of Duolingo 6.106.7 (2508), as the P3 gate audited it [EV-0110]. Of these, the primer and Android's dialog have been seen on a device, in two walks of the sign-up [EV-0112, EV-0116], and the icon's checks in five offline clock runs on two installs [EV-0137, EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]. The phone's own notifications did not fire in those runs [observed: EV-0137, EV-0145, EV-0151]; the targeted one-hour copy is control on both installs [observed: EV-0114], and whether their flags allow the others was not read. Each is `decided_by: client`, because the code shows that the phone decides.

| Rule | Label | Open parameters and switches |
|---|---|---|
| The Android primer during onboarding, and Android's dialog after a yes on Android 13 or later | the primer inferred (its place in the flow was not traced) [EV-0081, EV-0083, EV-0109]; the dialog confirmed [EV-0081, EV-0109, EV-0110] | `primer_answer`, `android_13_plus` |
| The phone's own practice reminder: daily at a stored minute, only within 6 days of the latest XP and on a day without XP | confirmed [EV-0080, EV-0085, EV-0109, EV-0110] | `local_reminder_time` (inferred); `local_practice_reminder` |
| The phone's one-hour copy of a practice push or a streak saver, while no lesson came since, when the push leaves the re-send to the phone; in the targeted re-send's treatment only from the 15th day. One copy per tag: every push of the type practice shares it, the churn-prevention pushes too, and a later one before it is due replaces it | inferred [EV-0078, EV-0079, EV-0155, EV-0156, EV-0239, EV-0244, EV-0245]: the branches confirmed, the copy seen for a payload of ours and for three real pushes that arrived together and got one alarm; the lesson as the push gone and the account age our reading | `server_repost` (off), `targeted_local_resend` |
| The last streak saver at 23:50, after the phone's one-hour copy of a streak saver that came before 23:00 | inferred [EV-0155, EV-0080, EV-0119, EV-0132]: the branch confirmed in code [confirmed: EV-0155]; the rule follows the inferred one-hour copy and reads a lesson as the push gone, and it was never seen on a device (our install was control for it and got nothing at 23:50) | `streak_saver_window_resend`; `streak_saver_time` (22:00, published; a setting) |
| The streak alarm's offer at the end of a lesson, then the alarm daily at the time picked, while the streak is alive and not yet extended | confirmed [EV-0077, EV-0080, EV-0097 to EV-0100, EV-0109, EV-0110] | `streak_alarm_time` (a setting); `maker`, `streak_alarm_arm`, `streak_alarm_answer`, `exact_alarm` |
| The home-screen icon at 12:00, 18:00 and 21:00 while the streak is alive and not yet extended | confirmed [EV-0102, EV-0103, EV-0104, EV-0109, EV-0110]; the release build sets these checks inexactly, so they can run up to an hour late (EV-0109, EV-0141) | none. It needs no permission: the install that said no showed all three [observed: EV-0151]. Not modeled: the code runs the check only while the app's icon feature is on (EV-0104, EV-0157), and the rules apply to every Android user |
| The frozen icon at the check after midnight on the day after a frozen day, in place of the 12:00 and 18:00 icons | the first night observed in four runs on two installs [observed: EV-0137, EV-0145, EV-0149, EV-0151]; the second night split, two runs frozen and two inactive (see "What the clock runs added"), so six of eight checks agree; the condition inferred, the simulator's freeze ledger standing in for yesterday's saved day summary that the code reads [inferred from EV-0102, EV-0103, EV-0109, EV-0110, EV-0111, EV-0157] | `icon_midnight_check_time` (00:30, a stand-in for the minute the phone draws) |
| A streak-saver icon at 21:00 once the streak is lost, through the sixth day after the last open of the app, and nothing after that until the next open | observed [EV-0145, EV-0147, EV-0149, EV-0150, EV-0151]; the rule inferred from those five legs; the check in the code, EV-0102, EV-0104, EV-0157 | none |
| The free streak freeze at app open, one rule per arm: OLD_CONTROL and COOLDOWN at a return probability of 0.5 or less, at least 8 or 4 days apart; MODEL_0_THRESHOLD and MODEL_1_THRESHOLD on a predicted lift of 0.0 or 0.01; nothing in CONTROL. Until 2026-12-08 the rules had "above 0.5", from a comparison the decompiled tree printed reversed | inferred [EV-0108, EV-0110, EV-0111, EV-0152, EV-0015]; the thresholds and waits confirmed, what the callers do with a yes is not read. Our readings: the wait counts from the last gift, where the code counts from the last decision; CONTROL gives nothing, where the code runs the same test on a probability passed in (EV-0152). Since 2026-12-10 the rules have the code's gate of a streak of at least 1 (EV-0152), so the first lesson after a lost streak brings no gift. Not modeled: the gate of a hash bucket for app opens that takes another path (EV-0152), and an open without a lesson, since the rules decide just before a lesson | `free_freeze_arm`, `return_probability`, `freeze_lift`; `streak_freeze_max` (2, published) |
| The end-of-lesson re-asks while notifications are off: CONTROL at most 2, 3 days apart and 3 days after the primer; PARITY 2, 2 days apart; SPREAD_OUT and SHOW_MORE on the ladder of 2, 7 and 14 days | CONTROL and PARITY inferred; SPREAD_OUT and SHOW_MORE confirmed [EV-0081, EV-0083, EV-0086, EV-0094, EV-0095, EV-0109, EV-0110] | `reask_arm`; `reask_cap_spread_out` (8) and `reask_cap_show_more` (12), inferred, because they hold only when all four hooks apply |
| Channel rules: the practice push vibrates when the 2-hour response rate is 0.3 or less, or for the AR-WAU group (streak 0, last XP 3 to 6 days ago) | confirmed [EV-0106, EV-0109, EV-0110] | `response_rate_2h` |

The property tests in `tests/test_sim_properties.py` draw random combinations of these keys and random timelines, and check what must hold for every user: no notification while notifications are off, no re-ask while they are on, the cap and the ladder of each re-ask arm, no streak alarm after a lesson that day, a label and evidence ids on every event, events in time order and inside the scenario, and the same transcript for the same inputs. Further tests check that the generated users reach every Android rule and both caps. A second strategy draws users whose phone goes off for up to four spans, and checks that a phone that is off decides nothing, that only a push sent then waits, and that it arrives while the phone is on and is posted at least once and no more often than it was sent.

## What the email rules model (Q-051)

Three rules, all `decided_by: server`, all behind the profile key `email`: an account with an email address, and the email switches as a new user has them, all on [confirmed: EV-0047]. A scenario without the key gets no email, which is the state of our test installs. No email has reached an inbox of ours.

| Rule | Label | Open parameters |
|---|---|---|
| Reminder email at a fixed hour on a day without a lesson by then, on the first to sixth day since the last active day | inferred [EV-0052, EV-0053, EV-0047, EV-0049]: the two inbox records are of signups who did no lessons | `email_reminder_time` (17:00, a placeholder), `email_stop_after_days` (7, published: day 7 and day 8 in the two records) |
| "Last reminder" email on the seventh such day | inferred [EV-0052, EV-0053] | the same two |
| Weekly progress email | published [EV-0050, EV-0047, EV-0049] | `weekly_email_weekday` (Monday), `weekly_email_time` (12:00), `weekly_email_first_after_days` (7) and `weekly_email_stop_after_days` (21): all placeholders, inferred |

`email` is a dimension of the matrix. It changes these three rules and no other, and no other dimension changes them. The matrix's "notifications shown" counts the push and local surfaces only, so emails do not move those numbers.

## What the real sends to one install added (Q-055, Q-054)

One Android install was read for five days (`findings/longitudinal/README.md`, "Real sends to our own install"). Three rules and two parameters come from it. Each is `decided_by: server` and labelled inferred, because one install shows what happened to it and not who else gets it.

| Rule or parameter | Label | Open parameters and switches |
|---|---|---|
| A second practice push on a day without a lesson, flagged churn prevention, from the first day after the last active one until the reminders stop | inferred [EV-0126, EV-0134, EV-0243, EV-0118, EV-0020]: sent on each of seven days, the seventh among them, where the rule has stopped | `churn_prevention` (who gets it is not known); `churn_prevention_time` (17:00, a stand-in: the first of a day came between 16:21 and 17:34) |
| The server's re-post: one hour after a practice push or a streak saver reached the phone, the server sends a silent message, and the phone posts the notification again if it is still showing [confirmed: EV-0080]. Of the three seen on the first evening, one posted nothing, because another push had replaced its notification [observed: EV-0129]; the simulator has no shade and posts every one that reaches a phone that was on. It skips the re-post after a lesson that day, reading the lesson as the notification gone, as for the phone's own copy; that is neither seen nor read in code | inferred [EV-0129, EV-0131, EV-0132, EV-0119, EV-0159, EV-0243, EV-0244]: seen for two practice pushes and one streak saver on one evening of one install, and for nine pushes delivered together three days later | `server_repost` |
| The reminder counts from a contact as well as from a lesson | inferred [EV-0127, EV-0134, EV-0126, EV-0128, EV-0135]; which contact counts is open: a write of the user at 21:30:36 on the first day did not move the first reminder (EV-0128) | `contact_moves_reminder` (a switch, on); the scenario lists the contacts |
| The reminder's delay may be stated by a scenario | 23.5 hours stays the published default. `q055-install` states 24 hours. The first reminder came 24 h 0 min 2 s after the lesson [observed: EV-0127], which one lesson cannot tell from the same clock time the next day. Three later reminders came 24, 48 and 72 hours after a write of the user at 20:01:34 [observed: EV-0134]; they fit a 24-hour delay only if that contact anchors them, and the zone the server held changed at the same write [inferred from EV-0134, EV-0131] | `reminder_delay_hours` |

`server_repost` and `churn_prevention` are dimensions of the matrix. Since Q-045 (2026-12-08) `server_repost` off stands for a payload that leaves the re-send to the phone, and the phone's own copy needs it. Read as raw instructions (jadx's fallback mode), a payload whose `resend_driver` is set and is not `client`, such as `backend`, makes the phone cancel its copies and schedule none [confirmed: EV-0156]. That the server re-posts exactly the pushes it marks so, and no others, so that one push gets the server's copy or the phone's and never both, is an assumption of the simulator, not a finding: our install's payloads said `backend` for six days and it got the server's re-posts [inferred from EV-0129, EV-0131, EV-0132, EV-0243]. On its seventh day three pushes said `client` and the phone set its own copy [observed: EV-0243, EV-0244]; whether the server re-posted those three as well was not read (unknown 21 in `findings/REPORT.md` section 11, Q-059). The switch is also one per user, where the code reads the driver per payload (EV-0156) and the install's payloads changed it from one day to the next.

The phone's copy now has two rules per type: one outside the targeted re-send's treatment, for any account, and one inside it, from the 15th day after the install. That day is a stand-in [inferred from EV-0156]: the code needs more than 14 days since a user timestamp that defaults to the account's creation (its field name unread) and since the last resurrection. The 15th calendar day can come up to a day after the code would allow the copy, and the simulator has no resurrection, so a user who came back within 14 days gets a copy the code refuses.

The 23:50 copy, read the same way, follows only a one-hour copy of a streak saver that the phone posted before 23:00 [confirmed: EV-0155]. So with the streak saver at the published 22:00, whose one-hour copy would come at 23:00, it never fires [inferred from EV-0155 and the stated hour, EV-0042]. Two of our install's three streak savers were sent at 20:03 [observed: EV-0134]; at that hour a phone's copy would come at 21:03 and the 23:50 copy would follow [inferred from EV-0155, EV-0134]. That install made no copy, since its payloads left the re-send to the server (EV-0131, EV-0132). The `streak_saver_time` parameter is now a setting that a scenario may state; no committed scenario states 20:03, so no transcript and no row of the matrix has the 23:50 copy, and only a test variant in `tests/test_sim_files.py` reaches it.

The Q-045 changes, this one and the free freeze's corrected comparison, moved the matrix's counts, which are simulator output and not evidence. On the at-risk timeline the largest count of notifications shown fell from 84 to 68, and the distinct transcripts on four timelines fell from 30,880 to 11,680 (`findings/longitudinal/matrix.md` before and after that commit). With `server_repost` and `churn_prevention` both fixed off in a copy of `matrix.yaml`, the largest count fell from 51 to 48; that run is in no committed file.

**How the rules are held against the install.** This paragraph is the state of 2026-12-06, when five days had been read; the numbers for eight days are in the next section. `scenarios/q055-install.yaml` is the install as a scenario: its settings, its one lesson, the spans in which the phone was off and the one contact. `observed/q055-install.yaml` lists the sends that were read, the icon's one check and the reconnects. `tests/test_sim_replay.py` sets them side by side. Fed the observed send times of the first five days, the delivery rules reproduce what the phone got at the first two reconnects, 12 messages and 2 posts, then 53 and 27 [observed: EV-0126, EV-0134, EV-0135]. That was a fit, not a test: the ladder of re-sends was read from these same pushes (EV-0126, EV-0134) and the posting rule from the second reconnect (EV-0135). The payload's switches `stale_notif_condition` and `notif_grouping_condition`, which no code reads by name, could give the same posts (EV-0138).

## What a week of real sends and our own payloads added (Q-058, Q-046, Q-070)

Three more days of the same install were read in one reconnect on 2026-12-09 [observed: EV-0243, EV-0244, EV-0245], and our own payloads were delivered to the app offline, one for each kind it knows [observed: EV-0239, EV-0246, EV-0253]. The batch of 2026-12-10 built what `findings/flows/decision-logic.md` section 6 asked for. Each server rule here is inferred from the one install.

| Rule or parameter | Label | Open parameters and switches |
|---|---|---|
| The reminder keeps its distance: due at its base time, it is held 20 minutes at a time while a churn-prevention push was sent to the phone less than 30 minutes before, repeats included | The 30 minutes published, a former team lead's own account [EV-0174]; that the reminder is the push that waits, the step and the list of pushes it waits for inferred from six evenings [EV-0134, EV-0243] | `reminder_spacing_minutes` (30), `reminder_spacing_step_minutes` (20). Only the churn-prevention pushes are on the list: whether a streak saver, a silent re-post or a campaign push holds it is not known. The fixed-time reminder is not spaced |
| A second churn-prevention push each day once the streak is lost, until the reminders stop | inferred [EV-0134, EV-0243, EV-0126, EV-0131]: four days of four. The trigger is one reading of two, since the fourth day without a lesson began on the day the streak was lost; the lost streak is taken because it keeps the install's count at three pushes on each of its seven days | `churn_prevention`; `churn_prevention_second_time` (18:32, a stand-in on a half-hour grid: it came at 18:02, 19:32, 19:02 and 18:32) |
| The server's re-post is silent: sent once to a phone that is off, and it posts nothing when the phone was off in between | observed for nine re-posts on one install [EV-0243, EV-0244] | none |
| The phone's one-hour copy is one per tag, and the churn-prevention pushes share it with the reminder | the replacing work confirmed [EV-0079]; three real pushes that arrived together got one alarm and one copy [observed: EV-0244, EV-0245] | `server_repost` (off). Whether a push of another tag replaces the alarm was not read |
| The free freeze needs a streak of at least 1 | confirmed [EV-0152] | none |

**The install against the rules, eight days.** `observed/q055-install.yaml` now lists 34 sends, 133 messages: 18 practice pushes, 11 of them flagged churn prevention, three streak savers, twelve silent re-posts and one campaign push. `tests/test_sim_replay.py` holds:

- **The posting rule passed a test it was not drawn from.** Fed the observed send times of 2026-12-07 to 12-09, the delivery rules give the phone's 64 messages, and the posting rule, read from the reconnect of 12-06, gives each of the ten notifications its number of posts: 1, 2, 2, 1, 2, 1, 2, 2, 2 and 1, 16 in all, as the phone's own log has them [observed: EV-0243, EV-0244]. The nine silent re-posts posted nothing [observed: EV-0244].
- **Fed the observed sends of the churn-prevention pushes, the distance rule gives each of the six evening reminders to within 20 seconds:** unheld on three evenings, then held 40, 20 and 40 minutes. That is a fit: the rule was read from these six evenings.
- **24 of the 34 sends have their simulated event within the stated distance:** four reminders within a minute, six first churn-prevention pushes within 40 minutes of 17:00, three second ones within 61 minutes of 18:32, and eleven of the twelve silent re-posts within a minute.
- **Seven disagreements are written into the file, and the test fails when one goes away unnoticed:**
  - the three streak savers came at 22:28, 20:03 and 20:03 [observed: EV-0131, EV-0134], where the rule has the published 22:00, and the first one's re-post is off by the same 28 minutes [observed: EV-0132]
  - the reminders of 12-06 and 12-08 came at 20:01 and 20:21 [observed: EV-0134, EV-0243], where the scenario has 20:41: its second churn-prevention push stands at 18:32 on every day, and the install's came at 18:02 and 19:02 on those two
  - on the seventh day without a lesson the install got an evening push shaped as a message from Lily, at 20:41 [observed: EV-0243], where the simulator has the stop notice at 20:01
- **Three sends have no rule:** the campaign push about the year in review, and the two churn-prevention pushes of the seventh day, on which the simulator's rules have stopped [observed: EV-0243]. Duolingo's stated stop is kept: the eighth day is unread (Q-059), and the phone had been online twice without a lesson, so the server's count of days may not be ours.
- **Two simulated pushes were not seen:** the push for a used freeze, at 00:00 on the two days after a covered day. The phone was on and watched at the first of those minutes (EV-0132).
- **The scenario's own run does not reproduce the posts at the last two reconnects** (58 messages and 10 posts for the observed 53 and 27; 51 and 7 for 64 and 16). Its ladders of sends do not interleave, because its streak savers go out at 22:00 and its pushes stand at fixed stand-in times; and on the seventh day it has the stop notice where the install got three practice pushes.

**Not built, on purpose:**

- **Who makes the one-hour copy, by day.** The install's payloads said `resend_driver: backend` on six days and `client` on the seventh [observed: EV-0243], and the phone then set its own copy [observed: EV-0244, EV-0245]. The decision logic asked for a value of the scenario by day. It would change no simulated event: on the seventh day the simulator has the stop notice, and a copy of that kind is not modeled. So the value is data in the observed file (`resend_driver` on the three sends, and the alarm the phone set), and `server_repost` stays one switch per user.
- **The stop.** Two readings fit, a later stop or a count restarted by a contact, so the rule keeps the published seventh day and the file records the disagreement.
- **The campaign push.** One push to one install [observed: EV-0243]; data only.
- **The shade.** Our own payloads showed which post replaces which: one notification per kind, replaced and alerted again by a repeat, with a timeout of 48 hours unless the payload carries a timer [observed: EV-0246, EV-0252, EV-0253]. The simulator still keeps no shade. One would tie every rule of a kind to every other one of that kind, which the matrix's rule-by-rule method does not carry, and the counts of notifications shown do not need it. So a re-post is listed whenever it reaches a phone that was on, and the 48 hours stay data.
- **A silent icon switch by push** (`app_icon_update`) [confirmed: EV-0104; observed: EV-0252] and the louder channel a payload can ask for [observed: EV-0246, EV-0252]: seen only with payloads of our own, never sent to us by the server, so there is no rule for when they come.

## What the clock runs added (Q-050)

Five offline clock runs on two installs (`findings/longitudinal/README.md`, Part 1 and "The clock runs in the simulator") are three scenarios and three observed files: `clock-run-pilot` (the yes install's month, with one open on day 31, and the pilot's first three days of it), `clock-run-tap` (the same install after one tap on its reminder) and `clock-run-no-install` (the install that declined the permission: its first week, then two opens). `tests/test_sim_clock_run.py` sets each scenario beside its file.

- **What agrees, and what that is worth.** The phones posted nothing offline [observed: EV-0137, EV-0145, EV-0147, EV-0149, EV-0150, EV-0151], and neither does the simulated phone in the three scenarios. That tests little: offline no push came for a copy to follow; the scenarios switch off the phone's own reminder, whose flag on these installs was not read, and its streak alarm, whose arm is control on both (EV-0119); and one install had said no to notifications (EV-0151). Of the 38 icon entries in the observed files, 37 have their simulated event; the pilot's three days and the month's run from the same snapshot share their entries (EV-0137, EV-0145). The pairing is by rule and day: within 61 minutes for a check at a full hour, which the runs delivered at the end of its one-hour window, and within 90 minutes of 00:30 for a check after midnight, a window that admits any minute the phone draws. This is a fit, not a test. The lost-streak rule, behind 23 of the 37, and the time of the frozen icon were written from these same runs, so they agree by construction; a run they were not drawn from would test them. Where the phone held no alarm, the simulated phone does nothing either, and the lost-streak rule's week was read from that too. The icon going back to its default after midnight, listed day by day in the three files, has no rule.
- **What disagrees, and is named in the file.** After the second midnight without a lesson, the install that had not been opened since its lesson showed an icon for an inactive user in both its runs [observed: EV-0137, EV-0145], where the simulator's second freeze keeps the frozen icon, as the other two runs showed it [observed: EV-0149, EV-0151]. What decides it is not known. Read as raw instructions (jadx's fallback mode, Q-045), the icon's decider gives the frozen icon only while the saved streak reads alive and yesterday's saved day summary is frozen and not extended, and it reads no count of freezes [confirmed: EV-0157]. This install's saved files, read at the end of the month's run, hold one day summary, for 12-02, not frozen, and the streak's last extended day 12-02, none rewritten offline [observed: EV-0146]. On the code as read, those records give no frozen icon on either night, yet the first night showed one [inferred from EV-0139, EV-0146, EV-0157]. The parts that could explain it were not read: whether the summaries refreshed at a check before 02:00 can hold a frozen day the device never synced, the override for a repaired streak, and the hand-off when the current icon is an inactive one (EV-0157). The tap run started from the same snapshot [observed: EV-0148, EV-0149], so that difference arose after it, and the open is the one step that run added; the install that said no was never opened and showed the frozen icon on both nights [observed: EV-0151]. The disagreement stays, with its cause open.
- **Built, tests first.** The frozen icon moved from 12:00 to the check after midnight, at a stand-in minute of 00:30. A new rule gives a streak-saver icon at 21:00 once the streak is lost, through the sixth day after the last open. For it the scenario learned `opens`, and the rules learned `opened_within_days` and `streak_lost`. The matrix's counts of transcripts and of notifications shown did not change: the new rule reads only the freeze dimensions, which already split the groups, and the icon is not a notification shown.
- **Not built, on purpose:**
  - The widget's count of days away. The code's rule is read [confirmed: EV-0142] and the runs saw the count [observed: EV-0146, EV-0147], but the simulator has no widget, and Android rebuilds the card about hourly, which no hop moves [observed: EV-0146]. The cards seen are data in the observed file.
  - The shade's clean-up after 48 hours. The code's rule is read [confirmed: EV-0138]. In the run to day 30 the reminder left at the 04:00 job 55 hours after its post, having stayed at 7 and 31 hours [observed: EV-0145]: that fits 48 hours without pinning it, that this job made the cancel is a reading, as no cancel call was hooked (EV-0137), and the payload's `stale_notif_condition`, which no code reads by name, is another candidate (EV-0138). A rule would mark what is still posted 48 hours on, which needs to know which post replaces which, and that is open (EV-0135). It is data in the observed file.
  - The screens at an open ("Am I dreaming? You came back!" at 31 days, "Welcome back!" at 14.7, nothing at 6.7) and the sign-up's timers for a streak of 0, which fired and showed nothing [observed: EV-0147, EV-0150, EV-0151]. One or two opens each, and what picks them was not read.

## What it does not model yet

Each item names the question that will supply it.

- **More of the streak freezes** (Q-057 modeled the count, its use on a missed day, the free freeze at app open and the frozen icon): freezes bought with gems, freezes given when a later streak starts, Earn Back and repair, the free freeze at the end of a lesson (award source `session_end`), whether a freeze the user holds keeps the streak saver back (H-14), and the `streak_frozen` flag that gives a practice push another sound [EV-0073].
- **Pushes to a web user.** The reminder rules have no platform condition, so a web scenario with the permission granted would receive them. Which types Duolingo sends as web push is unknown (Q-055), so the one web scenario declines the permission, as the walk did.
- **On Android:** the second notification ask at the end of the onboarding lesson for a user who said no, seen in one walk [EV-0112, EV-0115], and whether it counts toward the limits of the later asks; the widget, streak-goal and profile asks of the sign-up [EV-0112, EV-0116]; which hooks apply to a user, and so the real cap of the re-asks; the friend-streak asks and the friend-streak exception; the home message, the home banner and the widget's offer while notifications are off; the minute the icon's check after midnight draws, the icon going back to its default after midnight, and the broken-heart and zero-streak icons; what a tap or a swipe does to a notification, which skips the one-hour copy (a scenario's `opens` holds only that the app was opened); the screens at an open after days away; a second showing of the streak alarm's offer after a no; the drift of the phone's inexact alarms (Q-040, Q-044, Q-045, Q-050).
- **What the smart-scheduling switch really does.** It is modeled as the 24-hour timing. No source describes it (Q-021, Q-035).
- **Which copy is sent.** The bandit of the 2020 paper needs the template pool (Q-035, Q-053).
- **More of email** (Q-051's third slice modeled the reminder email, its "last reminder" and the weekly progress email, below): the reminder emails that came back after the stop email in one log, the email an hour after onboarding, the seasonal campaigns, the Year in Review and the prompts to a lapsed user's friends (Q-055).
- **Social and league notifications** (Q-032).
- **The widget**, which is a surface with a state and not an event, rebuilt about hourly by Android (Q-033, Q-050). Its count of days away is read in the code and seen in the clock runs, and kept as data in `observed/clock-run-pilot.yaml`.
- **The shade.** How long a notification stays posted: a later push of its kind replaces it, a timeout of 48 hours or of its timer takes it down, and the app's own clean-up at its 04:00 job removes what is older than 48 hours [confirmed: EV-0138; observed: EV-0145, EV-0246, EV-0252, EV-0253]. Why it is not built is in "What a week of real sends and our own payloads added".
- **A daily cap** across types (Q-055).
- **What one real install showed and the rules still do not have** (Q-055; `findings/longitudinal/README.md`, "Real sends to our own install"):
  - what sets the streak saver's hour: three evenings gave 22:28, 20:03 and 20:03, and two readings fit the last two equally, so the rule keeps the published 22:00 [EV-0131, EV-0134]
  - the slot of the second churn-prevention push, which moved on a half-hour grid from day to day, so the scenario's reminder is held on evenings on which the install's was not [EV-0134, EV-0243]
  - the stop: three practice pushes on the seventh day without a lesson and no stop notice by that evening [EV-0243]
  - whether a re-post has anything left to post again when another push of its kind came in between [EV-0126, EV-0129, EV-0135]
  - the phone dropping a streak saver that arrives before 20:00 [EV-0068]
  - the words, which changed by the day and hardened once the streak was gone [EV-0126, EV-0134]
  - the timezone the phone reports, which the server's record follows [EV-0125, EV-0126]
  - what a phone does as it boots: on the install the icon caught up with the step it had missed [EV-0124, EV-0135]
  - which contact with the server moves the reminder: a scenario has to list the ones that count [EV-0128, EV-0135]
- **Client versus server** for the rules that public sources supplied: `decided_by` is `unknown` for some until the clock runs settle it (Q-050).

## How the rules get better

1. P3 reads the code and resources: types, channels, local schedules, copy. Rules become `confirmed` where the client decides.
2. The clock run (Q-050) replays the `clock-run` scenario on the emulator, offline. A replay test then compares its client-side events with the simulator's.
3. Real sends to the test installs (Q-055) calibrate the server-side rules, which otherwise stay `inferred` or `published`. The first install is in `observed/q055-install.yaml`. A second read of the same install (Q-058) added three days to it on 2026-12-10, tested the posting rule and brought the rule changes of "What a week of real sends and our own payloads added". Another install would add a second file.
4. D3's lifecycle model (`findings/flows/lifecycle.md`) is generated from these rules and scenarios, so the diagram and the transcripts cannot disagree. A state in which no scenario fires a rule is listed as "nothing fires", which shows where the reconstruction is still empty.
