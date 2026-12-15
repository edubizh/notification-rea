"""One-screen progress summary used at session start and by the /status skill."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from nrea import registry, yamlio
from nrea.paths import RepoPaths

PHASES = ("P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8")
# A question's text grows with every dated correction. The summary shows its start only: the
# SessionStart hook cuts its whole output at 9,000 characters, and the board's handoff comes last.
QUESTION_WIDTH = 220


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= QUESTION_WIDTH else text[: QUESTION_WIDTH - 1].rstrip() + "…"


def _safe(path_loader: Any, key: str) -> list[dict[str, Any]]:
    try:
        doc = path_loader()
    except FileNotFoundError:
        return []
    return list((doc or {}).get(key, []))


def summary(paths: RepoPaths) -> str:
    questions = _safe(lambda: yamlio.load(paths.questions), "questions")
    notifications = _safe(lambda: yamlio.load(paths.notifications), "notifications")
    asks = _safe(lambda: yamlio.load(paths.asks), "asks")
    evidence = _safe(lambda: {"evidence": registry.entries(paths)}, "evidence")

    lines = ["# notification-rea status", ""]
    by_phase: dict[str, Counter[str]] = defaultdict(Counter)
    for q in questions:
        by_phase[q["phase"]][q["status"]] += 1
    lines.append("phase  open  in_prog  answered  parked  dropped")
    for phase in PHASES:
        c = by_phase.get(phase, Counter())
        if not c:
            continue
        lines.append(
            f"{phase:<6} {c['open']:>4}  {c['in_progress']:>7}  {c['answered']:>8}  "
            f"{c['parked']:>6}  {c['dropped']:>7}"
        )

    conf = Counter(n.get("confidence") for n in notifications)
    lines += [
        "",
        f"evidence entries: {len(evidence)}  "
        f"(kinds: {dict(Counter(e.get('kind') for e in evidence))})",
        f"notification types: {len(notifications)}  (confidence: {dict(conf)})",
        f"asks (permission/opt-in moments): {len(asks)}",
    ]

    over = [
        q
        for q in questions
        if q["status"] in {"open", "in_progress"} and q["spent_slices"] >= q["budget_slices"]
    ]
    if over:
        lines += ["", "AT/OVER BUDGET (decide now: answer-with-best-evidence, park, or re-budget):"]
        lines += [
            f"  {q['id']} [{q['phase']}] {q['spent_slices']}/{q['budget_slices']} "
            f"{_short(q['question'])}"
            for q in over
        ]

    rank = {"must": 0, "should": 1, "could": 2}
    nxt = sorted(
        (q for q in questions if q["status"] in {"open", "in_progress"}),
        key=lambda q: (
            q["status"] != "in_progress",
            PHASES.index(q["phase"]),
            rank.get(q.get("priority", "should"), 1),
            q["id"],
        ),
    )[:8]
    if nxt:
        lines += ["", "NEXT UP:"]
        lines += [
            f"  {q['id']} [{q['phase']}/{q.get('priority', 'should')}] {q['status']}: "
            f"{_short(q['question'])}"
            for q in nxt
        ]
    lines += _watch_lines(paths)
    return "\n".join(lines) + "\n"


def _watch_lines(paths: RepoPaths) -> list[str]:
    """Name a watch that outlives sessions, so that no session starts without reading it.

    `scripts/webpush-rig.sh start` writes the pointer file; only its presence is read here.
    """
    pointer = paths.root / "workspace" / "web" / "webpush-rig-current"
    if not pointer.is_file():
        return []
    return [
        "",
        "WATCH (read it first):",
        f"  web push (Q-084), run {pointer.read_text().strip()}: "
        "`scripts/webpush-rig.sh status`, then `scripts/inbox.py pull`",
    ]
