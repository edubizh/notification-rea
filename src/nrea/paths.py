"""Canonical repository locations. Every tool resolves paths through here."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    """Walk up from ``start`` until a directory containing ``pyproject.toml`` and ``schemas/``."""
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if (candidate / "pyproject.toml").is_file() and (candidate / "schemas").is_dir():
            return candidate
    raise FileNotFoundError(f"not inside the notification-rea repository: {here}")


@dataclass(frozen=True)
class RepoPaths:
    root: Path

    @property
    def schemas(self) -> Path:
        return self.root / "schemas"

    @property
    def evidence_index(self) -> Path:
        return self.root / "evidence" / "index.yaml"

    @property
    def notifications(self) -> Path:
        return self.root / "findings" / "catalog" / "notifications.yaml"

    @property
    def asks(self) -> Path:
        return self.root / "findings" / "catalog" / "asks.yaml"

    @property
    def questions(self) -> Path:
        return self.root / "findings" / "questions.yaml"

    @property
    def sim_rules(self) -> Path:
        return self.root / "findings" / "sim" / "rules.yaml"

    @property
    def sim_scenarios(self) -> Path:
        return self.root / "findings" / "sim" / "scenarios"

    @property
    def sim_matrix(self) -> Path:
        return self.root / "findings" / "sim" / "matrix.yaml"

    @property
    def transcripts(self) -> Path:
        return self.root / "findings" / "longitudinal" / "transcripts"

    @property
    def matrix(self) -> Path:
        return self.root / "findings" / "longitudinal" / "matrix.md"

    @property
    def lifecycle(self) -> Path:
        return self.root / "findings" / "flows" / "lifecycle.md"

    @property
    def workspace(self) -> Path:
        return self.root / "workspace"

    @classmethod
    def discover(cls, start: Path | None = None) -> RepoPaths:
        return cls(find_repo_root(start))
