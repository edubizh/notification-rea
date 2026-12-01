"""Parse ``adb shell dumpsys notification --noredact`` output into structured records.

The dumpsys format differs across Android releases, so the parser is deliberately loose: it
splits on ``NotificationRecord(`` / ``StatusBarNotification(`` headers and pulls well-known
fields out of each block. It is checked against a real dump from the duo-root image, API 33
(tests/fixtures/dumpsys_notification_api33.txt, Q-004). Extend the fixtures when the format
surprises you.

Three things the real dump taught us:
  * ``when=`` is set by the app, so the time a notification was posted is taken from the
    system's ``mCreationTimeMs``. ``when`` is kept separately, because an app that sets it tells
    us something.
  * A record has several ``flags=`` values. Only the one on its own line belongs to the
    notification.
  * Android adds a summary of its own once an app has several notifications (tag
    ``ranker_group``). It is not something the app sent, so it is left out by default.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

_HEADER = re.compile(r"^\s*(?:NotificationRecord|StatusBarNotification)\((?P<rest>.*)$")
_FIELD = {
    "pkg": re.compile(r"\bpkg=(?P<v>[\w.]+)"),
    "id": re.compile(r"\bid=(?P<v>-?\d+)"),
    "tag": re.compile(r"\btag=(?P<v>\S+?)(?=\s|$)"),
    "importance": re.compile(r"\bimportance=(?P<v>-?\d+)"),
    "key": re.compile(r"\bkey=(?P<v>[^\s:]+(?::\S+)?)"),
    "channel": re.compile(r"\bchannel=(?P<v>[^\s)]+)"),
}
_EXTRA = re.compile(
    r"^\s*android\.(?P<name>title|text|bigText|subText|summaryText|infoText|template)"
    r"=(?:String|SpannableString|SpannedString|Spanned)?\s*\((?P<v>.*)\)\s*$"
)
_TIME = re.compile(
    r"\b(?P<name>postTime|mCreationTimeMs|creationTime|when|mUpdateTimeMs)=(?P<v>\d{10,13})\b"
)
# Which field gives the time the notification was posted, best first.
_POST_TIME_FIELDS = ("mCreationTimeMs", "creationTime", "postTime", "when")
_FLAGS_LINE = re.compile(r"^\s*flags=0x(?P<v>[0-9a-fA-F]+)\s*$")
_FLAG_AUTOGROUP_SUMMARY = 0x400
_AUTOGROUP_TAG, _AUTOGROUP_ID = "ranker_group", 2147483647
_BODY_CHANNEL = re.compile(r"\bchannel=(?P<v>[^\s)]+)")
_GROUP = re.compile(r"\bgroupKey=(?P<v>\S+)")
_CATEGORY = re.compile(r"\bcategory=(?P<v>\S+)")


@dataclass
class NotificationEvent:
    pkg: str | None = None
    id: int | None = None
    tag: str | None = None
    key: str | None = None
    channel: str | None = None
    importance: int | None = None
    category: str | None = None
    group_key: str | None = None
    title: str | None = None
    text: str | None = None
    big_text: str | None = None
    sub_text: str | None = None
    template: str | None = None
    flags: int | None = None
    post_time_ms: int | None = None  # when the system created the record
    update_time_ms: int | None = None  # when the app last updated it
    when_ms: int | None = None  # the app's own `when`

    def dedupe_key(self) -> tuple[object, ...]:
        return (
            self.key or (self.pkg, self.id, self.tag),
            self.post_time_ms,
            self.update_time_ms,
            self.title,
            self.text,
        )

    @property
    def event_time_ms(self) -> int:
        """When this post or update happened."""
        return self.update_time_ms or self.post_time_ms or 0

    @property
    def is_autogroup_summary(self) -> bool:
        """True for the summary Android itself adds when an app has several notifications."""
        if self.flags is not None and self.flags & _FLAG_AUTOGROUP_SUMMARY:
            return True
        return self.tag == _AUTOGROUP_TAG and self.id == _AUTOGROUP_ID


def _blocks(lines: Iterable[str]) -> Iterator[list[str]]:
    current: list[str] | None = None
    indent = 0
    for line in lines:
        if _HEADER.match(line):
            if current:
                yield current
            current = [line]
            indent = len(line) - len(line.lstrip())
            continue
        if current is None:
            continue
        stripped = line.strip()
        # A block ends when we dedent to (or above) the header level with non-record content.
        if stripped and (len(line) - len(line.lstrip())) <= indent:
            yield current
            current = None
            continue
        current.append(line)
    if current:
        yield current


def _none_if_null(value: str | None) -> str | None:
    return None if value in (None, "null", "") else value


def parse_block(block: list[str]) -> NotificationEvent:
    header = block[0]
    ev = NotificationEvent()
    for name, pattern in _FIELD.items():
        m = pattern.search(header)
        if m:
            setattr(ev, name, m.group("v"))
    ev.tag = _none_if_null(ev.tag)
    ev.id = int(ev.id) if ev.id is not None else None
    ev.importance = int(ev.importance) if ev.importance is not None else None
    times: dict[str, int] = {}
    for line in block[1:]:
        m = _EXTRA.match(line)
        if m:
            value = _none_if_null(m.group("v"))
            attr = {
                "bigText": "big_text",
                "subText": "sub_text",
                "summaryText": "sub_text",
                "infoText": "sub_text",
            }.get(m.group("name"), m.group("name"))
            if value is not None and getattr(ev, attr) is None:
                setattr(ev, attr, value)
            continue
        for tm in _TIME.finditer(line):
            value_ms = int(tm.group("v"))
            # Normalise seconds to ms. The first occurrence of each field wins.
            times.setdefault(tm.group("name"), value_ms * 1000 if value_ms < 10**12 else value_ms)
        if ev.flags is None and (fm := _FLAGS_LINE.match(line)):
            ev.flags = int(fm.group("v"), 16)
        if ev.channel is None and (cm := _BODY_CHANNEL.search(line)):
            ev.channel = cm.group("v")
        if ev.group_key is None and (gm := _GROUP.search(line)):
            ev.group_key = gm.group("v")
        if ev.category is None and (catm := _CATEGORY.search(line)):
            ev.category = _none_if_null(catm.group("v"))
    ev.post_time_ms = next((times[name] for name in _POST_TIME_FIELDS if name in times), None)
    ev.update_time_ms = times.get("mUpdateTimeMs")
    ev.when_ms = times.get("when")
    return ev


def parse_dump(
    text: str, package: str | None = None, *, keep_autogroup_summaries: bool = False
) -> list[NotificationEvent]:
    events = [parse_block(b) for b in _blocks(text.splitlines())]
    return [
        e
        for e in events
        if (package is None or e.pkg == package)
        and (keep_autogroup_summaries or not e.is_autogroup_summary)
    ]


def merge_dumps(paths: Iterable[Path], package: str | None = None) -> list[NotificationEvent]:
    """Parse several periodic dumps and return unique posts and updates in time order."""
    seen: dict[tuple[object, ...], NotificationEvent] = {}
    for path in paths:
        for ev in parse_dump(path.read_text(encoding="utf-8", errors="replace"), package):
            seen.setdefault(ev.dedupe_key(), ev)
    return sorted(seen.values(), key=lambda e: (e.event_time_ms, e.key or ""))


def to_jsonl(events: Iterable[NotificationEvent]) -> str:
    return "".join(json.dumps(asdict(e), ensure_ascii=False) + "\n" for e in events)
