"""Single fields of the test install's saved files, with every id masked.

The rooted test install keeps what the server last told it (the user, the streak, the day
summaries) and its own records (datastore and preferences files). `scripts/saved-fields.sh` pulls a
few of them into a private folder under workspace/; this module prints single fields from that
folder. A user id (fifteen digits) or a device id (64 hex digits) never leaves it: file names, keys,
texts and numbers are all masked. By default only fields about the streak, the icon, freezes and
activity are printed.
"""

from __future__ import annotations

import json
import re
import struct
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

ID = re.compile(r"\d{15}|[0-9a-f]{64}")
OF_INTEREST = re.compile(r"active|streak|icon|froz|freez|resurrect|last_|lapse|repair", re.I)
JSON_FIELDS = re.compile(
    r"streak|froz|freez|timezone|lastResurrection|creationDate|totalXp$|summar|gainedXp|\.date$",
    re.I,
)
XML_VALUE = re.compile(r'<(\w+) name="([^"]+)"(?: value="([^"]*)")?[^>]*>([^<]*)')
MAX_FIELDS = 80


def mask(text: str) -> str:
    return ID.sub("<id>", text)


def _when(value: int) -> str:
    if 1_500_000_000_000 < value < 2_500_000_000_000:
        return "  = " + datetime.fromtimestamp(value / 1000).strftime("%F %T local")
    if 1_500_000_000 < value < 2_500_000_000:
        return "  = " + datetime.fromtimestamp(value).strftime("%F %T local")
    return ""


def _number(value: int | float) -> str:
    text = str(value)
    if isinstance(value, int) and ID.fullmatch(str(abs(value))):
        return "<id>"
    return text + (_when(value) if isinstance(value, int) else "")


def _varint(buf: bytes, at: int) -> tuple[int, int]:
    out = shift = 0
    while True:
        byte = buf[at]
        at += 1
        out |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return out, at
        shift += 7


def _fields(buf: bytes) -> Iterator[tuple[int, int, Any]]:
    """The top-level fields of one protobuf message: number, wire type, value."""
    at = 0
    while at < len(buf):
        tag, at = _varint(buf, at)
        number, wire = tag >> 3, tag & 7
        if wire == 0:
            value, at = _varint(buf, at)
            yield number, wire, value
            continue
        if wire == 2:
            size, at = _varint(buf, at)
        elif wire in (1, 5):
            size = 8 if wire == 1 else 4
        else:
            raise ValueError(f"wire type {wire}")
        if at + size > len(buf):
            raise ValueError("a field runs past the end")
        yield number, wire, buf[at : at + size]
        at += size


def _pref_value(buf: bytes) -> str:
    for number, _, value in _fields(buf):
        if number == 1:
            return f"bool {bool(value)}"
        if number == 2:
            return f"float {struct.unpack('<f', value)[0]:.6g}"
        if number in (3, 4):
            signed = value - (1 << 64) if value >= 1 << 63 else value
            return "int " + _number(signed)
        if number == 5:
            return "string " + mask(value.decode("utf-8", "replace"))[:120]
        if number == 6:
            return f"string set ({sum(1 for _ in _fields(value))})"
        if number == 7:
            return f"double {struct.unpack('<d', value)[0]:.6g}"
        return f"field {number}"
    return "empty"


def _prefs(path: Path, everything: bool) -> list[str]:
    out = []
    for number, wire, entry in _fields(path.read_bytes()):
        if number != 1 or wire != 2:
            continue
        key, value = "", "?"
        for inner, _, raw in _fields(entry):
            if inner == 1:
                key = raw.decode("utf-8", "replace")
            elif inner == 2:
                value = _pref_value(raw)
        if everything or OF_INTEREST.search(key):
            out.append(f"{mask(key)} = {value}")
    return out


def _walk(node: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _walk(value, f"{path}.{key}" if path else str(key))
    elif isinstance(node, list):
        if len(node) > 40:
            yield path, f"list of {len(node)}"
        else:
            for n, value in enumerate(node):
                yield from _walk(value, f"{path}[{n}]")
    else:
        yield path, node


def _json(path: Path, everything: bool) -> list[str]:
    doc = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    out = []
    for key, value in _walk(doc):
        if not (everything or JSON_FIELDS.search(key)):
            continue
        is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
        text = _number(value) if is_number else mask(str(value))[:90]
        out.append(f"{mask(key)} = {text}")
    return out


def _xml(path: Path, everything: bool) -> list[str]:
    out = []
    for kind, key, value, body in XML_VALUE.findall(path.read_text(encoding="utf-8")):
        if not (everything or OF_INTEREST.search(key)):
            continue
        raw = value if value else body
        text = _number(int(raw)) if kind in ("long", "int") and raw.lstrip("-").isdigit() else None
        out.append(f"{mask(key)} = {text if text is not None else mask(raw)[:120]}")
    return out


def render(folder: Path, *, everything: bool = False) -> str:
    """The folder's files, one block each: the masked name, then one line per field."""
    lines: list[str] = []
    for path in sorted(p for p in folder.iterdir() if p.is_file()):
        lines.append(f"{mask(path.name)} ({path.stat().st_size} bytes)")
        try:
            if path.name.endswith(".preferences_pb"):
                found = _prefs(path, everything)
            elif path.name.endswith(".json"):
                found = _json(path, everything)
            elif path.name.endswith(".xml"):
                found = _xml(path, everything)
            else:
                continue
        except (ValueError, IndexError, struct.error) as err:
            lines.append(f"    (could not be read: {type(err).__name__})")
            continue
        shown = found[:MAX_FIELDS]
        lines.extend(f"    {line}" for line in shown)
        if len(found) > len(shown):
            lines.append(f"    ... and {len(found) - len(shown)} more")
        if not found:
            lines.append("    (no field of interest)")
    return "\n".join(lines)
