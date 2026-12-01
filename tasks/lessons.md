# Lessons

These are rules learned from corrections and mistakes. Read this file at the start of every session.
Format: `- [date] <rule>. Why: <what went wrong>.`

- [2026-11-30] Commits are authored by Eli Dubizh only. Never add co-author or AI attribution. Why: this is Eli's standing rule for his public repos, and the hooks and CI enforce it.
- [2026-11-30] Before any unattended long run (poller, workflow, emulator soak), confirm the Mac is plugged in with the lid open. Why: on battery with the lid closed it sleeps, and caffeinate cannot prevent that.
- [2026-11-30] Never plan work that waits on Eli or on calendar time: no diaries, logins, recordings or handed-back decisions. Simulate instead, use the project's own test accounts, and decide yourself inside the hard rules. The only ask allowed is an install permission prompt. Why: the first plan leaned on a 14-day phone diary and several logins by Eli, and he overruled it (ADR 0004).
- [2026-11-30] Say one line about what you are doing before any long stretch of reading or editing, and keep those stretches short. Why: in the first session Eli saw nothing for minutes at a time, three times.
- [2026-11-30] Do not plan to download the Duolingo APK from a third-party mirror, and do not brief an agent to do it. How the app is obtained is Eli's decision. When the harness refuses an action, do the rest, record the blocker with options in STATUS, and never retry the refused action in another form. Why: the auto-mode safety check refused the mirror download as unauthorized access.
- [2026-11-30] The session runs in auto mode: ordinary commands run without a prompt, the `ask` rules (installs) prompt Eli, and a classifier can refuse an action outright. So `source scripts/env.sh && <tool>` works for the chief and for agents without a restart. Why: the first session assumed every such command would prompt, and nearly parked the device work for it.
- [2026-11-30] Change tracked files with Edit or Write, not with a shell heredoc or a Python one-liner. Why: shell patches bypassed the file-state tracking and had to be re-read.
- [2026-11-30] Never `tail` a log with progress bars without `tr '\r' '\n'` first. Why: one sdkmanager line cost thousands of tokens.
- [2026-11-30] `claim-audit` splits by claim, not by file: three files produced 12 skeptics, over the limit of 10. Pass at most two files per run.
