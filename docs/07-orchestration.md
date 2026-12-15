# Orchestration: how the AI works on this repo

## Roles and models

| Role | Model | Used for |
|---|---|---|
| **Chief engineer** (the main session) | **Fable 5.2, max effort** | Planning, prioritizing and deciding. All hard synthesis: D3 flows, D4 decision logic, D7 psychology, D8 playbook, D9 report. Reviewing agent output. Commits. |
| Specialist agents (`.claude/agents/*.md`) | **Opus 5.5 (`model: opus`)**, high effort | Bounded evidence-gathering tasks: OSINT, APK sweeps, web capture analysis, device runs, traffic analysis, claim audits. |
| Workflows (`.claude/workflows/*.js`) | Opus 5.5 for every agent | Parallel fan-out with verification: `prior-art-sweep`, `apk-topic-sweep`, `claim-audit`. Each one stays under 10 agents. |
| Forks (`subagent_type: "fork"`) | Inherit Fable | Only for parallel **hard thinking**, for example two independent drafts of the decision-logic model to compare. Use them rarely, because they spend Fable budget. |

The hard thinking stays with Fable in the main thread. Gathering and checking evidence goes to Opus. Never delegate synthesis that the chief has to defend.

## The slice loop (every session)

1. **Start.** The SessionStart hook prints `nrea status` and the top of `STATUS.md`. Read `STATUS.md`, then `tasks/lessons.md`. Run `/kickoff`.
2. **Pick one slice.** Choose the highest item in NEXT UP that isn't blocked on Eli. Write 3–7 checkable steps in `tasks/todo.md`. Bump `spent_slices` on the question.
3. **Do it.** Delegate gathering to agents, giving them a precise brief (see below). Do the thinking yourself.
4. **Land it:**
   - Register the evidence with `nrea evidence add`.
   - Update the catalogs and findings.
   - Update the question's status and answer.
5. **Check.** `make check` must be green.
6. **Commit and push.** Use one commit per slice, with a conventional message (`findings(android): FCM payload schema v0 (Q-032)`). Commit as Eli Dubizh only.
7. **Update `STATUS.md`:** add a session-log line, update the next step, and add any blockers or Eli-asks. These changes go in the same commit as the slice, or in the next one. The board holds one handoff note, the last session's, and a Now / Next of the phase and the next slices: the SessionStart hook prints 9,000 characters, and a kickoff reads the file whole. Move the note before it, and anything else that is over, to `docs/status-archive.md` with `scripts/status-archive.py "HEADING" FROM-TO …`, which moves line ranges unchanged and refuses a move that would lose a line. A procedure that later sessions need goes into `docs/`, not into a handoff note.
8. **Hand back.** Post a short visible progress note in the chat. Eli wants to see progress often, not after one long silent run.

## Context budget rules

- Keep raw tool output **out of the main context.** Agents return at most one page, plus file paths. Big rea results get paged with `inspect_analysis_view`, inside agents.
- Never paste decompiled code in bulk into the chat or the findings. Cite the `ev_` or EV id and quote a few lines at most.
- Checkpoint when context reaches about 50% full, or at the end of each phase, whichever comes first. Write a handoff in `STATUS.md` → "Handoff", commit, then `/compact` or end the session. The PreCompact hook reminds you.
- Prefer several sessions with clean handoffs over one session that is about to be compacted mid-thought.

## Writing an agent brief

An agent knows only what you put in its prompt. Every brief includes:
- **The question id(s)** and the exact deliverable file.
- **What is already known.** Give EV ids and file paths, not prose.
- **Inputs.** For example, the APK path `workspace/android/<ver>/apks/base.apk`, the CDP endpoint, or the sanitized HAR path.
- **Budget.** For example, "at most ~25 tool calls; stop and report partial results rather than going deeper".
- **The output contract.** A ≤1-page summary, plus proposed evidence entries (the fields `nrea evidence add` needs), plus proposed catalog entries in YAML, plus open questions. Agents may **write files under `workspace/`** and may run `nrea evidence add`. They **never commit**. The chief reviews their work and commits it.

## Parallelism

- Independent tracks can run at the same time. Good pairs are P1 and P3, P2 and P3, and the simulator (Q-054) alongside anything.
- The constraints are: one JADX worker per rea instance, one web-bundle job per rea process, and one agent per emulator.
- Don't run two agents that both drive the same emulator or the same browser tab.
- Background agents are fine. Wait for their completion notifications; don't poll.

## What goes to Eli

Only install permission prompts (ADR 0004). List the pending installs in `STATUS.md` → **Waiting on Eli**, say in one line what each is for, and keep working on another track.

Everything else is the chief's to do or to decide: logins use the project's test accounts, observation over time is simulated, and policy calls inside the hard rules are written down as an ADR. Never ask Eli for a diary, a login, a recording or a decision.
