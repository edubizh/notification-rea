"""Read a web-push watch (`scripts/webpush-watch.mjs`, raw.jsonl) as a timeline with ids replaced.

The raw file holds what Chrome logged about pushes to one of the project's own browser profiles:
the decrypted payload of each push, the notification the site's service worker showed, and the
requests that worker made. A payload names the test user by id (`$target`, `distinct_id`), so the
raw file stays in workspace/ and is read only through this module.

What is printed of a value:
- under a key that names the user, or any number of six digits or more: `<id>`
- under a key whose name says it is a time, a number in the range of a Unix time: that time in UTC
- a long token (28 characters or more without a space): `<long>`
- everything else as it is, cut at 200 characters
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

USER_KEYS = {"$target", "distinct_id", "user_id", "userid", "uid", "id"}
TIME_WORDS = ("time", "timestamp", "_at", "date", "sent", "expir")
_LONG = re.compile(r"[A-Za-z0-9_\-]{28,}")
_DIGITS = re.compile(r"\d{6,}")
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


def _as_time(number: float) -> str | None:
    seconds = number / 1000 if number > 1e11 else number
    if 1.5e9 <= seconds <= 2.5e9:
        return datetime.fromtimestamp(seconds, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def mask_text(text: str) -> str:
    text = _UUID.sub("<uuid>", text)
    text = _LONG.sub("<long>", text)
    return _DIGITS.sub("<id>", text)[:200]


def mask_value(key: str, value: Any) -> str:
    """One value as it may be printed. `key` is the last part of its path."""
    name = key.lower()
    if name in USER_KEYS:
        return "<id>"
    if isinstance(value, bool) or value is None:
        return json.dumps(value)
    if isinstance(value, int | float):
        if any(word in name for word in TIME_WORDS):
            shown = _as_time(float(value))
            if shown:
                return shown
        return "<id>" if abs(value) >= 100000 else json.dumps(value)
    if isinstance(value, str):
        if any(word in name for word in TIME_WORDS) and value.isdigit():
            shown = _as_time(float(value))
            if shown:
                return shown
        return json.dumps(mask_text(value), ensure_ascii=False)
    return json.dumps(mask_text(json.dumps(value)), ensure_ascii=False)


def flatten(obj: Any, prefix: str = "") -> Iterator[tuple[str, str]]:
    """Every leaf of a JSON value as (dotted path, masked value)."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(value, dict | list):
                yield from flatten(value, path)
            else:
                yield path, mask_value(str(key), value)
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from flatten(value, f"{prefix}[{index}]")
    else:
        yield prefix, mask_value(prefix.rsplit(".", 1)[-1], obj)


def _fields(text: str | None) -> list[tuple[str, str]]:
    """The leaves of a JSON text, or one masked line when it is not JSON."""
    if not text:
        return []
    try:
        return list(flatten(json.loads(text)))
    except ValueError:
        return [("(not JSON)", json.dumps(mask_text(text)))]


def _message(instance_id: str) -> str:
    """A short name for a push message, the same in each of its events, with no id in it."""
    return "msg-" + f"{sum(ord(c) * (i + 1) for i, c in enumerate(instance_id)) % 9973:04d}"


def timeline(path: Path, *, payload: bool = False) -> list[str]:
    """One line per event of the watch. With `payload`, each field of a push and of a request."""
    lines: list[str] = []
    seen_payload: set[str] = set()
    for raw in path.read_text().splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        seen_at = row.get("ts", "")
        kind = row.get("kind")
        if kind == "background-event":
            event = row["event"]
            meta = {m["key"]: m["value"] for m in event.get("eventMetadata", [])}
            logged = (
                datetime.fromtimestamp(event["timestamp"], UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[
                    :-3
                ]
                + "Z"
            )
            name = (
                _message(event.get("instanceId", ""))
                if event.get("service") == "pushMessaging"
                else ""
            )
            rest = {k: v for k, v in meta.items() if k != "Payload"}
            shown = ", ".join(
                f"{k}: {json.dumps(mask_text(v), ensure_ascii=False)}" for k, v in rest.items()
            )
            origin = mask_text(event.get("origin", ""))
            head = f"{logged}  {event.get('service')}  {event.get('eventName')!r}"
            lines.append(f"{head}  {name}  {origin}  {shown}".rstrip())
            if "Payload" in meta:
                fields = _fields(meta["Payload"])
                lines.append(f"    payload keys: {', '.join(k for k, _ in fields)}")
                if payload and name not in seen_payload:
                    seen_payload.add(name)
                    lines.extend(f"      {k} = {v}" for k, v in fields)
        elif kind == "request":
            url = row.get("url", "")
            host_path = mask_text(re.sub(r"^https?://", "", url).split("?")[0])
            lines.append(
                f"{seen_at}  request by {row.get('target')}  {row.get('method')} {host_path}"
            )
            if payload:
                lines.extend(f"      {k} = {v}" for k, v in _fields(row.get("postData")))
        elif kind == "response":
            lines.append(f"{seen_at}  response {row.get('status')}")
        elif kind == "request-failed":
            lines.append(f"{seen_at}  request failed: {mask_text(str(row.get('error')))}")
        elif kind in ("attached", "detached"):
            if "worker" in str(row.get("type")):
                lines.append(
                    f"{seen_at}  {kind} {row.get('type')} {mask_text(str(row.get('url')))}"
                )
        elif kind in ("watch-start", "watch-stop", "browser-gone", "exception", "console"):
            lines.append(f"{seen_at}  {kind}")
    return lines
