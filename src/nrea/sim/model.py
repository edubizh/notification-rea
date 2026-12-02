"""Data model of the simulator: parameters, rules, scenarios and events.

Everything loads from plain dicts, which come from ``findings/sim/rules.yaml`` and
``findings/sim/scenarios/*.yaml``. A value in a rule is either a literal or a reference to a named
parameter, written ``$name`` or ``$name-1``. Parameters hold the values the evidence leaves open
(the stop day, the streak-saver hour), each with its own confidence label and evidence. A parameter
marked as a setting is the user's own choice (the reminder time): a scenario's profile may set it.

A rule may read another rule's events: it can follow them (the phone's one-hour copy of a push) or
wait until one has happened (the streak alarm after its opt-in). Rules therefore run in dependency
order, and a circle is refused when the rules load. A channel rule moves the events of the rules it
applies to onto another channel, such as the form of a channel that vibrates.

A rule that ``gives: streak_freeze`` adds a freeze to the user's count with each event. The
streak runs through the missed days that freezes cover, so a rule or channel that reads the
streak or the count runs after every rule that gives freezes. A rule that gives freezes reads only
those above it in the file.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from functools import cached_property
from typing import Any

TIMING_KINDS = (
    "daily_at",
    "after_last_session_hours",
    "after_install_minutes",
    "after_first_lesson_minutes",
    "after_each_lesson_minutes",
    "before_each_lesson_minutes",
    "follows",
)
CONDITIONS = (
    "push_permission",
    "lesson_today",
    "streak_min",
    "streak_max",
    "inactive_days_min",
    "inactive_days_max",
    "last_lesson_within_hours",
    "after_rule",
    "profile",
    "streak_frozen",
    "freezes_max",
    "weekday",
    "days_since_install_min",
)
# The conditions that read the streak or the freezes held, and so the rules that give freezes.
STREAK_CONDITIONS = frozenset({"streak_min", "streak_max", "streak_frozen", "freezes_max"})
GIFTS = ("streak_freeze",)
_PARAM_REF = re.compile(r"^\$([a-z_][a-z0-9_]*)([+-]\d+)?$")

# (parameter name, its confidence label)
Assumed = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Param:
    name: str
    value: Any
    confidence: str
    evidence: tuple[str, ...]
    note: str = ""
    setting: bool = False


@dataclass(frozen=True)
class Limit:
    """What a rule remembers of its own events: at most ``max`` of them, and a gap after each.

    ``gaps_days[n - 1]`` is the number of calendar days required after the n-th event before the
    next one. The last value repeats. The first event needs no gap.
    """

    max: Any = None
    gaps_days: tuple[Any, ...] = ()

    def gap_after(self, shown: int) -> Any:
        if not self.gaps_days:
            return 0
        return self.gaps_days[min(shown, len(self.gaps_days)) - 1]


@dataclass(frozen=True)
class Rule:
    id: str
    emits: str
    surface: str
    decided_by: str
    timing: str
    timing_value: Any
    when: Mapping[str, Any]
    platforms: tuple[str, ...]
    confidence: str
    evidence: tuple[str, ...]
    reasoning: str = ""
    limit: Limit | None = None
    gives: str = ""  # "streak_freeze": each event adds one to the freezes held

    @property
    def reads_streak(self) -> bool:
        return not STREAK_CONDITIONS.isdisjoint(self.when)

    @property
    def needs(self) -> tuple[str, ...]:
        """The rules whose events this rule reads: the ones it follows or waits for."""
        follows = tuple(self.timing_value["rules"]) if self.timing == "follows" else ()
        waits = (self.when["after_rule"]["rule"],) if "after_rule" in self.when else ()
        return follows + waits


@dataclass(frozen=True)
class Channel:
    """Moves the events of the rules it applies to onto a channel, while its conditions hold."""

    id: str
    channel: str
    applies_to: tuple[str, ...]
    when: Mapping[str, Any]
    platforms: tuple[str, ...]
    decided_by: str
    confidence: str
    evidence: tuple[str, ...]
    reasoning: str = ""


@dataclass(frozen=True)
class RuleSet:
    params: Mapping[str, Param]
    rules: tuple[Rule, ...]
    channels: tuple[Channel, ...] = ()
    freezes_start: Any = 0  # the freezes held at install: a number or a parameter

    @classmethod
    def from_dict(cls, doc: Mapping[str, Any]) -> RuleSet:
        params = {
            name: Param(
                name=name,
                value=spec["value"],
                confidence=spec["confidence"],
                evidence=tuple(spec.get("evidence", ())),
                note=spec.get("note", ""),
                setting=bool(spec.get("setting", False)),
            )
            for name, spec in (doc.get("params") or {}).items()
        }
        ruleset = cls(
            params=params,
            rules=tuple(_rule(r) for r in doc.get("rules") or ()),
            channels=tuple(_channel(c) for c in doc.get("channels") or ()),
            freezes_start=(doc.get("freezes") or {}).get("start", 0),
        )
        ruleset.resolve(ruleset.freezes_start)  # raises on an unknown parameter
        known = {rule.id for rule in ruleset.rules}
        for owner, wanted in [
            *((rule.id, rule.needs) for rule in ruleset.rules),
            *((channel.id, channel.applies_to) for channel in ruleset.channels),
        ]:
            for rule_id in wanted:
                if rule_id not in known:
                    raise ValueError(f"{owner}: unknown rule {rule_id}")
        for rule in ruleset.rules:
            for raw in _references(rule):
                ruleset.resolve(raw)  # raises on an unknown parameter
        ruleset.in_order  # raises on a circle  # noqa: B018
        return ruleset

    @cached_property
    def givers(self) -> tuple[str, ...]:
        """The rules that give freezes, in file order."""
        return tuple(rule.id for rule in self.rules if rule.gives)

    def needs(self, rule: Rule) -> tuple[str, ...]:
        """The rules whose events ``rule`` reads, among them those that give freezes."""
        if not rule.reads_streak:
            return rule.needs
        givers = self.givers[: self.givers.index(rule.id)] if rule.gives else self.givers
        return tuple(dict.fromkeys(rule.needs + givers))

    @cached_property
    def in_order(self) -> tuple[Rule, ...]:
        """The rules in file order, except that a rule comes after the rules it reads."""
        done: set[str] = set()
        order: list[Rule] = []
        pending = list(self.rules)
        while pending:
            ready = [rule for rule in pending if set(self.needs(rule)) <= done]
            if not ready:
                circle = ", ".join(rule.id for rule in pending)
                raise ValueError(f"rules that wait for each other in a circle: {circle}")
            order += ready
            done |= {rule.id for rule in ready}
            pending = [rule for rule in pending if rule.id not in done]
        return tuple(order)

    def for_rule(self, rule_id: str) -> RuleSet:
        """The rule alone, with the rules it reads (directly or not) and the channel rules on it.

        The rule's events here are those it gets among all the rules: nothing else reaches them.
        """
        by_id = {rule.id: rule for rule in self.rules}
        channels = tuple(
            replace(channel, applies_to=(rule_id,))
            for channel in self.channels
            if rule_id in channel.applies_to
        )
        kept: set[str] = set()
        pending = [rule_id]
        if any(not STREAK_CONDITIONS.isdisjoint(channel.when) for channel in channels):
            pending += self.givers
        while pending:
            current = pending.pop()
            if current not in kept:
                kept.add(current)
                pending += self.needs(by_id[current])
        rules = tuple(rule for rule in self.rules if rule.id in kept)
        return RuleSet(
            params=self.params, rules=rules, channels=channels, freezes_start=self.freezes_start
        )

    def resolve(self, raw: Any, profile: Mapping[str, Any] | None = None) -> tuple[Any, Assumed]:
        """Value of a literal or of a ``$name[+-n]`` reference, plus the parameters it used.

        A setting that the profile states takes the profile's value and is no assumption.
        """
        match = _PARAM_REF.match(raw) if isinstance(raw, str) else None
        if match is None:
            return raw, ()
        name, offset = match.group(1), match.group(2)
        if name not in self.params:
            raise ValueError(f"unknown parameter ${name}")
        param = self.params[name]
        assumed: Assumed
        if param.setting and profile is not None and name in profile:
            value, assumed = profile[name], ()
        else:
            value, assumed = param.value, ((name, param.confidence),)
        return (value + int(offset) if offset else value), assumed


def _references(rule: Rule) -> Iterator[Any]:
    """Every value of a rule that may name a parameter. Profile conditions name settings."""
    conditions = {name: value for name, value in rule.when.items() if name != "profile"}
    limit = (rule.limit.max, rule.limit.gaps_days) if rule.limit else ()
    yield from _leaves((rule.timing_value, conditions, limit))


def _leaves(value: Any) -> Iterator[Any]:
    if isinstance(value, Mapping):
        for item in value.values():
            yield from _leaves(item)
    elif isinstance(value, list | tuple):
        for item in value:
            yield from _leaves(item)
    else:
        yield value


def _conditions(owner: str, doc: Mapping[str, Any]) -> dict[str, Any]:
    when = dict(doc.get("when") or {})
    for name in when:
        if name not in CONDITIONS:
            raise ValueError(f"{owner}: unknown condition {name!r}")
    weekday = when.get("weekday")
    if isinstance(weekday, int) and not 0 <= weekday <= 6:
        raise ValueError(f"{owner}: weekday is 0 (Monday) to 6 (Sunday), not {weekday}")
    return when


def _rule(doc: Mapping[str, Any]) -> Rule:
    rule_id = doc["id"]
    at = doc["at"]
    if len(at) != 1:
        raise ValueError(f"{rule_id}: 'at' takes exactly one timing kind")
    ((timing, timing_value),) = at.items()
    if timing not in TIMING_KINDS:
        raise ValueError(f"{rule_id}: unknown timing kind {timing!r}")
    limit = doc.get("limit")
    gives = doc.get("gives", "")
    if gives and gives not in GIFTS:
        raise ValueError(f"{rule_id}: unknown value of gives: {gives!r}")
    return Rule(
        id=rule_id,
        emits=doc["emits"],
        surface=doc["surface"],
        decided_by=doc["decided_by"],
        timing=timing,
        timing_value=timing_value,
        when=_conditions(rule_id, doc),
        platforms=tuple(doc.get("platforms", ())),
        confidence=doc["confidence"],
        evidence=tuple(doc.get("evidence", ())),
        reasoning=doc.get("reasoning", ""),
        limit=Limit(max=limit.get("max"), gaps_days=tuple(limit.get("gaps_days", ())))
        if limit
        else None,
        gives=gives,
    )


def _channel(doc: Mapping[str, Any]) -> Channel:
    return Channel(
        id=doc["id"],
        channel=doc["channel"],
        applies_to=tuple(doc["applies_to"]),
        when=_conditions(doc["id"], doc),
        platforms=tuple(doc.get("platforms", ())),
        decided_by=doc["decided_by"],
        confidence=doc["confidence"],
        evidence=tuple(doc.get("evidence", ())),
        reasoning=doc.get("reasoning", ""),
    )


@dataclass(frozen=True)
class Scenario:
    """A synthetic user: who they are and what they do, in their own local time."""

    id: str
    title: str
    platform: str
    start: date
    days: int
    installed_at: datetime
    lessons: tuple[datetime, ...]
    profile: Mapping[str, Any]
    description: str = ""

    @property
    def end(self) -> datetime:
        return datetime.combine(self.start + timedelta(days=self.days), time.min)

    def day_of(self, at: datetime) -> int:
        return (at.date() - self.start).days

    @classmethod
    def from_dict(cls, doc: Mapping[str, Any]) -> Scenario:
        start = doc["start"] if isinstance(doc["start"], date) else date.fromisoformat(doc["start"])
        lessons: list[datetime] = []
        for entry in doc.get("lessons") or ():
            first, last = entry["days"] if "days" in entry else (entry["day"], entry["day"])
            at = time.fromisoformat(entry["at"])
            lessons += [
                datetime.combine(start + timedelta(days=d), at) for d in range(first, last + 1)
            ]
        return cls(
            id=doc["id"],
            title=doc["title"],
            platform=doc["platform"],
            start=start,
            days=doc["days"],
            installed_at=datetime.combine(start, time.fromisoformat(doc["install_at"])),
            lessons=tuple(sorted(lessons)),
            profile=dict(doc.get("profile") or {}),
            description=doc.get("description", ""),
        )


@dataclass(frozen=True)
class Event:
    """One line of the timeline: something the user did, or something the product sent or asked."""

    at: datetime
    day: int
    kind: str  # user | notification | ask
    emits: str  # install | lesson | an N- id | an A- id
    surface: str = ""
    decided_by: str = ""
    rule: str = ""
    confidence: str = ""
    evidence: tuple[str, ...] = ()
    assumes: Assumed = ()
    channel: str = ""  # set by a channel rule, such as the form of a channel that vibrates
    channel_rule: str = ""
