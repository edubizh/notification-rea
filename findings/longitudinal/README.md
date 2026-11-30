# Longitudinal observation protocol (D6)

Questions: Q-050, Q-051, Q-052.

This requires at least 14 calendar days, on Eli's real phone and email. **Start it in P0.**

## Setup (Eli)
1. On his phone, use a Duolingo account he owns, with notifications **allowed**. Leave the reminder settings at their defaults, and record what they are.
2. Turn on email notifications at their defaults.
3. Record the phone OS, OS version, app version and timezone in the header of the diary.

## Behavior script

| Days | Behavior | What it tests |
|---|---|---|
| 1–4 | Practice once a day at a **consistent** time (e.g. 08:00) | Baseline reminders; whether reminders move toward the habitual time (H-01) |
| 5 | Practice at a **different** time (e.g. 21:00) | Sensitivity of send-time |
| 6 | **Skip** | Streak-at-risk sequence and its timing (H-04) |
| 7–8 | Practice again at the habitual time | Recovery and streak-repair messaging |
| 9–14+ | **Stop completely** | Lapse cadence, copy escalation, the stop message (H-03), email (H-07) |

Adjust the script if Eli has a reason to. Record what was actually done.

## Diary (`workspace/longitudinal/diary.csv`, private; sanitized copies are committed as evidence)

Columns:
- `received_at_local` (ISO 8601 with offset)
- `surface` (push, email, in_app or widget)
- `title`
- `body` (replace any personal name with `<name>`)
- `action_taken`
- `last_practice_at_local`
- `streak_len`
- `notes`

Add screenshots to `workspace/longitudinal/shots/` with a timestamp in the file name.

## Ingest (the AI, every 2–3 days, one slice)
- Register the new rows as `manual-diary` and `screenshot` evidence.
- Update the timing analysis.

## Analysis
TBD (Q-050, Q-051, Q-052)
