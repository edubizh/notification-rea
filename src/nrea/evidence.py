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

from nrea import registry, yamlio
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
    if doc.get("evidence") is None:
        doc["evidence"] = []
    entries: list[dict[str, Any]] = doc["evidence"]
    entry: dict[str, Any] = {
        "id": next_id(registry.entries(paths)),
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
        _attach(paths, entry, artifact)
    if excerpt:
        entry["excerpt"] = excerpt
    if collected_by:
        entry["collected_by"] = collected_by
    problems = _schema_problems(paths, entry)
    if problems:
        raise ValueError("evidence entry refused, nothing was written: " + "; ".join(problems))
    entries.append(entry)
    yamlio.dump(paths.evidence_index, doc)
    registry.rotate(paths)
    return str(entry["id"])


def rotate(paths: RepoPaths, *, limit: int | None = None) -> list[Path]:
    """Move the open file's oldest entries into closed parts, under the registry's lock."""
    with _locked(paths):
        return registry.rotate(paths, limit=limit)


def _attach(paths: RepoPaths, entry: dict[str, Any], artifact: str) -> None:
    """Record the artifact's path, and its hash when the file is there."""
    rel = Path(artifact)
    if rel.is_absolute():
        rel = rel.resolve().relative_to(paths.root)
    entry["artifact"] = rel.as_posix()
    entry.pop("sha256", None)
    full = paths.root / rel
    if full.is_file():
        entry["sha256"] = hashlib.sha256(full.read_bytes()).hexdigest()


def amend(
    paths: RepoPaths,
    ev_id: str,
    *,
    summary: str | None = None,
    title: str | None = None,
    artifact: str | None = None,
) -> None:
    """Replace the summary, the title or the artifact of one entry, under the registry's lock.

    An amendment says in its summary that it is one, with its date and the reason. The entry is
    checked against the schema before anything is written, as in ``add``.
    """
    if summary is None and title is None and artifact is None:
        raise ValueError(f"nothing to amend in {ev_id}")
    with _locked(paths):
        held = [
            (path, doc, e)
            for path in registry.files(paths)
            if path.exists()
            for doc in [yamlio.load(path) or {}]
            for e in doc.get("evidence") or []
            if e.get("id") == ev_id
        ]
        if len(held) != 1:
            raise ValueError(f"{ev_id} is not in the registry, nothing was written")
        path, doc, target = held[0]
        entry = dict(target)
        if summary is not None:
            entry["summary"] = summary
        if title is not None:
            entry["title"] = title
        if artifact is not None:
            _attach(paths, entry, artifact)
        problems = _schema_problems(paths, entry)
        if problems:
            raise ValueError("amendment refused, nothing was written: " + "; ".join(problems))
        target.clear()
        target.update(entry)
        yamlio.dump(path, doc)


def _schema_problems(paths: RepoPaths, entry: dict[str, Any]) -> list[str]:
    """What the registry's schema objects to in one entry. One bad entry breaks the whole file."""
    schema = json.loads((paths.schemas / "evidence.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema["$defs"]["entry"], format_checker=FormatChecker())
    return [
        f"{'/'.join(str(p) for p in error.absolute_path) or 'entry'}: {error.message}"
        for error in validator.iter_errors(entry)
    ]
