# Report (D9): how Duolingo's notification system works, and why

Question: Q-074. Version 0, written 2026-11-30. The audit of the whole (Q-080) has not run.

This report can be read on its own. It says what Duolingo sends and asks, when and why, what that shows about how it designs for retention, and what is still unknown. Every statement names its evidence, and the detail is in the files it points to.

**Read this first: what version 0 covers.**
- **Covered first-hand:** the website. Three passes on 2026-11-30 without an account: the scripts, the service worker, a walk through onboarding, and a new user's default settings.
- **Covered from public sources:** what Duolingo's own people have said and published between 2017 and 2026, and the data Duolingo released with its 2020 paper.
- **Not covered:** the Android app. It was obtained and verified on 2026-12-01, after this version was written, and its code has not been read yet [confirmed: EV-0062]. iOS is known from public sources only.
- **Not observed at all:** a delivered notification or email, on any surface.

So the timing and stop rules below are what Duolingo says it does. The ask flow on the web is what we saw. Nothing here is yet a record of messages received.

## Confidence labels

| Label | Meaning |
|---|---|
| confirmed | Seen in code, resources or traffic |
| observed | Seen in the product's behavior |
| published | Stated by Duolingo, or in a credible source about Duolingo |
| inferred | Reasoned from the above, with the reasoning written down |

## 1. Summary

1. **An engaged user gets at most two streak pushes a day.** A practice reminder, and a streak saver at 22:00 if the day still has no lesson [published: EV-0042].
2. **The reminder follows the user's behavior, not the user's plan.** It goes out 23.5 hours after the last practice. Duolingo moved to this from a time picked by the user, and says nothing more complex has beaten it [published: EV-0042, EV-0043]. A new user starts in this mode, with 17:00 as the time used otherwise [confirmed: EV-0047].
3. **The push reminders stop.** After five days without practice (2022) or seven (2023, 2025), a last message says they will stop for now [published: EV-0020, EV-0004, EV-0050]. In Duolingo's 2020 data a run of daily reminders ends after six, and the share followed by a lesson falls from 17% for the first to 3 to 4% from the fourth on [published: EV-0033].
4. **The words are chosen by a learning system, the slot is not.** In 2020 a bandit picked each reminder's template from those eligible for the user and avoided recent repeats [published: EV-0003].
5. **Volume is capped by governance.** Raising the number of notifications needs the CEO's approval [published: EV-0013].
6. **The permission is asked on Duolingo's own screen first, with one sentence about habit.** The sentence on the web today is the one Duolingo showed for iOS in 2024 [observed: EV-0040; published: EV-0022]. On the web that screen followed the daily-goal question and came before any sign-up, in the one walk we made [observed: EV-0039].
7. **On the web a refusal does not spend the browser's dialog.** BLOCK on the primer never touches the browser's permission, the screen's main button accepts, and a home message is a candidate to ask again [observed: EV-0040; confirmed: EV-0041, EV-0049].
8. **Everything else starts switched on.** The one new web user we created had the push reminder, the email reminder and 18 email switches on, and could not open the notification settings without an account [confirmed: EV-0047, EV-0048].
9. **The design in one line:** build something the user owns in the first week, then remind them at their own hour not to lose it, in the voice of a character who can be disappointed, and stop before the channel is worn out [inferred; `psychology.md` section 1].
10. **After the stop the channel and the sender change:** a weekly progress email, campaigns at set times of the year, and prompts that ask the user's friends to bring them back [published: EV-0050]. Two third-party inbox records show reminder emails with a stop of their own, which in one record did not hold [published: EV-0052, EV-0053].
11. **The largest gaps:** the Android app, and any delivered message on any channel.

## 2. The daily loop

The diagram shows the rules of `sim/rules.yaml` for a user with a streak, smart scheduling on and pushes allowed. The delay and the 22:00 are published [EV-0042]. The stop day is published as five or seven and drawn as seven [EV-0020, EV-0004].

```mermaid
flowchart TD
    L["Lesson at time T"] --> Q1{"Next day: a lesson before T minus 30 min?"}
    Q1 -- yes --> L
    Q1 -- no --> R["Practice reminder at T minus 30 min"]
    R --> Q2{"A lesson by 22:00?"}
    Q2 -- yes --> L
    Q2 -- "no, and the streak is alive" --> S["Streak saver at 22:00"]
    S --> Q3{"A lesson before midnight?"}
    Q3 -- yes --> L
    Q3 -- no --> M["Day missed: a freeze is used, or the streak ends"]
    M --> Q4{"Days in a row without practice"}
    Q4 -- "1 to 6" --> R2["Reminder again at the same time"]
    R2 --> Q4
    Q4 -- "7" --> N["Stop notice, then no practice reminders"]
    N --> Z["Unknown: what follows (Q-051, Q-052)"]
```

The user's whole lifecycle, with what fires in each of Duolingo's own growth states, is generated from the same rules in `flows/lifecycle.md`. Eight day-by-day transcripts are in `longitudinal/transcripts/`. A transcript line is a simulated event and never evidence: it carries the label of the rule behind it.

What the transcripts show:
- A learner with a steady hour is reminded every day, half an hour before that hour [inferred from EV-0042].
- A missed day brings two pushes, the reminder and the streak saver. For an evening learner they are an hour apart [inferred from EV-0042].
- A user who goes silent gets six more reminders and the stop notice, and then nothing that the rules know of [inferred from EV-0020, EV-0004, EV-0033].

## 3. What is sent

The catalog (`catalog/notifications.yaml`) has 20 types. None has been received by us. What follows the stop is laid out by days in `flows/decision-logic.md` section 3.1.

| Type | Surface | What is known | Label |
|---|---|---|---|
| Practice reminder | push, email | 23.5 hours after the last practice, or at the reminder time with smart scheduling off | published: EV-0042, EV-0022 |
| Streak saver | push | 22:00, if the streak is not extended that day | published: EV-0042 |
| Stop notice | push | The last reminder after 5 or 7 silent days | published: EV-0020, EV-0004 |
| Streak Freeze Used, Early Bird Reward, Night Owl Reward | push (iOS settings rows) | The names only | published: EV-0022 |
| Streak widget | home screen | Shows the streak, more urgent toward midnight | published: EV-0010 |
| App-icon badge | badge | A red dot; +6% daily active users when added | published: EV-0043 |
| Web push | browser | Whatever title and body the payload carries, and a fixed practice line without one; all share one tag | confirmed: EV-0034 |
| Streak nudge on the web | in the page | Three titles and three tips about tomorrow; when it is shown is inferred | confirmed: EV-0049 for the copy |
| Weekly progress, product updates, new follower, friend activity, promotions, research, schools | email | Known as settings switches, all on for the one new user we created. The weekly progress email keeps going in the first weeks after a lapse | confirmed: EV-0049, EV-0047; published: EV-0050 |
| Welcome email, Year in Review, prompt to bring a lapsed friend back | email, in the app | Known from an inbox archive and from Duolingo's own statements | published: EV-0052, EV-0058, EV-0050 |

Types that public sources name without a surface, such as leaderboard standings, friends' milestones and Friend Streak nudges, are not in the catalog yet [published: EV-0001, EV-0012].

## 4. When the user is asked

The catalog (`catalog/asks.yaml`) has 11 asks: six on iOS from public sources, five on the web from our own passes.

**The web, as served to a new visitor on 2026-11-30** [observed: EV-0039, EV-0040]:
1. Course choice. A trial user is created on the server here, before any form.
2. How did you hear about Duolingo, why are you learning, how much do you know.
3. A course overview that promises "Smart reminders".
4. The daily goal: 5, 10, 15 or 20 minutes.
5. **The primer:** "I'll remind you to practice so it becomes a habit!" over an imitation of the browser's permission dialog, with an arrow at ALLOW.
6. The choice of a starting point, and then the first lesson. The walk stopped before it.

**iOS, from Duolingo's own walkthrough and one third-party capture** [published: EV-0022, EV-0023]: the motivation question, a goal commitment, the same primer sentence above a mock of the iOS dialog, a widget promotion right after, and a 7-day streak goal after the first lesson. No public source shows the real system dialog or a refusal.

**What the web primer's controls do** [confirmed: EV-0041; observed: EV-0040]:

| Control | Effect |
|---|---|
| ALLOW | Requests the browser's real dialog |
| CONTINUE, the main button | Requests the browser's real dialog |
| BLOCK | Moves on. The browser's permission stays undecided. This path was exercised. |
| X | Moves on in the same way |

Email is not asked for in the part of onboarding we walked. The switches are on before an account exists [confirmed: EV-0047; observed: EV-0039].

## 5. Who decides

| Decision | Where | Label |
|---|---|---|
| Which reminder template, 2020 | A server-side service | published: EV-0003 |
| What a web push says | The server; the service worker shows the payload | confirmed: EV-0034 |
| The default reminder time and mode | The server sets them on the new user | confirmed: EV-0047 |
| Whether the web asks for permission | The client: one call site in the loaded scripts, reached from the primer | confirmed: EV-0036, EV-0041 |
| Which home message a web user sees | The client proposes candidates, and the server takes part in the choice | confirmed: EV-0036 |
| Anything on Android | Unknown until the app is read (Q-032, Q-033) | open |

The fuller model is `flows/decision-logic.md`.

## 6. Why it is built this way

`psychology.md` takes thirteen levers one by one. Reasons are marked `published` only where Duolingo states them. The five that carry most of the design:

- **A cue at the user's own time.** Stated: yesterday's practice time is the best predictor of today's, and the aim is a habit "like brushing your teeth" [published: EV-0042, EV-0043].
- **Loss, once there is something to lose.** Stated: "once you get to seven days, loss aversion kicks in" [published: EV-0042]. Before that the product works with goals and next steps [inferred from EV-0042, EV-0014, EV-0049].
- **Habit framing for the ask.** Stated: copy about habit beat copy about streak danger by 5% of opt-ins, and a line about learning success beat "Duolingo needs to send you notifications" by 8% among German learners [published: EV-0014, EV-0044].
- **A character who can be let down.** Stated: the stop notice "gets people to come back a lot because they feel bad" [published: EV-0020].
- **Restraint.** Stated: "protect the channel" [published: EV-0013].

The less advertised side: defaults that are all on, a main button that accepts, and a second ask that is a candidate from the first load [confirmed: EV-0047, EV-0041, EV-0049].

## 7. What transfers

`playbook.md` has seventeen principles, each with its limits, and four practices it advises against copying without a decision. In build order: give the user an asset; ask after a commitment, on your own screen, in the user's terms; send the cue when the user was free yesterday; one late deadline for those with something to lose; a budget and a stop rule before the volume grows; a voice and a rotating pool of copy; forgiveness; surfaces that do not spend the push budget; measurement against a holdout.

## 8. The evidence, and how far it goes

- **Sources.** 48 publications, 11 pieces of web evidence of our own, one readiness report and one emulator check, in `evidence/index.yaml` on 2026-11-30.
- **Checked twice.** The first 30 publications went through an adversarial verification pass (`prior-art.md`). The four added for the psychology analysis were checked by the chief against the saved texts only.
- **Audited so far.** The web notes and the ask catalog went through the P2 audit on 2026-11-30, with three skeptics per claim. At least two of them flagged 21 of 47 claims, mostly for scope: one walk written as a rule, "the site" where only the loaded scripts were read, and one miscount. The corrections are applied. The psychology file, the playbook and this report have not been audited.
- **One weak link.** The 23.5 hours has two independent sources. The 22:00 has one, a podcast read in a third-party transcript and not checked against the audio [published: EV-0042].
- **Age.** The bandit and the dataset are from 2020. The app ships about weekly [published: EV-0009].
- **One walk, one variant.** The web onboarding was walked once. Twenty-one experiments were assigned to that visitor [observed: EV-0039].

## 9. Unknowns

| # | Unknown | Question | What would resolve it |
|---|---|---|---|
| 1 | Everything in the Android app: channels, payloads, local scheduling, the permission flow, the copy pool | Q-030 to Q-037 | The static sweep of the verified APK (EV-0062) |
| 2 | The Android asks as shown, the push-token registration, one push end to end | Q-040 to Q-043 | Runs on the emulator, where the app is installed (EV-0063) |
| 3 | What the client fires by itself, offline, over a month | Q-050 | The clock run |
| 4 | The timing of what follows the stop beyond "weekly" and "every few weeks", and what restarts the push reminders | Q-051 | The app's payload types, real sends |
| 5 | Emails to a user who practices, the hour they arrive, and anything after day 20 | Q-055 | A test inbox |
| 6 | The real count, hours and copy of delivered pushes | Q-055 | A subscribed browser or a test install, online |
| 7 | Whether the stop comes after 5 days or 7 | Q-051 | The app, or real sends |
| 8 | What smart scheduling does in detail | Q-033, Q-035 | The app's code and strings |
| 9 | Whether the streak saver goes to every streak, and whether a freeze suppresses it | Q-033 | The app, the clock run |
| 10 | On the web: the browser's real dialog and what follows a grant, the home message's text, which types are sent as web push | Q-055 | A second walk that allows, and a subscribed browser |
| 11 | Anything first-hand about iOS | Q-060, Q-061 | Out of scope: no device, no decryption |
| 12 | Whether the 2020 bandit still chooses the copy | Q-032, Q-035 | Whether the payload carries finished text |
| 13 | A total cap per day | Q-055 | Counting real sends |

## 10. Deliverables

| # | Deliverable | State on 2026-11-30 |
|---|---|---|
| D1 | Notification catalog | 20 types: 8 confirmed from the web, 12 published. No Android entry is first-hand. |
| D2 | Ask catalog | 11 asks: web first-hand, iOS published, Android missing |
| D3 | Lifecycle flow model | Generated from the rules; four states still fire nothing |
| D4 | Decision logic | Version 0 |
| D5 | Platform notes | Web and iOS written; Android and traffic are stubs |
| D6 | Simulated record | Eight transcripts; no clock run yet |
| D7 | Psychology | Version 0 |
| D8 | Playbook | Version 0 |
| D9 | This report | Version 0 |
| D10 | Simulator | Tested; the replay test waits for the clock run |
