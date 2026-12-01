# ADR 0004: The chief completes the project; simulation replaces the phone diary

- Status: accepted (2026-11-30). Decided by Eli. It overrides anything in the docs that says otherwise.

## Context
The original plan needed Eli for several things: a 14-day notification diary on his own phone, a Google Play sign-in, Duolingo logins on the emulator and in Chrome, iPhone recordings, and the pinning decision. Eli has decided that the chief engineer completes the whole project, and that nothing waits on him or on calendar time.

## Decision (Eli)
1. **Simulation replaces the diary.** P5 becomes a simulation track:
   - clock runs on `duo-root` (active days, a skipped day, a multi-day lapse) that capture every notification and alarm that fires
   - a reconstruction of what the servers would send over time, labeled `inferred`
   - a tested simulator in `src/nrea/sim` that replays the reconstructed rules over a synthetic user's timeline and prints a day-by-day transcript, with a confidence label and evidence ids on every event. It is a deliverable (D10), and it produces D3 and D6.
2. **Accounts.** Run onboarding logged out where possible. If an account is needed, the chief creates dedicated test accounts. Their details live only in `workspace/` and are never committed. Eli is never asked to log in.
3. **The only thing Eli may be asked for is an install permission prompt.**

## How the chief applies it
These follow from the decision. They are the chief's choices, and Eli can overrule any of them.

- **Getting the app without a Google sign-in.** The Play Store needs a Google account, so the APK comes from a public mirror instead. It is used only if its signing certificate matches a fingerprint that Duolingo itself publishes (`assetlinks.json` on duolingo.com). The version, the hashes and the certificate check are registered as evidence. The APK is never committed.
  - **Withdrawn on 2026-11-30.** The harness's safety check refused the mirror download as unauthorized access. The chief does not work around such a refusal, so this route is off unless Eli chooses it. How the APK is obtained is back with Eli (`STATUS.md` → Waiting on Eli). Whatever the source, the certificate check stays.
  - **Decided on 2026-12-01.** Eli downloaded the Play split set of 6.106.7 (2508) from APKMirror himself. Its certificate matches the first fingerprint in `assetlinks.json`, and Android verified its signatures when it installed the set (EV-0062, EV-0063).
- **Test accounts.** They never use Eli's name, email, phone number or credentials. Their details go in `workspace/accounts/` and never appear in findings, evidence, commit messages or chat. The app and the site are driven through their own UI at human pace. As before, there are no direct API calls and no replay.
- **An advanced clock never talks to Duolingo.** Clock runs happen with the emulator's network off, from a saved snapshot, and the snapshot is restored before the network comes back. So no clock-shifted activity reaches Duolingo's servers and no streak is faked. A side benefit: whatever fires offline is client-scheduled by definition.
- **Real sends are harvested, never awaited.** Pushes and emails that reach the test installs during the project's own calendar time are captured with the real clock (Q-055). They calibrate the simulator. Nothing depends on them.
- **iOS comes from public sources only** (App Store metadata, published teardowns and recordings). First-hand iOS observation is listed as an unknown.
- **ADR 0002 stays at its default** (no pinning bypass). The chief does not ask Eli to revisit it.
- **The Mac.** The chief checks power and lid state itself before a long unattended run. If the Mac is not plugged in with the lid open, it does not start the run. It says so in one line and takes another track.

## Consequences
- The longitudinal record is a simulation. Client-side behavior can still reach `observed` or `confirmed` through the clock runs. Server-side cadence is `inferred` unless Duolingo published the rule or we saw the send. The report must say this plainly.
- The evidence kind `manual-diary` is removed.
- `docs/00-mission.md` (D6, D10), `docs/01-plan.md` (P0, P5, P6), the P5 questions, `findings/longitudinal/README.md` and `STATUS.md` were rewritten to match.
