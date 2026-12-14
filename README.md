# notification-rea

This project reverse engineers **Duolingo's notification system** on web and mobile using [rea](https://github.com/morluto/rea). It then reconstructs the *flow*:
- what gets sent, on which surface, and when
- what triggers it
- when and how users are asked for notification permission and preferences
- how all of this changes as a user stays engaged, lapses or churns

The end product is an evidence-backed model of how Duolingo designs notifications for retention, and what principles carry over to other products.

> Personal research and education. Not affiliated with Duolingo. The repo contains only original analysis:
> - no app binaries
> - no decompiled code dumps
> - no captures
> - no personal data
>
> See [scope and ethics](docs/05-scope-and-ethics.md).

## Deliverables

| | |
|---|---|
| [Notification catalog](findings/catalog/notifications.yaml) | Every notification type: its trigger, timing, conditions, channel, copy, levers and confidence |
| [Ask catalog](findings/catalog/asks.yaml) | Every permission or preference ask: its moment, copy, and what happens on accept, decline or re-ask |
| [Lifecycle flows](findings/flows/) | State machines from onboarding to churn and resurrection |
| [Simulated journey](findings/longitudinal/) | A tested simulator replays the reconstructed rules over a synthetic user's timeline, day by day, with a confidence label and evidence on every event |
| [Platform notes](findings/) | Android, web, iOS and traffic engineering |
| [Psychology](findings/psychology.md) and [playbook](findings/playbook.md) | Why it works, and how to apply it |
| [Report](findings/REPORT.md) | The final write-up |

Progress is tracked in [STATUS.md](STATUS.md) and [findings/questions.yaml](findings/questions.yaml).

## How it works

- **Evidence first.** Every claim cites an entry in the registry under [`evidence/`](evidence/) (`index.yaml` and its closed parts) and carries a confidence label: `confirmed`, `observed`, `published` or `inferred`. Machine checks enforce this: JSON Schemas plus `nrea validate`.
- **A question-driven queue with budgets.** This keeps the investigation from disappearing down rabbit holes ([plan](docs/01-plan.md)).
- **Simulated over time, not waited for.** What the app does on its own is observed on an emulator with the clock fast-forwarded offline. What the servers would send is reconstructed from code, resources and published sources, and labeled `inferred` ([ADR 0004](docs/adr/0004-simulation-and-test-accounts.md)).
- **AI-run.** A Fable-class "chief engineer" session plans and synthesizes. Opus specialist agents and workflows gather and audit the evidence ([orchestration](docs/07-orchestration.md), [CLAUDE.md](CLAUDE.md)).

## Development

```bash
make setup     # uv sync + git hooks
make check     # ruff, mypy --strict, pytest, nrea validate, nrea guard
make status
make doctor    # reverse-engineering toolchain inventory
```

The Python tooling lives in `src/nrea`:
- schema and cross-reference validation
- the public-repo content guard
- the evidence registry CLI
- the HAR sanitizer
- the parser for `dumpsys notification` output
- the notification simulator (`uv run nrea sim run lapsed`), described in [findings/sim](findings/sim/README.md)

## License

MIT for the original code and analysis in this repo. Duolingo's names, marks and content belong to their owners.

The project's test inbox is a throwaway mailbox at [mail.tm](https://mail.tm) (`scripts/inbox.py`).
