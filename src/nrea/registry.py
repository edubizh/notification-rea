"""The evidence registry on disk: one open file and, beside it, closed parts.

New entries go to ``evidence/index.yaml``. When that file grows past ``PART_BYTES``, its oldest
entries move to ``evidence/part-<first>-<last>.yaml``. So no tracked file comes near the size
limit of the public-repo guard, which also does not scan the content of a file above its limit.
Readers use ``entries`` and never one file alone. Writers hold the registry's lock
(``nrea.evidence``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from nrea import yamlio
from nrea.paths import RepoPaths

# Half of the guard's limit: an amended part keeps its headroom.
PART_BYTES = 256 * 1024
PART_HEADER = (
    "# Evidence registry, a closed part: {first} to {last}. New entries go to index.yaml.\n"
    "# Change an entry only with `uv run nrea evidence amend` (docs/04-evidence-standard.md).\n"
)


def parts(paths: RepoPaths) -> list[Path]:
    """The closed parts, oldest first (their names sort by the first id they hold)."""
    return sorted(paths.evidence_index.parent.glob("part-*.yaml"))


def files(paths: RepoPaths) -> list[Path]:
    """Every file of the registry, in id order: the parts, then the open file."""
    return [*parts(paths), paths.evidence_index]


def entries(paths: RepoPaths) -> list[dict[str, Any]]:
    """Every entry of the registry, in id order."""
    out: list[dict[str, Any]] = []
    for path in files(paths):
        if path.exists():
            out.extend((yamlio.load(path) or {}).get("evidence") or [])
    return out


def _number(entry: dict[str, Any]) -> int:
    return int(str(entry["id"]).split("-")[1])


def _entry_bytes(entry: dict[str, Any]) -> int:
    """The bytes one entry takes in a registry file: it is dumped as one item of a list."""
    text = yaml.safe_dump([entry], sort_keys=False, allow_unicode=True, width=100)
    return len(text.encode("utf-8"))


def rotate(paths: RepoPaths, *, limit: int | None = None) -> list[Path]:
    """Move the oldest entries out of the open file until it is no larger than ``limit``.

    Each new part takes as many entries as fit under the limit, and at least one. Returns the
    parts it wrote. The caller holds the registry's lock.
    """
    limit = PART_BYTES if limit is None else limit
    index = paths.evidence_index
    header = PART_HEADER.format(first="EV-0000", last="EV-0000")
    frame = len(header) + len("version: 1\nevidence:\n")
    made: list[Path] = []
    while index.stat().st_size > limit:
        doc = yamlio.load(index) or {"version": 1, "evidence": []}
        waiting: list[dict[str, Any]] = list(doc.get("evidence") or [])
        if not waiting:
            break
        take, used = 1, frame + _entry_bytes(waiting[0])
        while take < len(waiting) and used + (more := _entry_bytes(waiting[take])) <= limit:
            used += more
            take += 1
        moved, kept = waiting[:take], waiting[take:]
        part = index.with_name(f"part-{_number(moved[0]):04d}-{_number(moved[-1]):04d}.yaml")
        if part.exists():
            raise ValueError(f"{part.name} already exists, nothing was moved")
        part.write_text(
            PART_HEADER.format(first=moved[0]["id"], last=moved[-1]["id"]), encoding="utf-8"
        )
        yamlio.dump(part, {"version": 1, "evidence": moved})
        doc["evidence"] = kept
        yamlio.dump(index, doc)
        made.append(part)
    return made
