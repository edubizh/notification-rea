# Plan: phases, time boxes, exit criteria

## Shape of the work

The plan runs **two passes**:
- **Pass 1 (breadth):** take every phase to "v0". After this pass, every deliverable (D1–D9) exists in rough form, even if it is thin.
- **Pass 2 (depth):** spend the remaining budget where the gaps matter most.

This ordering is the main defense against rabbit holes. A complete rough picture beats a perfect picture of one corner.

Phases run **partly in parallel**. Nothing waits on Eli or on calendar time (ADR 0004). P5 is a simulation track that replaces the 14-day phone diary of the original plan. It starts as soon as the emulator is up, and it consumes what P1–P4 find.

```
P0 env ──┬─ P1 prior art ── P2 web ──────────────────────┐
         ├─ P3 android static ── P4 android dynamic ─────┤
         ├─ P5 simulation (clock runs, rules, simulator) ┼─ P7 synthesis ── P8 audit ── DONE
         └─ P6 iOS from public sources ──────────────────┘
```

The question registry `findings/questions.yaml` is the work queue. Every phase below names its questions. **Budgets are counted in slices.** One slice is one focused unit of about 30–60 minutes, or at most 3 agent runs, and it ends in a commit.

---

### P0: Environment and access (budget: 3–4 slices)
**Questions:** Q-001…Q-005
1. Run `make doctor`, then install the toolchain. Eli approves each install prompt. That is the only thing he is asked for.
2. Install and register rea (`docs/02-rea-playbook.md` §1). Check with `rea doctor`. The MCP tools load when Claude Code next starts. Until then, use the rea CLI.
3. Create the AVDs with `scripts/emulator.sh create`:
   - `duo-root`: Google APIs image. Rootable, has GMS, and is used for the CA install, Frida and the clock runs.
   - `duo-play`: Google Play image. Unrooted, real clock, online. Used for realistic onboarding and for harvesting real sends. Create it only when a question needs it, because disk is tight.
4. Get the app. How the APK is obtained is Eli's decision (ADR 0004), and the chief does not download it from a mirror. Whatever the source, check its signing certificate against the fingerprint Duolingo publishes in `assetlinks.json`, install it, and record the version and hashes as evidence (Q-002). This was done on 2026-12-01 for 6.106.7 (EV-0062).
5. Run the app logged out first. Create a project test account only where the app requires one. Its details stay in `workspace/accounts/`.
6. Verify the notification poller and parser against a real dump (Q-004).
7. Try the HTTPS interception setup (Q-005). If there is pinning, the ADR 0002 default applies. Don't fight it.

**Exit:** rea is ready for APK, adb and browser work; the APK is verified and registered; the emulator receives at least one Duolingo notification, or a blocker is recorded.

### P1: Prior art / OSINT (budget: 3 slices; run it first, it's cheap)
**Questions:** Q-010…Q-012. Seeds are in `docs/06-prior-art-seeds.md`.
- Use the `prior-art-sweep` workflow, or 3 `osint-researcher` agents in parallel.
- Output: `findings/prior-art.md`, which holds the claims with sources plus a list of **hypotheses H-xx**. Each hypothesis says which phase will confirm it and how.
- Register each source as `publication` evidence.

**Exit:** every seed source has been checked, the hypotheses are listed, and the verified claims are entered in the catalogs as `published`.

### P2: Web (budget: 6 slices)
**Questions:** Q-020…Q-023
1. Start CDP Chrome with `scripts/chrome-cdp.sh`. Work logged out first, then on a project test account (ADR 0004).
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
1. Run the fresh-install onboarding on Android 13+, with screen captures at every ask. Do it twice, once accepting everything and once declining everything. Stay logged out as far as the app allows.
2. Capture traffic for device registration (the push token upload) and for settings changes.
3. Pilot the clock-run method on `duo-root` (Q-042): offline, from a snapshot, with a clock advance for wall-clock alarms and a forced run for WorkManager jobs. The full timeline is P5.
4. Capture one received push from end to end (logcat or a Frida observe-hook, then the render, then the tap and its deep link).
5. Hand the app one payload of each push kind, written by us, offline and from a snapshot (Q-046, ADR 0005), and record what the phone does with it.

**Exit:** D2 for Android is `observed` or `confirmed`; local versus server-sent is settled for each notification type we know of.

### P5: Simulation (budget: 16 slices; no calendar wait)
**Questions:** Q-050…Q-055. The protocol is in `findings/longitudinal/README.md`. The decision is ADR 0004.

This phase replaces the 14-day phone diary. It has three parts:
1. **Clock runs (Q-050; the pilot is Q-042).** On `duo-root`, offline and from a snapshot, fast-forward the clock day by day through active days, a skipped day and a multi-day lapse. Capture every notification, alarm and job. Whatever fires offline is client-scheduled.
2. **Server reconstruction (Q-051, Q-052, Q-053).** Rebuild what the servers would send over the same days from the app code, the copy in resources, the payload types, published sources (including any data released with the KDD 2020 paper) and web traffic. Label it `inferred`. Real sends that reach the test installs during the project are harvested as calibration (Q-055). Nothing waits for them.
3. **The simulator (Q-054; deliverable D10).** `src/nrea/sim`, with tests. It replays the rules in `findings/sim/rules.yaml` over synthetic user timelines (onboarding, active, at risk, lapsed, churned, back) and prints a day-by-day transcript of every notification and ask, with a confidence label and evidence ids on each event. Build the skeleton early, then add rules as P1–P4 produce them.

**Exit:** the clock run covers the whole timeline; every rule in `findings/sim/rules.yaml` cites evidence and passes `nrea validate`; the simulator reproduces the clock-run observations; transcripts exist for the scenarios new user, active, at-risk, lapsed and returning; the timing and escalation analysis is written.

### P6: iOS from public sources (budget: 3 slices)
**Questions:** Q-060, Q-061
- Use App Store metadata and privacy labels.
- Use published teardowns and screen recordings of the iOS onboarding and permission flow. Each one is `publication` evidence.
- Compare against Android.
- Do not decrypt and do not jailbreak. This project has no first-hand iOS observation. Say so in the unknowns.

**Exit:** the iOS section of D5, and the iOS asks in D2 marked `published`, or explicitly not available.

### P7: Synthesis (budget: 9 slices; this is where the main Fable session does its hardest thinking)
**Questions:** Q-070…Q-073
- Write D4 first, in a form the simulator can run (`findings/sim/rules.yaml`). Generate D3's diagrams and D6's transcripts from those rules. Then write D7, D8 and D9.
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
| Something seems to need Eli | It almost never does (ADR 0004). Logins use the project's own test accounts, and decisions are the chief's. Only an install prompt goes to Eli. If a step would need a purchase, a real phone or Eli's identity, don't do it: record the gap as an unknown and move on. |
