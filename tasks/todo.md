# Current slice

**Slice:** everything that does not need the APK, in parallel. Q-002 (the APK) waits on Eli's choice in `STATUS.md`.
**Agents (Opus, background):** `device-analyst` on the emulator and the parser (Q-003, Q-004); a data analyst on the public KDD dataset (Q-053); `web-analyst` on duolingo.com logged out (Q-020, Q-023).

- [ ] Emulator: boot facts, parser check on a real dump, poller and clock helpers (Q-003, Q-004). If the parser misses a field, fix it test-first with the saved case as fixture.
- [ ] Dataset: send gaps, daily runs, send hours, eligibility (Q-053). Turn what it shows into parameters or rules for the simulator.
- [ ] Web: Web Push yes or no, the service worker, preference field names, flag names (Q-020, Q-023). Enter what is supported into the catalogs and `findings/web/README.md`.
- [ ] iOS v0 from the public sources already registered (Q-060) → `findings/ios/README.md`
- [ ] `/handoff`

**Done when:** each agent's result is reviewed, registered and reflected in the findings, `make check` is green, and the slice is committed.
