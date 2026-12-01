"""Append entries to the evidence registry with the next free id.

Several agents may register evidence concurrently, so the read-modify-write is serialized with an
exclusive ``flock`` on ``evidence/.index.lock``.
"""

from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from nrea import yamlio
from nrea.paths import RepoPaths


def next_id(entries: list[dict[str, Any]]) -> str:
    highest = max((int(str(e["id"]).split("-")[1]) for e in entries), default=0)
    return f"EV-{highest + 1:04d}"


@contextmanager
def _locked(paths: RepoPaths) -> Iterator[None]:
    lock_path = paths.evidence_index.with_name(".index.lock")
    with lock_path.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def add(
    paths: RepoPaths,
    *,
    kind: str,
    title: str,
    source: str,
    summary: str,
    platform: str | None = None,
    app_version: str | None = None,
    artifact: str | None = None,
    excerpt: str | None = None,
    collected_by: str | None = None,
    today: dt.date | None = None,
) -> str:
    with _locked(paths):
        return _add_unlocked(
            paths,
            kind=kind,
            title=title,
            source=source,
            summary=summary,
            platform=platform,
            app_version=app_version,
            artifact=artifact,
            excerpt=excerpt,
            collected_by=collected_by,
            today=today,
        )


def _add_unlocked(
    paths: RepoPaths,
    *,
    kind: str,
    title: str,
    source: str,
    summary: str,
    platform: str | None,
    app_version: str | None,
    artifact: str | None,
    excerpt: str | None,
    collected_by: str | None,
    today: dt.date | None,
) -> str:
    doc = yamlio.load(paths.evidence_index) or {"version": 1, "evidence": []}
    entries: list[dict[str, Any]] = doc.setdefault("evidence", [])
    entry: dict[str, Any] = {
        "id": next_id(entries),
        "kind": kind,
        "title": title,
        "collected": (today or dt.date.today()).isoformat(),
        "source": source,
        "summary": summary,
    }
    if platform:
        entry["platform"] = platform
    if app_version:
        entry["app_version"] = app_version
    if artifact:
        rel = Path(artifact)
        if rel.is_absolute():
            rel = rel.resolve().relative_to(paths.root)
        entry["artifact"] = rel.as_posix()
        full = paths.root / rel
        if full.is_file():
            entry["sha256"] = hashlib.sha256(full.read_bytes()).hexdigest()
    if excerpt:
        entry["excerpt"] = excerpt
    if collected_by:
        entry["collected_by"] = collected_by
    problems = _schema_problems(paths, entry)
    if problems:
        raise ValueError("evidence entry refused, nothing was written: " + "; ".join(problems))
    entries.append(entry)
    yamlio.dump(paths.evidence_index, doc)
    return str(entry["id"])


def _schema_problems(paths: RepoPaths, entry: dict[str, Any]) -> list[str]:
    """What the registry's schema objects to in one entry. One bad entry breaks the whole file."""
    schema = json.loads((paths.schemas / "evidence.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema["$defs"]["entry"], format_checker=FormatChecker())
    return [
        f"{'/'.join(str(p) for p in error.absolute_path) or 'entry'}: {error.message}"
        for error in validator.iter_errors(entry)
    ]
