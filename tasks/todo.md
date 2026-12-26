# Current slice

**Q-094, slice 1 of 1: the `nrea sanitize-har` fix** (the sixty-third session, kicked off at
01:30 EST on 2026-12-26; AC power, lid open; no device; one Opus checker). Deliverable:
`src/nrea/sanitize.py` with `tests/test_sanitize.py`. Next slice 2 of the board; both device
reads are outside their windows (Q-090 from 20:00 EST on 12-26, Q-089 from 05:00 EST on 12-28).

- [x] Step 0 at 01:30 EST: the web watch up on AC power, three profiles connected, the three
      event listings byte for byte those of the read of 23:03 on 12-25 (frozen in
      `workspace/web/q084/read-20261226-0131/`); the check-in next due at 23:05 on 12-26; the
      inbox pulled at 06:31:03 UTC, nothing new, seven saved; no reboot since 12-17.
- [x] Q-094 registered, `in_progress`, one slice of one.
- [x] The three faults reproduced on the walk's capture, counts only
      (`workspace/audit/tools/chief-harcheck.py`; `workspace/traffic/q094/harcheck-walk3-before.txt`).
- [x] Tests first, seen to fail: four in `tests/test_sanitize.py`.
- [x] The fix in `src/nrea/sanitize.py`; the tests, ruff and mypy pass.
- [x] Both raw captures of 12-25 sanitized again into new files under `workspace/traffic/q094/`
      (the old files stay: entries name them) and held against their raw files.
- [ ] One checker (traffic analyst, Opus): rea loads the new file as written; its own counts;
      one evidence entry.
- [ ] `docs/03-environment.md` and the board brought along; Q-094 answered; `make check`;
      `/handoff`.

Done when: the four tests pass, rea loads the walk's capture as the tool wrote it, neither
private value is in the new files, Q-094 is answered with its entry, and the commit is pushed.

## Next

`/kickoff`. Step 0 as before. The device reads by their windows: `duo-root2` (Q-090) from 20:00
EST on 2026-12-26, by 12-29; `duo-root` (Q-089) from 05:00 EST on 2026-12-28 to 2027-01-03.
