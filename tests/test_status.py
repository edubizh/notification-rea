"""The status summary names a watch that outlives sessions, and stays one screen long."""

from __future__ import annotations

from nrea import status, yamlio
from nrea.paths import RepoPaths


def test_a_long_question_is_cut_in_the_summary(repo: RepoPaths) -> None:
    """The SessionStart hook prints the summary and cuts its whole output at 9,000 characters.

    A question that has grown to a paragraph must not push the board's handoff out of that.
    """
    long_text = "How long does the pause last? " + "It was corrected and extended many times. " * 30
    question = {
        "id": "Q-900",
        "question": long_text,
        "phase": "P5",
        "priority": "could",
        "status": "in_progress",
        "budget_slices": 1,
        "spent_slices": 1,
    }
    yamlio.dump(repo.questions, {"version": 1, "questions": [question]})

    text = status.summary(repo)

    listed = [line for line in text.split("\n") if line.startswith("  Q-900")]
    assert len(listed) == 2  # once as over budget, once as next up
    for line in listed:
        assert "How long does the pause last?" in line
        assert line.endswith("…")
        assert len(line) <= status.QUESTION_WIDTH + 60
    assert long_text.strip() not in text


def test_no_watch_line_without_a_pointer(repo: RepoPaths) -> None:
    assert "WATCH" not in status.summary(repo)


def test_a_started_web_push_watch_is_named_with_its_first_commands(repo: RepoPaths) -> None:
    pointer = repo.root / "workspace" / "web" / "webpush-rig-current"
    pointer.parent.mkdir(parents=True)
    pointer.write_text("workspace/web/q084/rig-20261214\n")

    text = status.summary(repo)

    assert "WATCH (read it first):" in text
    assert "run workspace/web/q084/rig-20261214:" in text
    assert "scripts/webpush-rig.sh status" in text
    assert "scripts/inbox.py pull" in text
