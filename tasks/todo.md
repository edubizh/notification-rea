# Current slice

- [ ] (no slice in progress)

Last finished (2026-12-01): Q-056 slice 1 of 3, in `9a255f0`. The simulator replays the Android rules from the code: the primer and dialog, the phone's own reminder and its 6-day stop, the one-hour and 23:50 copies, the streak alarm and its offer, the icon at 12:00, 18:00 and 21:00, the re-asks by arm, and the vibrating channel. Property tests with Hypothesis came first.

Review:
- Test first throughout. The property tests failed until the rules existed, and the engine tests failed until each feature existed. Two of my own test bugs were caught on the way: one unpacked the install event, and one assumed that only iOS has onboarding asks.
- Two bugs planted in a scratch copy of the rules were both caught by the properties. That shows the properties are not true for want of events.
- The old transcripts changed only where a new rule applies: the Android primer and dialog on day 0, and the icon on days with a late lesson. iOS and web are unchanged.
- The guard caught the lifecycle diagram at 48 lines. The diagram now keeps one note line per state, at 26 lines, and a test holds it there.
- Deferred: the free streak freeze needs streak freezes in the model first, so it became Q-057.
- One slip: I appended tests with a shell heredoc, against the existing lesson. Every other change went through Edit or Write.

Next up is in `STATUS.md` → Handoff: `/kickoff Q-056` for slice 2, the matrix.
