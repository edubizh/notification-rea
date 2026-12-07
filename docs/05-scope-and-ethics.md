# Scope and ethics

This is personal research and education. The aim is to understand how a well-known product designs notifications for retention. We observe and analyze the software on our own emulators and browser, using test accounts created for this project (ADR 0004).
- Duolingo's Terms of Service apply.
- rea's own `DISCLAIMER.md` applies. In particular: authorization to inspect a file does not, by itself, authorize interception or interaction with someone else's service.

## In scope

- Static analysis of the app as distributed. This means the publisher-signed APK (its signing certificate checked against the fingerprint Duolingo publishes), and the web bundle as served to our own browser.
- Observing our own app instances: the notifications we receive, the screens we see, and the traffic that our own device sends and receives.
- Observe-only instrumentation, such as Frida hooks that log calls, on our own emulator.
- One exception to observe-only, decided by Eli on 2026-12-06 (ADR 0005): delivering push payloads that we wrote ourselves to our own install on `duo-root`. Only offline, from a snapshot that is restored before the network comes back, and only on the device, never through Firebase or any server. One payload per kind, written from what the code reads. No fuzzing. It shows what the phone does with a payload, never what the server sends.
- Reading public material: papers, blogs, talks, patents, help pages, store listings.
- Changing our own device's clock, permissions and settings. Clock runs are offline (see below).
- Driving the app and the site through their own UI at human pace, logged out or on a project test account.

## Out of scope (hard rules)

- **Never touch other users or their data.** No enumeration, and no requests for other users' profiles beyond what the app does on its own.
- **No load and no automation against Duolingo servers.** Don't replay or fuzz API calls, don't scrape, and don't run scripted loops. Normal app use generates the traffic we study.
- **No bypassing of paywalls, Super/Max features, ads or DRM. No account manipulation.**
- **No faked activity.** An advanced emulator clock never talks to Duolingo. Clock runs happen with the network off, from a saved snapshot, and the snapshot is restored before the network comes back.
- **No bypassing of TLS pinning, root detection or integrity checks** unless Eli has explicitly decided to allow it in ADR 0002. Even then, it is allowed only on our own emulator and only to observe.
- **No iOS decryption or jailbreak.**
- **No redistribution.** Binaries, decompiled code, bulk resources and Duolingo assets never go in this public repo (`docs/04-evidence-standard.md`).
- **Never Eli's credentials, identity or personal accounts.** The chief uses dedicated test accounts. Their details live only in `workspace/accounts/` and never appear in findings, evidence, commits or chat.
- **No outreach.** Never contact Duolingo, its staff or anyone else about this project.

If a step looks like it is drifting toward any of the above, stop. Record the gap as an unknown or a parked question, and continue on another track.
