#!/usr/bin/env bash
# PreCompact: plain stdout becomes instructions for the compaction summary.
cat <<'TXT'
When summarizing, preserve exactly:
- The current slice: its question ids, the deliverable file, and which steps in tasks/todo.md are done and which are pending.
- Every EV / N- / A- / Q- id created or changed since the last commit, and any uncommitted file paths.
- Running background agents or workflows, with their purpose, and what to do with their results.
- Hypotheses being tested right now, and the evidence for or against each one.
- Anything Eli was asked, or anything Eli decided, in this session.
Drop: raw tool output, decompiled code, and capture contents (they live in workspace/ and the evidence registry).
After compaction: if the slice's work is not committed, run /handoff before you start anything new.
TXT
