# Findings

Deliverables are D1–D10. They are defined in `docs/00-mission.md`.

| Path | Deliverable |
|---|---|
| `catalog/notifications.yaml` | D1: every notification type |
| `catalog/asks.yaml` | D2: every permission or preference ask |
| `questions.yaml` | The work queue and rabbit-hole guard (not a deliverable, but the source of truth for progress) |
| `prior-art.md` | P1 output: verified public claims and hypotheses H-xx |
| `flows/lifecycle.md` | D3: lifecycle state machines (Mermaid) |
| `flows/decision-logic.md` | D4: client vs server, selection and timing model |
| `web/`, `android/`, `ios/`, `traffic/` | D5: platform engineering notes |
| `longitudinal/` | D6: the simulated day-by-day record (clock runs, server reconstruction, simulator transcripts) and its analysis |
| `sim/` | D10 data: the rules and scenarios that the simulator in `src/nrea/sim` replays |
| `psychology.md` | D7 |
| `playbook.md` | D8 |
| `REPORT.md` | D9: the final, self-contained report |

Rules:
- Every claim cites EV, N, A or Q ids, as described in `docs/04-evidence-standard.md`.
- Write `TBD (Q-xxx)` rather than guessing.
- Files are created when there is something to put in them. Section headers in the stubs show the expected shape.
