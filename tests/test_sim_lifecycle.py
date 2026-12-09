from __future__ import annotations

from typing import Any

import pytest

from nrea.cli import main
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.lifecycle import STATES, firings, mermaid, render_lifecycle
from nrea.sim.model import RuleSet, Scenario

from .conftest import REPO

PATHS = RepoPaths(REPO)

REMINDER: dict[str, Any] = {
    "id": "R-REMINDER",
    "emits": "N-PRACTICE-REMINDER",
    "surface": "push",
    "decided_by": "server",
    "at": {"after_last_session_hours": 24},
    "when": {"inactive_days_max": 3},
    "confidence": "published",
    "evidence": ["EV-0004"],
}
RULES = RuleSet.from_dict({"version": 1, "params": {}, "rules": [REMINDER]})


def run(lessons: list[dict[str, Any]], days: int, scenario_id: str = "demo") -> Any:
    scenario = Scenario.from_dict(
        {
            "id": scenario_id,
            "title": "A demo scenario",
            "platform": "android",
            "start": "2026-01-05",
            "days": days,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": lessons,
        }
    )
    return scenario, simulate(scenario, RULES)


def test_firings_are_grouped_by_the_state_of_the_day_they_fall_on() -> None:
    # Lessons on days 0 and 1 (the second one late), then silence.
    found = firings([run([{"day": 0, "at": "09:10"}, {"day": 1, "at": "20:00"}], days=6)])
    by_state = {(f.state, f.emits): f for f in found}
    # Day 1: reminded at 09:10, practiced at 20:00, so the day ends "current".
    assert by_state[("current", "N-PRACTICE-REMINDER")].inactive_days == (0,)
    # Days 2 to 4: inactive days 1 to 3.
    assert by_state[("at_risk_wau", "N-PRACTICE-REMINDER")].inactive_days == (1, 2, 3)


def test_a_firing_keeps_its_rule_label_evidence_and_scenarios() -> None:
    found = firings(
        [
            run([{"day": 0, "at": "09:10"}], days=3, scenario_id="one"),
            run([{"day": 0, "at": "10:10"}], days=3, scenario_id="two"),
        ]
    )
    (firing,) = [f for f in found if f.state == "at_risk_wau"]
    assert firing.rule == "R-REMINDER"
    assert firing.confidence == "published"
    assert firing.evidence == ("EV-0004",)
    assert firing.scenarios == ("one", "two")


def test_the_diagram_has_every_state_and_the_structural_transitions() -> None:
    diagram = mermaid(firings([run([{"day": 0, "at": "09:10"}], days=3)]))
    assert diagram.startswith("stateDiagram-v2\n")
    for state in STATES:
        assert f" as {state}\n" in diagram
    assert "at_risk_wau --> at_risk_mau:" in diagram
    assert "dormant --> resurrected:" in diagram


def test_a_state_note_lists_what_fires_there_and_when() -> None:
    diagram = mermaid(firings([run([{"day": 0, "at": "09:10"}], days=6)]))
    assert "note right of at_risk_wau" in diagram
    assert "N-PRACTICE-REMINDER on inactive days 1-3" in diagram


def test_a_state_note_lists_an_id_once_when_two_rules_emit_it() -> None:
    # Two rules for the same notification, as with the smart and the fixed reminder time.
    fixed = {
        **REMINDER,
        "id": "R-REMINDER-FIXED",
        "at": {"daily_at": "17:00"},
        "when": {"inactive_days_min": 4, "inactive_days_max": 5},
    }
    both = RuleSet.from_dict({"version": 1, "params": {}, "rules": [REMINDER, fixed]})
    scenario, _ = run([{"day": 0, "at": "09:10"}], days=8)
    diagram = mermaid(firings([(scenario, simulate(scenario, both))]))
    assert diagram.count("N-PRACTICE-REMINDER on inactive days") == 1
    assert "N-PRACTICE-REMINDER on inactive days 1-5" in diagram


def test_a_state_in_which_nothing_fires_has_no_note() -> None:
    diagram = mermaid(firings([run([{"day": 0, "at": "09:10"}], days=6)]))
    assert "note right of dormant" not in diagram


def test_ids_that_fire_on_the_same_days_share_one_group_of_the_note() -> None:
    saver = {**REMINDER, "id": "R-SAVER", "emits": "N-STREAK-SAVER"}
    both = RuleSet.from_dict({"version": 1, "params": {}, "rules": [REMINDER, saver]})
    scenario, _ = run([{"day": 0, "at": "09:10"}], days=6)
    diagram = mermaid(firings([(scenario, simulate(scenario, both))]))
    assert "N-PRACTICE-REMINDER, N-STREAK-SAVER on inactive days 1-3" in diagram


def test_each_state_note_is_one_line_so_the_diagram_stays_short() -> None:
    # nrea guard refuses a fenced block of more than 40 lines, and the rules keep growing.
    diagram = mermaid(firings(files.simulate_all(PATHS)))
    notes = [line for line in diagram.splitlines() if line.lstrip().startswith("note ")]
    assert len(notes) == len({line.split(":")[0] for line in notes})
    assert "end note" not in diagram
    assert len(diagram.splitlines()) <= 1 + len(STATES) * 2 + 13


def test_the_committed_lifecycle_file_matches_the_rules_and_scenarios() -> None:
    path = PATHS.lifecycle
    assert path.is_file(), "run `uv run nrea sim lifecycle --write`"
    assert path.read_text(encoding="utf-8") == render_lifecycle(PATHS), (
        "findings/flows/lifecycle.md is stale: run `uv run nrea sim lifecycle --write`"
    )


def test_the_lifecycle_file_names_the_states_in_which_no_rule_fires() -> None:
    silent = {s for s in STATES} - {f.state for f in firings(files.simulate_all(PATHS))}
    text = render_lifecycle(PATHS)
    for state in silent:
        assert f"| {state} | no rule of the simulator fires here" in text
    # An empty state is a gap in the rules, not a finding about the product (Q-080).
    assert "nothing fires" not in text
    assert "## What the model leaves out" in text


def test_a_push_that_never_reached_the_phone_is_not_filed() -> None:
    # Sent on day 1, 24 hours after the lesson, to a phone that stays off to the scenario's end.
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "A demo scenario",
            "platform": "android",
            "start": "2026-01-05",
            "days": 3,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [{"day": 0, "at": "09:10"}],
            "phone_off": [{"from": {"day": 0, "at": "12:00"}}],
        }
    )
    events = simulate(scenario, RULES)
    assert any(e.delivery is not None and e.delivery.arrived is None for e in events)
    assert firings([(scenario, events)]) == []


def test_the_lifecycle_file_says_what_is_simulated_and_what_a_label_covers() -> None:
    text = render_lifecycle(PATHS)
    assert "| State | Event | Where the scenarios place it (simulated) | The rule's label |" in text
    # The day boundaries are a reading of two sources that differ by a day (EV-0019, EV-0013).
    assert "[inferred from EV-0019, EV-0013]" in text
    assert "The transitions follow from the state definitions [published" not in text


def test_sim_lifecycle_prints_the_document(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(REPO)
    assert main(["sim", "lifecycle"]) == 0
    assert capsys.readouterr().out.startswith("# Lifecycle flow model")


def test_onboarding_asks_are_listed_in_the_order_they_happen() -> None:
    new = [f for f in firings(files.simulate_all(PATHS)) if f.state == "new"]
    on = {
        platform: [f.emits for f in new if f.emits.startswith(f"A-{platform}-")]
        for platform in ("IOS", "ANDROID")
    }
    assert on["IOS"][:3] == [
        "A-IOS-MOTIVATION-QUESTION",
        "A-IOS-GOAL-COMMITMENT",
        "A-IOS-NOTIF-PRIMER",
    ]
    assert on["ANDROID"][:2] == ["A-ANDROID-NOTIF-PRIMER", "A-ANDROID-OS-NOTIF-PERMISSION"]
    assert {f.when for f in new} == {"on the first day"}


def test_within_a_state_firings_are_ordered_by_how_long_the_user_has_been_away() -> None:
    at_risk = [f.emits for f in firings(files.simulate_all(PATHS)) if f.state == "at_risk_wau"]
    assert at_risk.index("N-PRACTICE-REMINDER") < at_risk.index("N-REMINDER-STOP-NOTICE")
