"""Data model of the simulator: parameters, rules, scenarios and events.

Everything loads from plain dicts, which come from ``findings/sim/rules.yaml`` and
``findings/sim/scenarios/*.yaml``. A value in a rule is either a literal or a reference to a named
parameter, written ``$name`` or ``$name-1``. Parameters hold the values the evidence leaves open
(the stop day, the streak-saver hour), each with its own confidence label and evidence.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

TIMING_KINDS = (
    "daily_at",
    "after_last_session_hours",
    "after_install_minutes",
    "after_first_lesson_minutes",
)
CONDITIONS = (
    "push_permission",
    "lesson_today",
    "streak_min",
    "inactive_days_min",
    "inactive_days_max",
    "profile",
)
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


@dataclass(frozen=True)
class RuleSet:
    params: Mapping[str, Param]
    rules: tuple[Rule, ...]

    @classmethod
    def from_dict(cls, doc: Mapping[str, Any]) -> RuleSet:
        params = {
            name: Param(
                name=name,
                value=spec["value"],
                confidence=spec["confidence"],
                evidence=tuple(spec.get("evidence", ())),
                note=spec.get("note", ""),
            )
            for name, spec in (doc.get("params") or {}).items()
        }
        ruleset = cls(params=params, rules=tuple(_rule(r) for r in doc.get("rules") or ()))
        for rule in ruleset.rules:
            for raw in (rule.timing_value, *rule.when.values()):
                ruleset.resolve(raw)  # raises on an unknown parameter
        return ruleset

    def resolve(self, raw: Any) -> tuple[Any, Assumed]:
        """Value of a literal or of a ``$name[+-n]`` reference, plus the parameters it used."""
        match = _PARAM_REF.match(raw) if isinstance(raw, str) else None
        if match is None:
            return raw, ()
        name, offset = match.group(1), match.group(2)
        if name not in self.params:
            raise ValueError(f"unknown parameter ${name}")
        param = self.params[name]
        value = param.value + int(offset) if offset else param.value
        return value, ((name, param.confidence),)


def _rule(doc: Mapping[str, Any]) -> Rule:
    rule_id = doc["id"]
    at = doc["at"]
    if len(at) != 1:
        raise ValueError(f"{rule_id}: 'at' takes exactly one timing kind")
    ((timing, timing_value),) = at.items()
    if timing not in TIMING_KINDS:
        raise ValueError(f"{rule_id}: unknown timing kind {timing!r}")
    when = dict(doc.get("when") or {})
    for name in when:
        if name not in CONDITIONS:
            raise ValueError(f"{rule_id}: unknown condition {name!r}")
    return Rule(
        id=rule_id,
        emits=doc["emits"],
        surface=doc["surface"],
        decided_by=doc["decided_by"],
        timing=timing,
        timing_value=timing_value,
        when=when,
        platforms=tuple(doc.get("platforms", ())),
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
