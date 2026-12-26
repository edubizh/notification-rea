# Current slice

**Q-091 with Q-092: who posts each Android push kind first, and the calendar promotion** (the
sixtieth session, started at 20:34 EST on 2026-12-25 with `/kickoff Q-091`; no device; both are
gaps of the P4 gate, one slice each, so this slice answers both or parks what is left).

- Deliverables: `findings/catalog/notifications.yaml` (Q-091), `findings/catalog/asks.yaml`
  (Q-092), with the Android notes carrying the reads.
- Agents: three finders (`apk-analyst`, Opus) side by side on disjoint code, then one checker
  each (`claim-auditor`, Opus) that reads every fact again in smali and registers what survives
  (the lesson of 2026-12-09: the skeptic registers, not the finder). Six agents, no workflow: the
  saved sweep has the finder register, which the lesson overrules.
  - **posters** (Q-091 parts 1, 4, 5): every notification post in the code (all overloads of
    `notify`, `startForeground`) with its entry point; every reference to each of the 66 type
    constants outside the enum; the re-send set's count; the "Remind me later" worker; the
    continuous-resurrection worker.
  - **in-app** (Q-091 parts 3, 5): `friends_resurrection` in the feed and the kudos drawer; the
    home message for a used freeze and its flag; the session-end step for early bird and night owl.
  - **calendar** (Q-092): the lesson-end calendar steps, their copy, their gate, the permission
    request, the second caller.

## Steps

- [x] Step 0 at 20:34 EST: no restart since 12-17; the web watch up on AC power, three profiles
      connected; the inbox pulled, nothing new, seven saved; both device reads outside their
      windows (Q-090 from 20:00 EST on 12-26, Q-089 from 05:00 EST on 12-28); 6.4 GiB free.
- [ ] The smali tree rebuilt into `workspace/android/6.106.7-2508/smali-20261225` (apktool, raw
      resources), the disk read after it.
- [ ] Three finders, each writing its file under `workspace/android/6.106.7-2508/q091/` first.
- [ ] Three checkers register what survived; the chief reads each entry it will cite.
- [ ] Q-091: a delivery value and a label for the three types still unknown on Android; grouped
      entries for the kinds without a type; the count of the re-send set; a line for each Android
      item the checker listed without a type.
- [ ] Q-092: A-ANDROID-CALENDAR-PROMO rewritten from the registered read, with its label.
- [ ] The Android notes, the report's unknowns and D3's generator where a changed line is copied;
      `uv run nrea sim lifecycle --write` if the catalog's ids changed what it prints.
- [ ] `make check` green; both answers in `findings/questions.yaml`; `/handoff`.

**Done when** every one of the 65 kinds has a catalog type with a delivery value and a label, or
a line that says why not; the three unknown types and the calendar ask carry what the registered
reads support and no more; and both questions are answered or parked with a reason.

## Not in this slice

- An audit of what this slice writes: that is the P8 gate.
- Q-086, Q-089, Q-090.
