# Plan: phases, time boxes, exit criteria

## Shape of the work

The plan runs **two passes**:
- **Pass 1 (breadth):** take every phase to "v0". After this pass, every deliverable (D1–D9) exists in rough form, even if it is thin.
- **Pass 2 (depth):** spend the remaining budget where the gaps matter most.

This ordering is the main defense against rabbit holes. A complete rough picture beats a perfect picture of one corner.

Phases run **partly in parallel**. P5 (longitudinal) takes real calendar days, so it **starts as early as possible** (end of P0) and runs in the background while everything else proceeds.

```
P0 env ──┬─ P1 prior art ── P2 web ──┐
         ├─ P3 android static ── P4 android dynamic ──┤
         └─ P5 longitudinal (14+ days, background) ───┼─ P7 synthesis ── P8 audit ── DONE
            P6 iOS black-box (whenever a device is free) ┘
```

The question registry `findings/questions.yaml` is the work queue. Every phase below names its questions. **Budgets are counted in slices.** One slice is one focused unit of about 30–60 minutes, or at most 3 agent runs, and it ends in a commit.

---

### P0: Environment and access (budget: 3–4 slices)
**Questions:** Q-001…Q-005
1. Run `make doctor`, then `make bootstrap`. The bootstrap asks before each install.
2. Install and register rea (`docs/02-rea-playbook.md` §1), then restart. Check with `rea doctor`.
3. Create AVDs with `scripts/emulator.sh create`:
   - `duo-play`: Google Play image. Used to acquire the app and to watch realistic, unrooted behavior.
   - `duo-root`: Google APIs image. Rootable, has GMS, and is used for CA install, Frida and clock tests.
4. **Hand-back to Eli** (`STATUS.md` → "Waiting on Eli"):
   - install Duolingo from the Play Store on `duo-play`
   - log in on a test account he owns
   - log in on web in the CDP Chrome profile
   - start the P5 protocol on his own phone
5. Pull the split APKs with `pull_adb_package`, then record the version and hashes as evidence.
6. Verify the notification poller and parser against a real dump (Q-004).
7. Try the HTTPS interception setup (Q-005). If there is pinning, follow ADR 0002. Don't fight it.

**Exit:** rea is ready for APK, adb and browser work; the APK is pulled and registered; the emulator receives at least one Duolingo notification, or a blocker is recorded; P5 has started.

### P1: Prior art / OSINT (budget: 3 slices; run it first, it's cheap)
**Questions:** Q-010…Q-012. Seeds are in `docs/06-prior-art-seeds.md`.
- Use the `prior-art-sweep` workflow, or 3 `osint-researcher` agents in parallel.
- Output: `findings/prior-art.md`, which holds the claims with sources plus a list of **hypotheses H-xx**. Each hypothesis says which phase will confirm it and how.
- Register each source as `publication` evidence.

**Exit:** every seed source has been checked, the hypotheses are listed, and the verified claims are entered in the catalogs as `published`.

### P2: Web (budget: 6 slices)
**Questions:** Q-020…Q-023
1. Start CDP Chrome with `scripts/chrome-cdp.sh`. Eli is already logged in.
2. Run `analyze_web_bundle` (endpoints, routes, source maps) and `inspect_web_page` passively over 60 s on the home page and the settings → notifications page.
3. While someone toggles each setting, capture `observe_web_session` and save a HAR. Run `nrea sanitize-har`, then `inspect_web_network_capture` → the api-surface view.
4. Static search for `Notification.requestPermission`, the push subscription and the service worker. Save the SW script and analyze it.
5. Find in-app web nudges with `trace_application_feature` on the reminder, streak and notification strings.

**Exit:** the web sections of D1, D2 and D5 are v0; the endpoints and fields for notification settings are documented; the Web Push question is answered yes or no, with evidence.

### P3: Android static (budget: 9 slices)
**Questions:** Q-030…Q-037. Run the `apk-topic-sweep` workflow first (manifest, channels, FCM, local scheduling, permission flow, copy, flags, telemetry). Then go deeper by hand where the sweep was thin.

**Exit:** the Android parts of D1, D2 and D5 are v0: the channel list, the payload-key schema, the list of local schedulers, the permission ask flow, and the copy templates.

### P4: Android dynamic (budget: 8 slices)
**Questions:** Q-040…Q-043
1. Run the fresh-install onboarding on Android 13+, with screen captures at every ask. Do it twice, once accepting everything and once declining everything.
2. Capture traffic for device registration (the push token upload) and for settings changes.
3. Clock experiments on `duo-root` to make local schedules fire.
4. Capture one received push from end to end (logcat or a Frida observe-hook, then the render, then the tap and its deep link).

**Exit:** D2 for Android is `observed` or `confirmed`; local versus server-sent is settled for each notification type we know of.

### P5: Longitudinal (budget: 9 slices of *analysis*; at least 14 days of calendar time)
**Questions:** Q-050…Q-052. The protocol is in `findings/longitudinal/README.md`.
- It runs on Eli's real phone plus email, because the Mac sleeps and an emulator is a poor stand-in for a real device over many days.
- Eli logs into the diary. Every 2–3 days, a short slice ingests the diary, screenshots and emails, then registers the evidence.

**Exit:** 14 or more days are recorded across the behavior script (active, skip day, multi-day lapse); the cadence, timing and escalation analysis is written.

### P6: iOS black-box (budget: 3 slices)
**Questions:** Q-060, Q-061
- Use App Store metadata and privacy labels.
- Observe the onboarding ask flow on an iPhone, if Eli has one, with screen recordings he provides.
- Compare against Android.
- Do not decrypt and do not jailbreak.

**Exit:** the iOS section of D5, and the iOS asks in D2 marked `observed`, or explicitly not available.

### P7: Synthesis (budget: 9 slices; this is where the main Fable session does its hardest thinking)
**Questions:** Q-070…Q-073
- Write D3 and D4 first. Then D7, D8 and D9.
- Every statement must cite catalog ids or evidence ids.
- Each unknown either becomes a question or goes into the unknowns list.

**Exit:** D3, D4, D7, D8 and D9 v1.

### P8: Audit (budget: 2 slices)
**Questions:** Q-080
- Run the `claim-audit` workflow over D1–D9. Fix or downgrade every claim that gets refuted.
- Run a final `make check` and update `REPORT.md`.

**Exit:** the Definition of Done in `docs/00-mission.md` is met.

---

## Kill and park rules (apply them without asking)

| Situation | Action |
|---|---|
| A question hits its slice budget | Write down the best answer and its confidence → status `answered`. Otherwise set it to `parked` with `parked_reason`. Move on. |
| A tool fails twice in the same way | Stop and switch to the fallback listed in `docs/02-rea-playbook.md`. Log it in STATUS → Blockers. Spend no more than 20 minutes debugging tooling for each blocker. |
| Certificate pinning, or something else blocks traffic capture | Don't bypass it by default (ADR 0002). Get the payloads from Frida observe-hooks or logcat on `duo-root`, or from the client code. |
| Obfuscation hides a path | Anchor on framework calls, strings, resource ids and JSON keys. If 2 slices pass with no anchor, park it and mark the claim `inferred`. |
| Server-side logic | Never probe servers beyond normal app use. Model the logic from observations. |
| "Interesting but off-mission" (gamification, ads, lesson engine) | Write one line in `findings/questions.yaml` with status `dropped`, then continue. |
| Something needs a human (login, phone, purchase, a decision) | Add it to STATUS → "Waiting on Eli" and switch to another track. Never block. |
