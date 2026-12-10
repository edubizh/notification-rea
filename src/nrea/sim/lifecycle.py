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


# A state with no rule is a gap in the rules, not a finding about the product. This section says
# what is known about those states and has no rule (Q-080).
LEFT_OUT = (
    "## What the model leaves out",
    "",
    "A state with no rule is a gap in the rules. It does not say that Duolingo sends or shows "
    "nothing there.",
    "",
    "- **On a return (reactivated, resurrected).** No rule fires on the day a user comes back. "
    'On our two installs, offline, an open after days away brought a screen of its own: "Am I '
    'dreaming? You came back!" 31 days after the lesson on one [observed: EV-0147], and '
    '"Welcome back!" followed by the profile ask 14.7 days after the sign-up on the other '
    "[observed: EV-0150]. The open also started the icon's week again, which the icon rule "
    "covers. The "
    "app's code lists push types for a lapse and a return (`reactivation`, `resurrection`, "
    "`continuous_resurrection`, `comeback_boost` and others) [confirmed: EV-0069, EV-0080]; "
    "when the server sends them was not seen, so they have no rule. The free streak freeze at "
    "app open needs a streak of at least 1 in the code [confirmed: EV-0152], so its rules do "
    "not fire at the first lesson after a lost streak. And no scenario practices again after "
    "30 days or more, so none reaches `resurrected`.",
    "- **After the stop (at-risk MAU, dormant).** Duolingo's retention lead describes a weekly "
    "progress email in the first weeks, campaigns tied to the seasons of the year, and prompts "
    "to a user's friends to bring them back [published: EV-0050]. Only the email has a rule, "
    "with placeholder days. No push or email was received by us in these states.",
    "- **The widget** counts the days away with no last step [observed: EV-0147]. It is a "
    "surface and not an event, so it is not in the table.",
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
    surface: str = ""
    decided_by: str = ""
    platforms: tuple[str, ...] = ()  # of the scenarios in which it fired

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
    """File every sent or asked event under the end-of-day state of its day.

    A push that never reached the phone in its scenario is left out, and so is a silent re-post
    that found no notification to post again: the user got nothing.
    """
    days: dict[tuple[str, str], set[int]] = defaultdict(set)
    seen_in: dict[tuple[str, str], set[str]] = defaultdict(set)
    seen_on: dict[tuple[str, str], set[str]] = defaultdict(set)
    first: dict[tuple[str, str], Event] = {}
    for scenario, events in runs:
        for event in events:
            if event.kind == "user":
                continue
            delivery = event.delivery
            if delivery is not None and (delivery.arrived is None or delivery.posts == 0):
                continue
            state, inactive, _ = day_state(scenario, event.day)
            key = (state, event.rule)
            days[key].add(inactive)
            seen_in[key].add(scenario.id)
            seen_on[key].add(scenario.platform)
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
            surface=first[(state, rule)].surface,
            decided_by=first[(state, rule)].decided_by,
            platforms=tuple(sorted(seen_on[(state, rule)])),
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


PLATFORMS = {"android": "Android", "ios": "iOS", "web": "Web"}
# The order in which a cell of the platform table lists the surfaces: asks first.
SURFACES = ("in_app", "os_dialog", "push", "local", "app_icon", "widget", "email")


def platform_cells(runs: Sequence[tuple[Scenario, Sequence[Event]]]) -> dict[str, dict[str, str]]:
    """For each state and platform, what that platform's scenarios are sent or asked, by surface.

    "no scenario" says that no scenario of the platform reaches the state, so the model is silent
    there. "no rule fires" says that one does, and gets nothing from the rules.
    """
    reached: dict[str, set[str]] = defaultdict(set)
    for scenario, _ in runs:
        for day in range(scenario.days):
            reached[scenario.platform].add(day_state(scenario, day)[0])
    met: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for firing in firings(runs):
        for platform in firing.platforms:
            ids = met[(firing.state, platform)][firing.surface]
            if firing.emits not in ids:
                ids.append(firing.emits)
    cells: dict[str, dict[str, str]] = {}
    for state in STATES:
        cells[state] = {}
        for platform in PLATFORMS:
            by_surface = met.get((state, platform))
            if by_surface:
                cells[state][platform] = "; ".join(
                    f"{surface}: {', '.join(by_surface[surface])}"
                    for surface in SURFACES
                    if surface in by_surface
                )
            else:
                gap = "no rule fires" if state in reached[platform] else "no scenario"
                cells[state][platform] = gap
    return cells


BY_PLATFORM = (
    "## By platform",
    "",
    "What the scenarios of each platform are sent or asked in each state, by surface "
    '(simulated). "no scenario" means that no scenario of that platform reaches the state, so '
    'the cell says nothing about the product. "no rule fires" means that one reaches it and '
    "gets nothing from the rules. What each column rests on:",
    "",
    "- **Android:** the app's code, two test installs and the real sends to one of them "
    "(`findings/android/README.md`). Most scenarios are Android users, so this column is the "
    "widest.",
    "- **iOS:** public sources only, with no code read and no device "
    "(`findings/ios/README.md`). Its one scenario is a new user's first nine days with one "
    "missed day, so the later states have no scenario. The pushes in its column come from "
    "rules that name no platform.",
    "- **Web:** one walk of the sign-up, logged out, in which the visitor declined the "
    "notification primer (`findings/web/README.md`). Its scenario follows that walk, so it "
    "gets the asks and no push. Which pushes Duolingo sends to a browser that allowed them "
    "is not known.",
    "",
)


def render_lifecycle(paths: RepoPaths) -> str:
    """The whole of ``findings/flows/lifecycle.md``."""
    runs = list(files.simulate_all(paths))
    found = firings(runs)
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
        "no scenario exercises does not appear. What the rules cover so far, and what they "
        "leave out, is in `findings/sim/README.md`.",
        "",
        "**How to read it.** Everything here is simulated, and a simulated event is never "
        "evidence.",
        "",
        '- **The days are the scenarios\' days.** "On inactive days 1-3" says where the named '
        "scenarios place a rule's events. The freezes a scenario holds, its settings and arms, "
        "and the hours its phone is off shape that. No day range here was published by "
        "Duolingo or seen on a device as a range, whatever the rule's label.",
        "- **The label and the evidence ids are the rule's.** They say what the rule's trigger "
        "rests on, and the rule's own reasoning in `findings/sim/rules.yaml` gives its limits. "
        "`confirmed` means the condition was read in the app's code, not that the rule was "
        "seen to fire: several rules here need an experiment arm or a flag that neither of "
        "our two installs had. `published` means a public source describes the notification, "
        "not its day.",
        "- **An event is filed under the state its day ended in.** So a check that runs after "
        "midnight, on a day the user later practices, appears under `current`.",
        "- **A push that waited** for a phone that was off is filed under the day it was sent. "
        "One that never reached the phone in its scenario is left out, and so is a silent "
        "re-post that arrived after the phone had been off and posted nothing.",
        "- **Surface, decider and platform.** The surface is where the user meets the event: "
        "`push` for a notification the server sends, `local` for one the phone posts itself, "
        '`app_icon`, `in_app`, `os_dialog` and `email`. "Decided by" is the rule\'s: the '
        "server, the client, or unknown. The platform column lists the platforms of the "
        "scenarios in which the rule fired, not every platform it may hold on: a rule without "
        "a platform of its own fires for whichever scenario meets its conditions, and no "
        "scenario here is a web user who allowed notifications.",
        "",
        "## States",
        "",
        "The names of the states are those of Duolingo's growth model [published: EV-0019]. "
        "The day boundaries are our reading of two accounts by Duolingo that differ by a day: "
        'one puts a user at risk for "their first 7 days of inactivity" and dormant once '
        '"inactive for 30 days" (EV-0019); the other gives days 1 to 6 and dormant from day '
        "31 (EV-0013). The model takes the first. A day counts as active here when it has a "
        "lesson, which is also our choice [inferred from EV-0019, EV-0013]. The last column "
        "maps the states to the stage names of `docs/00-mission.md`, and is ours.",
        "",
        "| State | Meaning | Stage |",
        "|---|---|---|",
    ]
    out += [f"| {state} | {meaning} | {stage} |" for state, (_, meaning, stage) in STATES.items()]
    out += [
        "",
        "## Diagram",
        "",
        "A transition's label is what the user does. The transitions are derived from the "
        "state definitions above, with the same day boundaries [inferred from EV-0019, "
        "EV-0013]. The notes list where the scenarios place each event.",
        "",
        "```mermaid",
        mermaid(found).rstrip("\n"),
        "```",
        "",
        "## What fires in each state",
        "",
        "| State | Event | Surface | Decided by | Platforms of the scenarios "
        "| Where the scenarios place it (simulated) | The rule's label "
        "| Evidence | Rule | Scenarios |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for state in STATES:
        here = [f for f in found if f.state == state]
        if not here:
            out.append(f"| {state} | no rule of the simulator fires here | | | | | | | | |")
        for f in here:
            name = f"{f.emits} {names[f.emits]}" if f.emits in names else f.emits
            out.append(
                f"| {state} | {name} | {f.surface} | {f.decided_by} | {', '.join(f.platforms)} "
                f"| {f.when} | {f.confidence} | {', '.join(f.evidence)} "
                f"| {f.rule} | {', '.join(f.scenarios)} |"
            )
    out += ["", *BY_PLATFORM]
    out += [f"| State | {' | '.join(PLATFORMS.values())} |", "|---|---|---|---|"]
    cells = platform_cells(runs)
    out += [
        f"| {state} | {' | '.join(cells[state][platform] for platform in PLATFORMS)} |"
        for state in STATES
    ]
    out += ["", *LEFT_OUT]
    return "\n".join(out) + "\n"
