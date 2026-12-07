"""Run the rules over every combination of a matrix of profile dimensions (Q-056).

A *dimension* is a profile key with the values it can take: a setting, the phone, an experiment arm,
or a value the server computes for each user. A *combination* gives every dimension one value. The
matrix also lists the combinations that cannot exist, with the evidence for each.

The simulator does not run the combinations one by one. It gives the engine a profile that holds
values only for the dimensions chosen so far. When a run reads a dimension that has no value yet,
the run stops and starts again once for each of that dimension's values. A run that finishes has
read only some dimensions, and the engine is deterministic, so its events hold for every value of
the others. Each finished run therefore stands for a *cube*: one set of values per dimension, which
means every combination that takes one of those values on every dimension. The finished runs' cubes
cover every combination exactly once.

Each rule runs alone, with the rules it reads and its channel rules (``RuleSet.for_rule``), which
keeps the runs few. Two combinations get the same transcript exactly when every rule gives them the
same events, so intersecting the rules' cubes groups the combinations by transcript.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cached_property
from itertools import combinations
from typing import Any

from nrea.sim.engine import simulate
from nrea.sim.model import Event, RuleSet, Scenario
from nrea.sim.transcript import day_ranges

# One set of values per dimension, in the matrix's order.
Cube = tuple[frozenset[Any], ...]

# Where a notification shows in the shade: a push from the server, or one the phone posts itself.
SHOWN = frozenset({"push", "local"})

_USER = {"android": "an Android user", "ios": "an iOS user", "web": "a web user"}


@dataclass(frozen=True)
class Dimension:
    key: str
    values: tuple[Any, ...]
    means: str = ""


@dataclass(frozen=True)
class Exclusion:
    """Combinations that cannot exist: those with one of the listed values on every listed key."""

    when: Mapping[str, tuple[Any, ...]]
    why: str = ""
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class Timeline:
    """A scenario whose lessons the matrix replays. The scenario's own profile is not used."""

    scenario: str
    title: str


@dataclass(frozen=True)
class Matrix:
    platform: str
    dimensions: tuple[Dimension, ...]
    excluded: tuple[Exclusion, ...] = ()
    timelines: tuple[Timeline, ...] = ()

    @classmethod
    def from_dict(cls, doc: Mapping[str, Any]) -> Matrix:
        dimensions = tuple(
            Dimension(key=key, values=tuple(spec["values"]), means=spec.get("means", ""))
            for key, spec in doc["dimensions"].items()
        )
        known = {dimension.key: dimension.values for dimension in dimensions}
        excluded = []
        for entry in doc.get("excluded") or ():
            when: dict[str, tuple[Any, ...]] = {}
            for key, raw in entry["when"].items():
                if key not in known:
                    raise ValueError(f"excluded: unknown dimension {key}")
                when[key] = tuple(raw) if isinstance(raw, list) else (raw,)
                for value in when[key]:
                    if value not in known[key]:
                        raise ValueError(f"excluded: {value!r} is not a value of {key}")
            excluded.append(
                Exclusion(
                    when=when, why=entry.get("why", ""), evidence=tuple(entry.get("evidence", ()))
                )
            )
        return cls(
            platform=doc["platform"],
            dimensions=dimensions,
            excluded=tuple(excluded),
            timelines=tuple(
                Timeline(scenario=t["scenario"], title=t["title"])
                for t in doc.get("timelines") or ()
            ),
        )

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(dimension.key for dimension in self.dimensions)

    @property
    def total(self) -> int:
        """How many combinations there are, possible or not."""
        return math.prod(len(dimension.values) for dimension in self.dimensions)

    def cube(self, chosen: Mapping[str, Any]) -> Cube:
        """The combinations that take the chosen values. A dimension not chosen may take any."""
        return tuple(
            frozenset([chosen[d.key]]) if d.key in chosen else frozenset(d.values)
            for d in self.dimensions
        )

    @cached_property
    def excluded_cubes(self) -> tuple[Cube, ...]:
        return tuple(
            tuple(frozenset(exclusion.when.get(d.key, d.values)) for d in self.dimensions)
            for exclusion in self.excluded
        )

    @cached_property
    def possible(self) -> tuple[Cube, ...]:
        """Every combination that can exist, as cubes that do not overlap."""
        cubes = [self.cube({})]
        for hole in self.excluded_cubes:
            cubes = [piece for cube in cubes for piece in subtract(cube, hole)]
        return tuple(cubes)

    def count(self, cube: Cube) -> int:
        """How many of the cube's combinations can exist."""
        return sum(size(piece) for possible in self.possible if (piece := meet(cube, possible)))

    def allows(self, combination: Mapping[str, Any]) -> bool:
        """Whether a combination, with a value for every dimension, can exist."""
        return self.count(self.cube(combination)) == 1


def size(cube: Cube) -> int:
    return math.prod(len(values) for values in cube)


def meet(a: Cube, b: Cube) -> Cube | None:
    """The combinations in both cubes, or None when there are none."""
    # Most pairs share nothing in some dimension: find it before building any set.
    if any(x.isdisjoint(y) for x, y in zip(a, b, strict=True)):
        return None
    return tuple(x & y for x, y in zip(a, b, strict=True))


def subtract(cube: Cube, hole: Cube) -> list[Cube]:
    """The combinations of ``cube`` outside ``hole``, as cubes that do not overlap."""
    if meet(cube, hole) is None:
        return [cube]
    pieces: list[Cube] = []
    rest = list(cube)
    for i, removed in enumerate(hole):
        if outside := rest[i] - removed:
            pieces.append((*rest[:i], outside, *rest[i + 1 :]))
            rest[i] = rest[i] & removed
    return pieces


def merge(cubes: Iterable[Cube]) -> list[Cube]:
    """The same combinations in fewer cubes: cubes alike in every dimension but one become one."""
    current = list(dict.fromkeys(cubes))
    if len(current) < 2:
        return current
    # Two cubes can join only along a dimension in which the cubes differ at all.
    first = current[0]
    differing = [i for i in range(len(first)) if any(cube[i] != first[i] for cube in current)]
    changed = True
    while changed:
        changed = False
        for i in differing:
            joined: dict[Cube, frozenset[Any]] = {}
            for cube in current:
                others = cube[:i] + cube[i + 1 :]
                joined[others] = joined.get(others, frozenset()) | cube[i]
            if len(joined) < len(current):
                current = [(*others[:i], values, *others[i:]) for others, values in joined.items()]
                changed = True
    return current


class _Unset(Exception):
    """A run read a dimension that has no value yet."""

    def __init__(self, key: str) -> None:
        super().__init__(key)
        self.key = key


class _Profile(Mapping[str, Any]):
    """A profile with values for the dimensions chosen so far.

    It holds every dimension and nothing else. Reading a dimension that has no value yet stops the
    run. It cannot be listed or counted, so no run can depend on a dimension it did not read.
    """

    def __init__(self, keys: frozenset[str], chosen: Mapping[str, Any]) -> None:
        self._keys = keys
        self._chosen = chosen

    def __getitem__(self, key: str) -> Any:
        if key in self._chosen:
            return self._chosen[key]
        if key in self._keys:
            raise _Unset(key)
        raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        return key in self._keys

    def __iter__(self) -> Iterator[str]:
        raise TypeError("a matrix profile cannot be listed")

    def __len__(self) -> int:
        raise TypeError("a matrix profile cannot be counted")


def outcomes(
    scenario: Scenario, ruleset: RuleSet, matrix: Matrix
) -> list[tuple[Cube, list[Event]]]:
    """Every way the rules run over the matrix: the combinations of each run, and its events."""
    keys = frozenset(matrix.keys)
    values = {dimension.key: dimension.values for dimension in matrix.dimensions}
    found: list[tuple[Cube, list[Event]]] = []
    pending: list[dict[str, Any]] = [{}]
    while pending:
        chosen = pending.pop()
        try:
            events = simulate(replace(scenario, profile=_Profile(keys, chosen)), ruleset)
        except _Unset as unset:
            pending += [{**chosen, unset.key: value} for value in reversed(values[unset.key])]
        else:
            found.append((matrix.cube(chosen), events))
    return found


@dataclass(frozen=True)
class Variant:
    """One list of events that a rule gives, and the combinations that get it.

    The cubes of a rule's variants cover every combination once, possible or not.
    """

    events: tuple[Event, ...]
    cubes: tuple[Cube, ...]

    @property
    def shown(self) -> int:
        """How many of its events show as a notification."""
        return sum(event.surface in SHOWN for event in self.events)


def variants(
    scenario: Scenario, ruleset: RuleSet, matrix: Matrix, rule_id: str
) -> tuple[Variant, ...]:
    """The rule's different lists of events over the matrix, in the order they were found."""
    found: dict[tuple[Event, ...], list[Cube]] = {}
    for cube, events in outcomes(scenario, ruleset.for_rule(rule_id), matrix):
        found.setdefault(tuple(e for e in events if e.rule == rule_id), []).append(cube)
    return tuple(
        Variant(events=events, cubes=tuple(merge(cubes))) for events, cubes in found.items()
    )


@dataclass(frozen=True)
class Reading:
    """One timeline, rule by rule: what each rule gives every combination of the matrix."""

    scenario: Scenario
    variants: Mapping[str, tuple[Variant, ...]]  # by rule id, in the order of the rules file


def read(scenario: Scenario, ruleset: RuleSet, matrix: Matrix) -> Reading:
    """The scenario's lessons, replayed on the matrix's platform for every combination."""
    scenario = replace(scenario, platform=matrix.platform)
    return Reading(
        scenario=scenario,
        variants={
            rule.id: variants(scenario, ruleset, matrix, rule.id)
            for rule in ruleset.rules
            if not rule.platforms or matrix.platform in rule.platforms
        },
    )


def changes(found: Sequence[Variant], matrix: Matrix) -> tuple[str, ...]:
    """The dimensions that change a rule's events.

    A dimension changes them when two combinations that can exist, and differ in that dimension
    alone, get different events. The cells below are the variants' cubes cut to what can exist; they
    do not overlap, so two cells that share values on every other dimension hold such a pair.
    """
    cells = [
        (piece, n)
        for n, variant in enumerate(found)
        for cube in variant.cubes
        for possible in matrix.possible
        if (piece := meet(cube, possible))
    ]
    return tuple(
        dimension.key
        for i, dimension in enumerate(matrix.dimensions)
        if any(
            n != m and all(j == i or a[j] & b[j] for j in range(len(a)))
            for (a, n), (b, m) in combinations(cells, 2)
        )
    )


def transcripts(reading: Reading, matrix: Matrix) -> dict[tuple[int, ...], list[Cube]]:
    """The combinations that can exist, grouped by transcript.

    A transcript is named by the variant each rule gives it, in the order of ``reading.variants``.
    """
    # The dimensions each rule's variants tell apart. Elsewhere every variant takes every value,
    # so a cube splits the same way wherever it agrees on these.
    reads = {
        rule_id: [
            i
            for i, dimension in enumerate(matrix.dimensions)
            if any(len(c[i]) < len(dimension.values) for v in found for c in v.cubes)
        ]
        for rule_id, found in reading.variants.items()
    }
    order = _fewest_new_dimensions_first(reads)
    grouped: dict[tuple[int, ...], list[Cube]] = {(): list(matrix.possible)}
    for rule_id in order:
        found, read = reading.variants[rule_id], reads[rule_id]
        splits: dict[Cube, list[tuple[int, Cube]]] = {}
        split: dict[tuple[int, ...], list[Cube]] = {}
        cut: set[tuple[int, ...]] = set()  # the groups that got a piece smaller than its cube
        for picked, cubes in grouped.items():
            for cube in cubes:
                key = tuple(cube[i] for i in read)
                if key not in splits:
                    splits[key] = [
                        (n, part)
                        for n, variant in enumerate(found)
                        for other in variant.cubes
                        if (part := meet(key, tuple(other[i] for i in read))) is not None
                    ]
                for n, part in splits[key]:
                    if part == key:  # the whole cube gets this variant
                        split.setdefault((*picked, n), []).append(cube)
                        continue
                    piece = list(cube)
                    for i, values in zip(read, part, strict=True):
                        piece[i] = values
                    split.setdefault((*picked, n), []).append(tuple(piece))
                    cut.add((*picked, n))
        # Pieces of one group that differ in one dimension join again, so the pieces stay few. A
        # group that took only whole cubes holds some of the cubes of a group that was joined
        # before, and no two of those can join.
        grouped = {
            picked: merge(cubes) if picked in cut else cubes for picked, cubes in split.items()
        }
    # Each name back into the order of ``reading.variants``.
    place = [order.index(rule_id) for rule_id in reading.variants]
    return {tuple(picked[n] for n in place): cubes for picked, cubes in grouped.items()}


def _fewest_new_dimensions_first(reads: Mapping[str, Sequence[int]]) -> list[str]:
    """The rules in the order in which to split by them.

    The groups are the same in any order. The work is not: every later rule visits every piece, so
    a rule that tells apart a dimension no earlier rule did, and so multiplies the pieces, comes as
    late as it can. At a tie the rules keep their order.
    """
    seen: set[int] = set()
    order: list[str] = []
    pending = list(reads)
    while pending:
        rule_id = min(pending, key=lambda candidate: len(set(reads[candidate]) - seen))
        seen.update(reads[rule_id])
        order.append(rule_id)
        pending.remove(rule_id)
    return order


# Reading it out


def describe(cube: Cube, matrix: Matrix) -> str:
    """'push_permission on; maker samsung, google or motorola', or 'every combination'."""
    parts = []
    for values, dimension in zip(cube, matrix.dimensions, strict=True):
        if len(values) < len(dimension.values):
            shown = [_show(value) for value in dimension.values if value in values]
            listed = shown[0] if len(shown) == 1 else f"{', '.join(shown[:-1])} or {shown[-1]}"
            parts.append(f"{dimension.key} {listed}")
    return "; ".join(parts) or "every combination"


def describe_events(events: Sequence[Event]) -> str:
    """'07:40 on days 1-2, 4<br>haptic (R-H): 19:30 on day 3': the days at each time, by channel."""
    by_channel: dict[tuple[str, str], dict[str, list[int]]] = {}
    for event in events:
        times = by_channel.setdefault((event.channel, event.channel_rule), {})
        times.setdefault(f"{event.at:%H:%M}", []).append(event.day)
    parts = []
    for (channel, channel_rule), times in by_channel.items():
        listed = "; ".join(f"{clock} {_on_days(days)}" for clock, days in times.items())
        parts.append(f"{channel} ({channel_rule}): {listed}" if channel else listed)
    return "<br>".join(parts)


def _show(value: Any) -> str:
    return ("on" if value else "off") if isinstance(value, bool) else str(value)


def _on_days(days: Sequence[int]) -> str:
    return f"on day{'s' if len(set(days)) > 1 else ''} {day_ranges(days)}"


def conditions(cubes: Iterable[Cube], matrix: Matrix) -> list[Cube]:
    """The possible combinations of the cubes, in as few cubes as this finds.

    The cubes are merged, then each is left open on every dimension where opening it adds no
    possible combination from outside the set: the combinations that cannot exist may be read
    either way. A cube inside another one is then left out. The result may hold combinations that
    cannot exist, but its possible ones are exactly those of the cubes.
    """
    within_set = [
        piece for cube in cubes for possible in matrix.possible if (piece := meet(cube, possible))
    ]

    def only_the_set(cube: Cube) -> bool:
        inside = sum(size(piece) for other in within_set if (piece := meet(cube, other)))
        return inside == matrix.count(cube)

    opened = []
    for cube in merge(within_set):
        for i, dimension in enumerate(matrix.dimensions):
            wider = (*cube[:i], frozenset(dimension.values), *cube[i + 1 :])
            if only_the_set(wider):
                cube = wider
        opened.append(cube)
    unique = list(dict.fromkeys(opened))
    return [c for c in unique if not any(c != o and _within(c, o) for o in unique)]


def _when(cubes: Iterable[Cube], matrix: Matrix) -> str:
    return "<br>or ".join(describe(cube, matrix) for cube in conditions(cubes, matrix))


def _within(inner: Cube, outer: Cube) -> bool:
    return all(a <= b for a, b in zip(inner, outer, strict=True))


def document(matrix: Matrix, ruleset: RuleSet, scenarios: Mapping[str, Scenario]) -> str:
    """The whole of ``findings/longitudinal/matrix.md``."""
    sections = [
        (timeline, read(scenarios[timeline.scenario], ruleset, matrix))
        for timeline in matrix.timelines
    ]
    possible = sum(size(cube) for cube in matrix.possible)
    out = [
        "# The combination matrix",
        "",
        "Question: Q-056. Generated by `uv run nrea sim matrix --write` from "
        "`findings/sim/matrix.yaml` and `findings/sim/rules.yaml`. Do not edit it by hand.",
        "",
        f"Each timeline below is a scenario's lessons, replayed as {_USER[matrix.platform]} once "
        "for every combination of the dimensions that can exist. A combination stands for a user: "
        "their settings, their phone, their experiment arms and the values the server computes "
        "for them. Two combinations get the same transcript when they get the same events at the "
        "same times, on the same surfaces and channels, from the same rules.",
        "",
        "Every event is simulated, not observed. Its label and evidence ids are those of its rule "
        "in `findings/sim/rules.yaml`. The counts are exact: the simulator runs a rule again only "
        "when a dimension that the rule read takes another value. They count combinations, not "
        "users. Each value has the same weight here, and nothing in this file says how many users "
        "have it.",
        "",
        "## Dimensions",
        "",
        "| Dimension | Values | What it stands for |",
        "|---|---|---|",
    ]
    out += [
        f"| {d.key} | {', '.join(_show(v) for v in d.values)} | {d.means} |"
        for d in matrix.dimensions
    ]
    out += ["", f"There are {matrix.total:,} combinations, and {possible:,} of them can exist."]
    if matrix.excluded:
        out += [
            "These cannot:",
            "",
            "| Combination | Why it cannot exist | Evidence |",
            "|---|---|---|",
        ]
        out += [
            f"| {describe(cube, matrix)} | {exclusion.why} | {', '.join(exclusion.evidence)} |"
            for cube, exclusion in zip(matrix.excluded_cubes, matrix.excluded, strict=True)
        ]
    summaries = [_summary(reading, matrix) for _, reading in sections]
    out += [
        "",
        "## Summary",
        "",
        "Notifications shown counts the events on the push and local surfaces that one user gets "
        "over the whole timeline, from the combination that gets the fewest to the one that gets "
        "the most.",
        "",
        "| Timeline | Days | Distinct transcripts | Dimensions that change it "
        "| Notifications shown |",
        "|---|---|---|---|---|",
    ]
    for (timeline, reading), summary in zip(sections, summaries, strict=True):
        out.append(
            f"| [{timeline.scenario}](#{timeline.scenario}) | {reading.scenario.days} "
            f"| {len(summary.groups):,} | {len(summary.changed_by)} of {len(matrix.dimensions)} "
            f"| {summary.fewest} to {summary.most} |"
        )
    for (timeline, reading), summary in zip(sections, summaries, strict=True):
        out += _section(timeline, reading, summary, matrix)
    return "\n".join(out).rstrip("\n") + "\n"


@dataclass(frozen=True)
class _Summary:
    groups: dict[tuple[int, ...], list[Cube]]
    changed_by: dict[str, list[str]]  # by dimension: the rules it changes
    shown: dict[tuple[int, ...], int]  # by transcript
    fewest: int
    most: int

    def showing(self, count: int) -> list[Cube]:
        """The combinations whose transcript shows this many notifications."""
        return [
            cube for picked, n in self.shown.items() if n == count for cube in self.groups[picked]
        ]


def _summary(reading: Reading, matrix: Matrix) -> _Summary:
    groups = transcripts(reading, matrix)
    per_rule = list(reading.variants.values())
    shown = {
        picked: sum(found[n].shown for found, n in zip(per_rule, picked, strict=True))
        for picked in groups
    }
    rule_changes = {rule_id: changes(found, matrix) for rule_id, found in reading.variants.items()}
    changed_by: dict[str, list[str]] = {}
    for dimension in matrix.dimensions:
        rules = [rule_id for rule_id, keys in rule_changes.items() if dimension.key in keys]
        if rules:
            changed_by[dimension.key] = rules
    return _Summary(
        groups=groups,
        changed_by=changed_by,
        shown=shown,
        fewest=min(shown.values()),
        most=max(shown.values()),
    )


def _section(timeline: Timeline, reading: Reading, summary: _Summary, matrix: Matrix) -> list[str]:
    scenario = reading.scenario
    lessons = "; ".join(
        f"{clock} {_on_days(days)}" for clock, days in _lesson_days(scenario).items()
    )
    out = [
        "",
        f"## {timeline.scenario}",
        "",
        f"{timeline.title}. Install on day 0 at {scenario.installed_at:%H:%M}, "
        f"{scenario.days} days. Lessons: {lessons or 'none'}.",
        "",
        f"The combinations that can exist get {len(summary.groups):,} different transcripts. "
        f"Depending on the combination, a user is shown from {summary.fewest} to {summary.most} "
        f"notifications over the {scenario.days} days.",
        "",
        "### What changes it",
        "",
        "| Dimension | The rules it changes |",
        "|---|---|",
    ]
    out += [f"| {key} | {', '.join(rules)} |" for key, rules in summary.changed_by.items()]
    unchanged = [key for key in matrix.keys if key not in summary.changed_by]
    if unchanged:
        out += ["", f"Nothing on this timeline changes with {_listing(unchanged)}."]
    rows, silent = [], []
    for rule_id, found in reading.variants.items():
        fired = [v for v in found if v.events and any(matrix.count(c) for c in v.cubes)]
        if not fired:
            silent.append(rule_id)
        for variant in fired:
            rows.append(
                f"| {rule_id} | {variant.events[0].surface} | {len(variant.events)} "
                f"| {describe_events(variant.events)} | {_when(variant.cubes, matrix)} |"
            )
    out += [
        "",
        "### Rule by rule",
        "",
        "Each row is one list of events that a rule gives, and the combinations that get it. A "
        "rule gives nothing to the combinations its rows leave out.",
    ]
    if silent:
        out += ["", f"No combination gets anything from {_listing(silent)}."]
    out += [
        "",
        "| Rule | Surface | Events | Times and days | When |",
        "|---|---|---|---|---|",
        *rows,
    ]
    out += [
        "",
        "### The most and the fewest notifications",
        "",
        "| | Notifications shown | When |",
        "|---|---|---|",
        f"| Most | {summary.most} | {_when(summary.showing(summary.most), matrix)} |",
        f"| Fewest | {summary.fewest} | {_when(summary.showing(summary.fewest), matrix)} |",
    ]
    return out


def _lesson_days(scenario: Scenario) -> dict[str, list[int]]:
    days: dict[str, list[int]] = {}
    for lesson in scenario.lessons:
        days.setdefault(f"{lesson:%H:%M}", []).append(scenario.day_of(lesson))
    return days


def _listing(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} or {items[-1]}"
