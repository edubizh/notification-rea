#!/usr/bin/env bash
# SessionStart: inject current project state so every session (and every post-compaction context)
# starts oriented. Must stay fast and under ~9k chars.
cd "${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}" || exit 0
{
  echo "=== notification-rea session context (auto-injected) ==="
  echo "You are the chief engineer. Protocol: /kickoff -> one slice -> /handoff. Docs: CLAUDE.md."
  echo
  uv run --quiet nrea status 2>/dev/null || echo "(nrea status unavailable: run 'uv sync')"
  echo
  # Sections of STATUS.md that matter at start: Now/Next, Waiting on Eli, Blockers, Handoff
  awk '/^## (Now \/ Next|Waiting on Eli|Blockers|Handoff)/{p=1; print; next} /^## /{p=0} p' STATUS.md 2>/dev/null
  echo
  echo "git: $(git log --oneline -1 2>/dev/null) | uncommitted: $(git status --porcelain 2>/dev/null | wc -l | tr -d ' ') file(s)"
  [ -s tasks/todo.md ] && { echo; echo "--- tasks/todo.md ---"; head -n 25 tasks/todo.md; }
} | head -c 9000
exit 0
