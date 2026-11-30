---
name: phase-gate
description: Checks whether a phase (P0..P8) meets its exit criteria from docs/01-plan.md before moving on. It runs an adversarial audit of that phase's claims. Use it when a phase looks done.
argument-hint: "<phase id, e.g. P3>"
---

# Phase gate: $ARGUMENTS

1. Read the exit criteria for $ARGUMENTS in `docs/01-plan.md`.
2. Run `make status`. Every `must` question in $ARGUMENTS must be `answered` or `parked`, with a reason. List any that are still open.
3. Collect the claims this phase added: the catalog entries and findings sections that cite this phase's questions.
4. Run the `claim-audit` workflow on them, scoped to this phase's files. If there are fewer than 8 claims, use one `claim-auditor` agent instead. Apply the verdicts: downgrade, fix or remove.
5. Rerun `make check`.
6. Write the gate result in `STATUS.md`. It is either PASSED, or PASSED-WITH-GAPS together with the gaps listed as questions. Then commit.

"Gaps" here means anything the phase left unresolved. A gate passes with gaps when the gaps are recorded as questions. Never hold the whole project on one phase being perfect.
