# Current slice

(no slice in progress)

Next, on the device, **by 2026-12-14** and plugged in: the 15-minute read of the yes install's queue (`/kickoff Q-059`), with one field of its stored arms read offline first (Q-081, item 6). With no device: `/kickoff Q-081` (what the audits of P6, P7 and P8 left to apply; its text in `findings/questions.yaml` is the list).

## Review of the last slice (thirty-sixth session, 2026-12-12 from 16:50; the P6 gate)

- **Asked for:** `/phase-gate P6`.
- **Result: PASSED-WITH-GAPS.** The exit ("the iOS section of D5, and the iOS asks in D2 marked `published`, or explicitly not available") is met: the notes are version 1, five of the six iOS asks are `published` and the system's dialog is `inferred`, and what no source shows is written as not known.
- **Landed, one commit:**
  - [x] The exit criteria, `make status`, the lessons and STATUS read; both questions answered (no `must` in P6).
  - [x] The iOS notes read through by the chief, for the first time.
  - [x] Two `claim-audit` runs by `scriptPath`, side by side, the notes taken twice with a `focus` each: 75 claims, three votes on every one, 50 upheld, 17 to fix, 8 to review.
  - [x] One `claim-auditor` on the answers of Q-060 and Q-061 (45 statements, 26 upheld) and on the iOS statements in nine other files (75, 38 upheld).
  - [x] One `osint-researcher` on three statements about iOS itself, against Apple's pages: none carried in full; EV-0255 and EV-0256 registered.
  - [x] Results saved under `workspace/audit/s36/`; every FIX and REVIEW read with its reasons, and the optional fixes on upheld claims.
  - [x] Applied or narrowed, all of it: the notes (the permission section, the two answers, the comparison with Android, the unknowns), the six iOS asks rewritten from the notes with the catalog's header, what four web and Android entries say of iOS, both answers in `findings/questions.yaml`, the report's lines on iOS (eight places), D3's generator (three passages, regenerated); 23 lines in five other files by an Opus agent, its log read, and five more there by the chief.
  - [x] EV-0023 amended (the button inference, and the chapter with no warm-up screen).
  - [x] Q-081 extended by its item 7; the gate's row, the handoff and the session log in STATUS; four lessons.
  - [x] `make check` green on the finished tree.
- **Found on the way:** the ask catalog had not followed the notes' rewrite of 2026-12-09; one recording stood in the report as two; the recording has no screen of the app's own before the tracking prompt; Apple's guidelines for a screen before a permission alert (one button, titled like Continue, that opens the alert) describe the 2024 primer's one button, in guidance that does not name notifications; two evidence entries of the 2024 talk disagree on whether it says the campaign service is not the reminder pipeline.
- **Checked by the chief:** the capture's alt texts for screens 7 to 16, 22, 23, 30 to 32, 53 to 60, 66 to 69, 77 and 138 to 141 in the saved page; Apple's quoted sentences in the researcher's notes; the registry entries EV-0003, EV-0009, EV-0010, EV-0022, EV-0023, EV-0034, EV-0040, EV-0112, EV-0116, EV-0164, EV-0165, EV-0167, EV-0170, EV-0171, EV-0172, EV-0179, EV-0185 to EV-0189, EV-0194, EV-0224, EV-0229, EV-0255 and EV-0256; the applier's 23 new sentences.
- **Not done, and where it goes:** no catalog entry for the Live Activity, the talk's entries not reconciled, two artifacts not completed, the Android side of the comparison not in the report (Q-081, item 7); the gate's own corrections are not audited; Q-059's read (on battery).
- **Slips:** the first draft of the catalog's streak-goal note said "no source shows an iOS streak saver" one clause after citing the settings row of that name; a count of "five marks" for one sender went into the gate's row before it was counted (several); an entry was cited for a kind id from a grep line before its summary was read (it held).
