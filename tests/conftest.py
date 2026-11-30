from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from nrea.paths import RepoPaths

REPO = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def repo(tmp_path: Path) -> RepoPaths:
    """A throwaway copy of the repo's schemas with empty registries."""
    shutil.copytree(REPO / "schemas", tmp_path / "schemas")
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n")
    (tmp_path / "evidence").mkdir()
    (tmp_path / "findings" / "catalog").mkdir(parents=True)
    (tmp_path / "workspace").mkdir()
    paths = RepoPaths(tmp_path)
    paths.evidence_index.write_text("# header kept\nversion: 1\nevidence: []\n")
    paths.questions.write_text("version: 1\nquestions: []\n")
    paths.notifications.write_text("version: 1\nnotifications: []\n")
    paths.asks.write_text("version: 1\nasks: []\n")
    return paths
