"""Small YAML helpers that keep a fixed header comment on rewrite."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def header_of(path: Path) -> str:
    """Return the leading comment block of a YAML file (kept verbatim on rewrite)."""
    lines: list[str] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#") or (not line.strip() and lines):
                lines.append(line)
                continue
            break
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + ("\n" if lines else "")


def dump(path: Path, data: Any) -> None:
    header = header_of(path)
    body = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)
    path.write_text(header + body, encoding="utf-8")
