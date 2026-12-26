# Current slice

**Q-086** (P5, a could, slice 1 of 1): what the simulator takes from the web test account's week
by mail, and what the inbox and the three web profiles received after their seventh day.
The sixty-first session, started at 22:06 EST on 2026-12-25 with `/kickoff Q-086`; no device.

Deliverable: `findings/sim/README.md` (with `findings/sim/rules.yaml`, a new observed file, the
regenerated transcripts, matrix and lifecycle model).

## Step 0 (done at the kickoff)

- [x] No restart since 12-17; the web watch up on AC power, three profiles connected, no push
      logged; the inbox pulled at 22:07 EST, nothing new, seven saved, the service holds two.
- [x] Both device reads are outside their windows (Q-090 from 20:00 EST on 12-26, Q-089 from 05:00
      EST on 12-28). 3.3 GiB free; no boot in this slice.
- [x] One process that is not the project's: `night.sh` under `caffeinate`, in another session's
      scratchpad. Left alone.

## Steps

- [ ] 1. The record of the reads (the watch's first day, the pulls since EV-0313, the Mac's state
      at each expected second from `pmset -g log`) written by the chief, then checked and
      registered by one `claim-auditor`; the same checker re-reads the saved copies of the 2026
      public archive for the dates of its mails (its one day without a nudge is a Saturday).
- [ ] 2. Tests first, seen to fail: the account's seven mails as `findings/sim/observed/` data and
      a replay test that sets each beside the rules (matched, a named disagreement, not seen, not
      known); a condition `weekday_not` in the engine.
- [ ] 3. The rules: the reminder mail on the reminder's own two paths (hours after the last
      session with smart scheduling on, the reminder time with it off), not on the weekly mail's
      weekday; the stop mail the same; the weekly mail on Saturday, from the sixth day, at the one
      mail's clock time. Each value's note says what one account shows and what stays a stand-in.
- [ ] 4. Regenerate the transcripts, the matrix and the lifecycle model; fix the tests that pin
      the old days; `make check` green; a checkpoint commit.
- [ ] 5. The carry: one mapper agent lists every sentence in `findings/` that states the old
      email values or a number that moved; rulings; one or two appliers on disjoint files; the
      chief writes `findings/sim/README.md`, the rule notes and the answer, and reads the logs.
- [ ] 6. `/handoff`: `make check`, STATUS, the answer of Q-086 and the dated correction in
      Q-084's, lessons, commit, push, the note with the next command.

Agents: one `claim-auditor` (step 1), one mapper and up to two appliers (step 5), all Opus.

## Done when

The replay test holds the rules against the account's seven mails with every disagreement
named; the generated files are regenerated and `make check` is green; the simulator's notes say
which email value is observed on one account and which is a stand-in; Q-086 is answered with the
reads' evidence registered. Not in this slice: an audit of what it writes (the P8 gate), and the
pull of Saturday 2026-12-26, which is a step 0 item of the next kickoffs (by 2026-12-31).
