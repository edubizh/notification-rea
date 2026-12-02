"""Where in a user's lifecycle each rule fires (deliverable D3).

Every scenario is replayed, and each event is filed under the lifecycle state of the day it falls
on. The result is drawn as a Mermaid state diagram and listed as a table. Both are generated, so
the lifecycle model cannot drift away from the rules and the transcripts.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.model import Event, Scenario
from nrea.sim.state import AT_RISK_MAU_DAYS, AT_RISK_WAU_DAYS
from nrea.sim.transcript import day_ranges, day_state

# state id -> (label in the diagram, meaning, the stage name used in docs/00-mission.md)
STATES: Mapping[str, tuple[str, str, str]] = {
    "new": ("New", "First active day ever", "onboarding, new"),
    "current": ("Current", "Active today and in the past week", "active"),
    "at_risk_wau": (
        "At-risk WAU",
        f"Inactive, days 1 to {AT_RISK_WAU_DAYS}",
        "streak at risk, then lapsing",
    ),
    "at_risk_mau": (
        "At-risk MAU",
        f"Inactive, days {AT_RISK_WAU_DAYS + 1} to {AT_RISK_MAU_DAYS}",
        "lapsed",
    ),
    "dormant": ("Dormant", f"Inactive, day {AT_RISK_MAU_DAYS + 1} on", "churned"),
    "reactivated": (
        "Reactivated",
        f"Active again after {AT_RISK_WAU_DAYS + 1} to {AT_RISK_MAU_DAYS} days",
        "back",
    ),
    "resurrected": (
        "Resurrected",
        f"Active again after {AT_RISK_MAU_DAYS + 1} days or more",
        "resurrected",
    ),
}

# The transitions follow from the state definitions. The label is what the user does.
TRANSITIONS = (
    ("[*]", "new", "installs"),
    ("new", "current", "practices the next day"),
    ("new", "at_risk_wau", "misses a day"),
    ("current", "at_risk_wau", "misses a day"),
    ("at_risk_wau", "current", f"practices within {AT_RISK_WAU_DAYS} days"),
    ("at_risk_wau", "at_risk_mau", f"day {AT_RISK_WAU_DAYS + 1} without practice"),
    ("at_risk_mau", "reactivated", "practices"),
    ("at_risk_mau", "dormant", f"day {AT_RISK_MAU_DAYS + 1} without practice"),
    ("dormant", "resurrected", "practices"),
    ("reactivated", "current", "keeps practicing"),
    ("reactivated", "at_risk_wau", "misses a day"),
    ("resurrected", "current", "keeps practicing"),
    ("resurrected", "at_risk_wau", "misses a day"),
)


@dataclass(frozen=True)
class Firing:
    """One rule firing in one lifecycle state, across all scenarios."""

    state: str
    emits: str
    rule: str
    confidence: str
    evidence: tuple[str, ...]
    inactive_days: tuple[int, ...]  # 0 means the day ended active
    scenarios: tuple[str, ...]

    @property
    def when(self) -> str:
        if self.state == "new":
            return "on the first day"
        away = [d for d in self.inactive_days if d > 0]
        parts = []
        if 0 in self.inactive_days:
            parts.append("on a day the user practices")
        if away:
            parts.append(f"on inactive day{'s' if len(away) > 1 else ''} {day_ranges(away)}")
        return " and ".join(parts)


def firings(runs: Iterable[tuple[Scenario, Sequence[Event]]]) -> list[Firing]:
    """File every sent or asked event under the end-of-day state of its day."""
    days: dict[tuple[str, str], set[int]] = defaultdict(set)
    seen_in: dict[tuple[str, str], set[str]] = defaultdict(set)
    first: dict[tuple[str, str], Event] = {}
    for scenario, events in runs:
        for event in events:
            if event.kind == "user":
                continue
            state, inactive, _ = day_state(scenario, event.day)
            key = (state, event.rule)
            days[key].add(inactive)
            seen_in[key].add(scenario.id)
            first.setdefault(key, event)
    order = list(STATES)
    return [
        Firing(
            state=state,
            emits=first[(state, rule)].emits,
            rule=rule,
            confidence=first[(state, rule)].confidence,
            evidence=first[(state, rule)].evidence,
            inactive_days=tuple(sorted(days[(state, rule)])),
            scenarios=tuple(sorted(seen_in[(state, rule)])),
        )
        # Within a state: by how long the user has been away, then by time of day.
        for state, rule in sorted(
            first,
            key=lambda key: (order.index(key[0]), min(days[key]), first[key].at.time(), key[1]),
        )
    ]


def mermaid(found: Sequence[Firing]) -> str:
    lines = ["stateDiagram-v2"]
    lines += [
        f'    state "{label}: {meaning}" as {state}'
        for state, (label, meaning, _) in STATES.items()
    ]
    lines += [f"    {source} --> {target}: {label}" for source, target, label in TRANSITIONS]
    for state in STATES:
        here = [f for f in found if f.state == state]
        if here:
            lines.append(f"    note right of {state}: {_note(here)}")
    return "\n".join(lines) + "\n"


def _note(here: Sequence[Firing], per_line: int = 3) -> str:
    """What fires in a state as one line of the diagram. Ids that fire on the same days share a
    group, and Mermaid breaks the text at each <br/>, so the source stays one line per state."""
    groups: dict[str, list[str]] = defaultdict(list)
    for firing in _one_per_id(here):
        groups[firing.when].append(firing.emits)
    return "<br/>".join(
        ",<br/>".join(", ".join(ids[i : i + per_line]) for i in range(0, len(ids), per_line))
        + f" {when}"
        for when, ids in groups.items()
    )


def _one_per_id(here: Sequence[Firing]) -> list[Firing]:
    """Rules that emit the same id in one state share a note line, over the days of all of them."""
    merged: dict[str, Firing] = {}
    for firing in here:
        seen = merged.get(firing.emits)
        if seen is not None:
            days = tuple(sorted({*seen.inactive_days, *firing.inactive_days}))
            firing = replace(seen, inactive_days=days)
        merged[firing.emits] = firing
    return list(merged.values())


def render_lifecycle(paths: RepoPaths) -> str:
    """The whole of ``findings/flows/lifecycle.md``."""
    found = firings(files.simulate_all(paths))
    names = files.catalog_names(paths)
    out = [
        "# Lifecycle flow model (D3)",
        "",
        "Question: Q-070. Generated by `uv run nrea sim lifecycle --write` from "
        "`findings/sim/rules.yaml` and the scenarios in `findings/sim/scenarios/`. "
        "Do not edit it by hand.",
        "",
        "It shows where in a user's lifecycle each reconstructed rule fires. Every scenario is "
        "replayed, and each event is filed under the state of the day it falls on. A rule that "
        "no scenario exercises does not appear. The labels and evidence ids are those of the "
        "rules. What the rules cover so far, and what they leave out, is in "
        "`findings/sim/README.md`.",
        "",
        "## States",
        "",
        "The states are Duolingo's own growth-model states [published: EV-0019]. The last "
        "column maps them to the stage names of `docs/00-mission.md`.",
        "",
        "| State | Meaning | Stage |",
        "|---|---|---|",
    ]
    out += [f"| {state} | {meaning} | {stage} |" for state, (_, meaning, stage) in STATES.items()]
    out += [
        "",
        "## Diagram",
        "",
        "A transition's label is what the user does. The transitions follow from the state "
        "definitions [published: EV-0019]. The notes list what fires in a state.",
        "",
        "```mermaid",
        mermaid(found).rstrip("\n"),
        "```",
        "",
        "## What fires in each state",
        "",
        "| State | Event | When | Label | Evidence | Rule | Scenarios |",
        "|---|---|---|---|---|---|---|",
    ]
    for state in STATES:
        here = [f for f in found if f.state == state]
        if not here:
            out.append(f"| {state} | nothing fires | | | | | |")
        for f in here:
            name = f"{f.emits} {names[f.emits]}" if f.emits in names else f.emits
            out.append(
                f"| {state} | {name} | {f.when} | {f.confidence} | {', '.join(f.evidence)} "
                f"| {f.rule} | {', '.join(f.scenarios)} |"
            )
    return "\n".join(out) + "\n"
