"""The combination matrix: the rules over every combination of the matrix's dimensions (Q-056).

The matrix does not run each combination one by one. A run that read only some dimensions holds for
every value of the others, so a run is repeated only when a dimension it read takes another value.
These tests hold that shortcut to plain runs of every combination, on small matrices, and check the
generated file against the repo's rules.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from itertools import product
from typing import Any

import pytest

from nrea.cli import main
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.matrix import (
    Cube,
    Matrix,
    Reading,
    changes,
    conditions,
    describe,
    describe_events,
    meet,
    merge,
    outcomes,
    read,
    size,
    subtract,
    transcripts,
    variants,
)
from nrea.sim.model import Event, RuleSet, Scenario

from .conftest import REPO

PATHS = RepoPaths(REPO)


def matrix(
    dimensions: dict[str, list[Any]], excluded: list[dict[str, Any]] | None = None
) -> Matrix:
    return Matrix.from_dict(
        {
            "platform": "android",
            "dimensions": {
                key: {"values": values, "means": f"the {key}"} for key, values in dimensions.items()
            },
            "excluded": [
                {"when": when, "why": "it cannot happen", "evidence": ["EV-0001"]}
                for when in excluded or []
            ],
            "timelines": [{"scenario": "demo", "title": "a demo timeline"}],
        }
    )


def rule(
    rule_id: str,
    when: dict[str, Any],
    at: dict[str, Any] | None = None,
    emits: str = "N-X",
    surface: str = "push",
) -> dict[str, Any]:
    return {
        "id": rule_id,
        "emits": emits,
        "surface": surface,
        "decided_by": "server",
        "at": at or {"daily_at": "09:00"},
        "when": when,
        "confidence": "inferred",
        "evidence": ["EV-0001"],
    }


def ruleset(*rules: dict[str, Any]) -> RuleSet:
    return RuleSet.from_dict({"params": {}, "rules": list(rules)})


DEMO = Scenario.from_dict(
    {
        "id": "demo",
        "title": "a demo user",
        "platform": "android",
        "start": "2026-01-05",
        "days": 3,
        "install_at": "08:00",
        "profile": {},
        "lessons": [{"day": 0, "at": "08:30"}],
    }
)
SMALL = matrix({"push_permission": [True, False], "arm": ["A", "B", "C"], "unused": [1, 2]})
RULES = ruleset(
    rule("R-DAILY", {"push_permission": True, "profile": {"arm": ["A", "B"]}}),
    rule(
        "R-ASK",
        {"push_permission": False},
        at={"after_each_lesson_minutes": 1},
        emits="A-Y",
        surface="in_app",
    ),
)


def points(m: Matrix) -> list[dict[str, Any]]:
    """Every combination of the matrix, possible or not."""
    return [
        dict(zip(m.keys, values, strict=True))
        for values in product(*(dimension.values for dimension in m.dimensions))
    ]


def covered(cubes: Iterable[Cube], m: Matrix) -> set[tuple[Any, ...]]:
    """The combinations inside any of the cubes."""
    return {
        tuple(point.values())
        for point in points(m)
        if any(meet(cube, m.cube(point)) for cube in cubes)
    }


def run(scenario: Scenario, rules: RuleSet, point: dict[str, Any]) -> list[Event]:
    """A plain run of one combination."""
    return simulate(replace(scenario, profile=point), rules)


# The enumeration


def test_the_outcomes_cover_every_combination_exactly_once() -> None:
    cubes = [cube for cube, _ in outcomes(DEMO, RULES, SMALL)]
    assert SMALL.total == 12
    assert sum(size(cube) for cube in cubes) == 12
    assert len(covered(cubes, SMALL)) == 12


def test_each_outcome_is_what_a_plain_run_gives_every_combination_in_it() -> None:
    found = outcomes(DEMO, RULES, SMALL)
    for point in points(SMALL):
        (events,) = [events for cube, events in found if meet(cube, SMALL.cube(point))]
        assert events == run(DEMO, RULES, point)


def test_a_dimension_that_no_rule_reads_is_never_split() -> None:
    unused = SMALL.keys.index("unused")
    assert all(cube[unused] == {1, 2} for cube, _ in outcomes(DEMO, RULES, SMALL))


def test_a_run_reads_only_the_dimensions_its_conditions_reach() -> None:
    # Without the permission no rule gets as far as the arm, so one run covers all three arms.
    off = [cube for cube, _ in outcomes(DEMO, RULES, SMALL) if cube[0] == {False}]
    assert off == [SMALL.cube({"push_permission": False})]


def test_a_rule_alone_gets_the_events_it_gets_among_all_the_rules() -> None:
    rules = files.load_ruleset(PATHS)
    scenario = files.load_scenarios(PATHS)["android-everything-on"]
    everything = simulate(scenario, rules)
    for each in rules.rules:
        alone = simulate(scenario, rules.for_rule(each.id))
        assert [e for e in alone if e.rule == each.id] == [
            e for e in everything if e.rule == each.id
        ]


def test_a_rule_alone_keeps_the_rules_it_reads_and_its_channel_rules() -> None:
    rules = files.load_ruleset(PATHS)
    resend = rules.for_rule("R-ANDROID-RESEND-PRACTICE")
    # The copy follows every practice push. The reminder keeps its distance from the two
    # churn-prevention pushes, and the second of those reads the streak, so the free freezes.
    assert {r.id for r in resend.rules} == {
        "R-ANDROID-RESEND-PRACTICE",
        "R-PRACTICE-REMINDER",
        "R-PRACTICE-REMINDER-FIXED",
        "R-CHURN-PREVENTION-PUSH",
        "R-CHURN-PREVENTION-SECOND",
        "R-ANDROID-FREE-FREEZE-RETURN",
        "R-ANDROID-FREE-FREEZE-COOLDOWN",
        "R-ANDROID-FREE-FREEZE-MODEL-0",
        "R-ANDROID-FREE-FREEZE-MODEL-1",
    }
    assert resend.channels == ()
    reminder = rules.for_rule("R-PRACTICE-REMINDER")
    assert [c.id for c in reminder.channels] == [
        "R-ANDROID-HAPTIC-LOW-RATE",
        "R-ANDROID-HAPTIC-AR-WAU",
    ]
    assert all(c.applies_to == ("R-PRACTICE-REMINDER",) for c in reminder.channels)


# Cubes


def test_merge_joins_cubes_that_differ_in_one_dimension() -> None:
    a = SMALL.cube({"push_permission": True, "arm": "A"})
    b = SMALL.cube({"push_permission": True, "arm": "B"})
    assert merge([a, b]) == [(frozenset({True}), frozenset({"A", "B"}), frozenset({1, 2}))]


def test_merge_keeps_exactly_the_same_combinations() -> None:
    # An L shape cannot become one cube, but it keeps its three combinations.
    cubes = [
        SMALL.cube({"push_permission": True, "arm": "A", "unused": 1}),
        SMALL.cube({"push_permission": True, "arm": "B", "unused": 1}),
        SMALL.cube({"push_permission": True, "arm": "B", "unused": 2}),
    ]
    merged = merge(cubes)
    assert len(merged) == 2
    assert covered(merged, SMALL) == covered(cubes, SMALL)


def test_subtract_leaves_disjoint_pieces_without_the_removed_combinations() -> None:
    whole = SMALL.cube({})
    hole = SMALL.cube({"push_permission": True, "arm": "A"})
    pieces = subtract(whole, hole)
    assert covered(pieces, SMALL) == covered([whole], SMALL) - covered([hole], SMALL)
    assert sum(size(piece) for piece in pieces) == 12 - 2


def test_the_possible_combinations_leave_out_the_excluded_ones() -> None:
    m = matrix(
        {"push_permission": [True, False], "arm": ["A", "B", "C"]},
        excluded=[{"push_permission": True, "arm": ["A", "B"]}],
    )
    assert m.total == 6
    assert sum(size(cube) for cube in m.possible) == 4
    assert m.count(m.cube({"push_permission": True})) == 1
    assert m.allows({"push_permission": True, "arm": "C"})
    assert not m.allows({"push_permission": True, "arm": "B"})


def test_an_exclusion_must_name_dimensions_and_their_values() -> None:
    with pytest.raises(ValueError, match="unknown dimension"):
        matrix({"arm": ["A", "B"]}, excluded=[{"maker": "x"}])
    with pytest.raises(ValueError, match="not a value of arm"):
        matrix({"arm": ["A", "B"]}, excluded=[{"arm": "Z"}])


# What changes a rule, and the distinct transcripts


def test_a_dimension_changes_a_rule_only_through_two_combinations_that_can_exist() -> None:
    rules = ruleset(rule("R-ONE", {"profile": {"arm": "A", "maker": "x"}}))
    free = matrix({"arm": ["A", "B"], "maker": ["x", "y"]})
    assert changes(variants(DEMO, rules, free, "R-ONE"), free) == ("arm", "maker")
    # Arm B with maker x cannot exist. The only other pair that differs in the arm alone, maker y,
    # gets nothing either way, so the arm changes nothing.
    bound = matrix({"arm": ["A", "B"], "maker": ["x", "y"]}, excluded=[{"arm": "B", "maker": "x"}])
    assert changes(variants(DEMO, rules, bound, "R-ONE"), bound) == ("maker",)


def test_the_distinct_transcripts_are_those_of_plain_runs_of_every_combination() -> None:
    # A small matrix over the repo's own rules, with one made-up exclusion.
    rules = files.load_ruleset(PATHS)
    m = matrix(
        {
            "push_permission": [True, False],
            "smart_scheduling": [True, False],
            "targeted_local_resend": [True, False],
            "streak_saver_window_resend": [True, False],
            "response_rate_2h": [0.2, 0.8],
        },
        excluded=[{"push_permission": False, "smart_scheduling": False}],
    )
    scenario = files.load_scenarios(PATHS)["android-everything-on"]
    plain: dict[tuple[Event, ...], set[tuple[Any, ...]]] = {}
    for point in points(m):
        if m.allows(point):
            plain.setdefault(tuple(run(scenario, rules, point)), set()).add(tuple(point.values()))
    grouped = transcripts(read(scenario, rules, m), m)
    assert sorted(map(sorted, plain.values())) == sorted(
        sorted(covered(cells, m)) for cells in grouped.values()
    )


# Reading


def test_a_cube_reads_as_the_values_it_requires() -> None:
    assert describe(SMALL.cube({}), SMALL) == "every combination"
    assert (
        describe(SMALL.cube({"push_permission": True, "arm": "B"}), SMALL)
        == "push_permission on; arm B"
    )
    (two,) = merge([SMALL.cube({"arm": "A"}), SMALL.cube({"arm": "C"})])
    assert describe(two, SMALL) == "arm A or C"
    makers = matrix({"maker": ["samsung", "google", "motorola", "other"]})
    (three,) = merge([makers.cube({"maker": v}) for v in ["motorola", "samsung", "google"]])
    assert describe(three, makers) == "maker samsung, google or motorola"


def test_conditions_keep_exactly_the_possible_combinations_of_the_set() -> None:
    m = matrix(
        {"push_permission": [True, False], "primer": ["yes", "no"], "new": [True, False]},
        excluded=[{"push_permission": True, "primer": "no", "new": True}],
    )
    # Everyone with notifications on: what can exist of it takes two cubes, but the one combination
    # that cannot exist may be read either way, so it reads as one.
    on = [
        piece
        for possible in m.possible
        if (piece := meet(possible, m.cube({"push_permission": True})))
    ]
    assert len(merge(on)) == 2
    assert conditions(on, m) == [m.cube({"push_permission": True})]
    # Opening a dimension never brings in a possible combination from outside the set.
    some = [
        m.cube({"push_permission": True, "primer": "yes"}),
        m.cube({"new": False, "primer": "no"}),
    ]
    possible = covered(m.possible, m)
    assert covered(conditions(some, m), m) & possible == covered(some, m) & possible


def test_events_read_as_times_and_days() -> None:
    def event(day: int, clock: str, channel: str = "", channel_rule: str = "") -> Event:
        at = datetime.combine(date(2026, 1, 5) + timedelta(days=day), time.fromisoformat(clock))
        return Event(
            at=at,
            day=day,
            kind="notification",
            emits="N-X",
            channel=channel,
            channel_rule=channel_rule,
        )

    events = [
        event(1, "07:40"),
        event(2, "07:40"),
        event(3, "19:30", "haptic", "R-H"),
        event(4, "07:40"),
    ]
    assert describe_events(events) == "07:40 on days 1-2, 4<br>haptic (R-H): 19:30 on day 3"


# The repo's matrix

MATRIX = files.load_matrix(PATHS)
RULESET = files.load_ruleset(PATHS)


def _condition_keys(platform: str) -> set[str]:
    """The profile keys that the conditions of the platform's rules and channel rules read."""
    keys: set[str] = set()
    for each in [*RULESET.rules, *RULESET.channels]:
        if each.platforms and platform not in each.platforms:
            continue
        keys |= set(each.when.get("profile", {}))
        keys |= {"push_permission"} & set(each.when)
    return keys


def test_every_profile_key_that_the_rules_read_is_a_dimension() -> None:
    assert _condition_keys(MATRIX.platform) <= set(MATRIX.keys)


def test_every_dimension_is_read_by_some_rule() -> None:
    settings = {name for name, param in RULESET.params.items() if param.setting}
    assert set(MATRIX.keys) <= _condition_keys(MATRIX.platform) | settings


@pytest.fixture(scope="module")
def readings() -> dict[str, Reading]:
    scenarios = files.load_scenarios(PATHS)
    return {t.scenario: read(scenarios[t.scenario], RULESET, MATRIX) for t in MATRIX.timelines}


def test_the_reask_arm_changes_only_the_reasks(readings: dict[str, Reading]) -> None:
    for reading in readings.values():
        for rule_id, found in reading.variants.items():
            if "reask_arm" in changes(found, MATRIX):
                assert rule_id.startswith("R-ANDROID-REASK-")


# The dimensions that decide how many freezes a user holds (Q-057).
FREEZE_DIMENSIONS = {"streak_freezes", "free_freeze_arm", "return_probability", "freeze_lift"}


def test_the_icon_changes_only_with_the_freezes(readings: dict[str, Reading]) -> None:
    """A frozen day takes the frozen icon after midnight in place of the 12:00 and 18:00 ones, and
    each frozen day puts off the evenings of a lost streak."""
    icons = ("R-ANDROID-ICON-NIGHT", "R-ANDROID-ICON-FROZEN", "R-ANDROID-ICON-LOST-STREAK")
    for reading in readings.values():
        for rule_id in ("R-ANDROID-ICON-NOON", "R-ANDROID-ICON-EVENING"):
            assert changes(reading.variants[rule_id], MATRIX) == ()
        for rule_id in icons:
            assert set(changes(reading.variants[rule_id], MATRIX)) <= FREEZE_DIMENSIONS
    lapsed = readings["lapsed"].variants
    assert set(changes(lapsed["R-ANDROID-ICON-NIGHT"], MATRIX)) == FREEZE_DIMENSIONS
    assert set(changes(lapsed["R-ANDROID-ICON-LOST-STREAK"], MATRIX)) == FREEZE_DIMENSIONS


def test_the_server_reminder_changes_with_the_permission_the_switch_the_rate_and_the_freezes(
    readings: dict[str, Reading],
) -> None:
    """The freezes reach it through the haptic channel of AR-WAU, which needs a streak of 0."""
    found = readings["android-everything-on"].variants["R-PRACTICE-REMINDER"]
    assert changes(found, MATRIX) == (
        "push_permission",
        "smart_scheduling",
        "response_rate_2h",
        *sorted(FREEZE_DIMENSIONS, key=list(MATRIX.keys).index),
    )


def test_the_committed_matrix_file_matches_the_rules_and_the_matrix() -> None:
    path = PATHS.matrix
    assert path.is_file(), "run `uv run nrea sim matrix --write`"
    assert path.read_text(encoding="utf-8") == files.render_matrix(PATHS), (
        "findings/longitudinal/matrix.md is stale: run `uv run nrea sim matrix --write`"
    )


def test_sim_matrix_prints_the_document(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sim", "matrix"]) == 0
    assert capsys.readouterr().out.startswith("# The combination matrix")
