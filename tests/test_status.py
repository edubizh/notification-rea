"""The status summary names a watch that outlives sessions."""

from __future__ import annotations

from nrea import status
from nrea.paths import RepoPaths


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
