from __future__ import annotations

import re
from datetime import date, timedelta
from itertools import pairwise
from typing import Any

import pytest

from nrea import yamlio
from nrea.cli import main
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.lifecycle import (
    LEFT_OUT,
    STATES,
    TRANSITIONS,
    crossings,
    firings,
    mermaid,
    platform_cells,
    render_lifecycle,
    unexercised,
    unplaced,
)
from nrea.sim.model import RuleSet, Scenario
from nrea.sim.state import lifecycle_state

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
    assert len(diagram.splitlines()) <= 1 + len(STATES) * 2 + len(TRANSITIONS)
    assert len(diagram.splitlines()) <= 38  # the guard's limit is 40 with the fence lines


def test_the_transitions_are_exactly_those_the_state_definitions_allow() -> None:
    # A user practices on day 0, comes back after any gap up to 40 days, and then either
    # practices the next day too or stays away for good. Every pair of states on two days in a
    # row is a transition of the diagram, and the diagram has no other.
    start = date(2026, 1, 5)
    seen = {("[*]", "new")}
    for gap in range(1, 41):
        for stays in (True, False):
            active = {start, start + timedelta(days=gap)}
            if stays:
                active.add(start + timedelta(days=gap + 1))
            states = [
                lifecycle_state(active, start + timedelta(days=day)) for day in range(gap + 42)
            ]
            seen |= {(a, b) for a, b in pairwise(states) if a != b}
    assert seen == {(source, target) for source, target, _ in TRANSITIONS}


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


def test_a_silent_push_that_posted_nothing_is_not_filed() -> None:
    # The reminder arrives at 09:10 on day 1. Its silent re-post is due an hour later, when the
    # phone is off; it arrives on day 2 and posts nothing, so the user got nothing from it.
    repost = {
        **REMINDER,
        "id": "R-REPOST",
        "at": {"follows": {"rules": ["R-REMINDER"], "minutes": 60}},
        "when": {},
        "silent": True,
    }
    rules = RuleSet.from_dict({"version": 1, "params": {}, "rules": [REMINDER, repost]})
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
            "phone_off": [{"from": {"day": 1, "at": "10:00"}, "to": {"day": 2, "at": "08:00"}}],
        }
    )
    events = simulate(scenario, rules)
    silent = [e.delivery for e in events if e.rule == "R-REPOST" and e.delivery is not None]
    assert [(d.sends, d.posts) for d in silent] == [(1, 0)]
    filed = {f.rule: f.inactive_days for f in firings([(scenario, events)])}
    # The second day's reminder arrives while the phone is on, and so does its re-post.
    assert filed == {"R-REMINDER": (1, 2), "R-REPOST": (2,)}


def test_a_firing_names_its_surface_who_decides_and_the_platforms_of_its_scenarios() -> None:
    android = run([{"day": 0, "at": "09:10"}], days=3)
    scenario = Scenario.from_dict(
        {
            "id": "on-ios",
            "title": "The same user on iOS",
            "platform": "ios",
            "start": "2026-01-05",
            "days": 3,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [{"day": 0, "at": "09:10"}],
        }
    )
    found = firings([android, (scenario, simulate(scenario, RULES))])
    assert {(f.surface, f.decided_by, f.platforms) for f in found} == {
        ("push", "server", ("android", "ios"))
    }


def test_the_platform_table_lists_each_platforms_events_by_surface_and_names_the_gaps() -> None:
    # Android: new on day 0, then two days away, each with a reminder. iOS: one day, so only new.
    android = run([{"day": 0, "at": "09:10"}], days=3)
    one_day = Scenario.from_dict(
        {
            "id": "on-ios",
            "title": "One day on iOS",
            "platform": "ios",
            "start": "2026-01-05",
            "days": 1,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [{"day": 0, "at": "09:10"}],
        }
    )
    cells = platform_cells([android, (one_day, simulate(one_day, RULES))])
    assert cells["new"] == {
        "android": "no rule fires",
        "ios": "no rule fires",
        "web": "no scenario",
    }
    assert cells["at_risk_wau"] == {
        "android": "push: N-PRACTICE-REMINDER",
        "ios": "no scenario",
        "web": "no scenario",
    }
    assert set(cells) == set(STATES)


def test_the_lifecycle_file_has_the_platform_table_and_says_what_each_column_rests_on() -> None:
    text = render_lifecycle(PATHS)
    assert "## By platform" in text
    assert "| State | Android | iOS | Web |" in text
    table = text.split("| State | Android | iOS | Web |")[1].split("## What the model leaves out")[
        0
    ]
    rows = {line.split(" | ")[0]: line for line in table.splitlines() if line.startswith("| ")}
    # The one web scenario declined the permission and stops practicing: no push, no rule.
    assert rows["| at_risk_wau"].rstrip(" |").endswith("no rule fires")
    # One Android scenario practices again after 30 days or more. Its day of return is a
    # Saturday, so it gets the weekly email that day and nothing else.
    assert rows["| resurrected"].startswith("| resurrected | email: N-WEEKLY-PROGRESS-EMAIL |")
    assert rows["| resurrected"].count("no scenario") == 2


def test_an_android_scenario_reaches_every_state() -> None:
    cells = platform_cells(files.simulate_all(PATHS))
    assert [state for state in STATES if cells[state]["android"] == "no scenario"] == []


def test_a_crossing_holds_what_fires_on_the_day_a_scenario_changes_state() -> None:
    # Day 0 is new. Days 1 and 2 are inactive, each with a reminder: the state changes on day 1.
    made = crossings([run([{"day": 0, "at": "09:10"}], days=3)])
    assert set(made) == {("[*]", "new"), ("new", "at_risk_wau")}
    assert made[("[*]", "new")].by_surface == {}
    assert made[("new", "at_risk_wau")].by_surface == {"push": ("N-PRACTICE-REMINDER",)}
    assert made[("new", "at_risk_wau")].scenarios == ("demo",)


def test_a_crossing_leaves_out_a_push_that_never_reached_the_phone() -> None:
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
    made = crossings([(scenario, simulate(scenario, RULES))])
    assert made[("new", "at_risk_wau")].by_surface == {}


def test_every_change_of_state_in_the_scenarios_is_a_transition_of_the_diagram() -> None:
    structural = {(source, target) for source, target, _ in TRANSITIONS}
    assert set(crossings(files.simulate_all(PATHS))) <= structural


def test_the_diagram_numbers_its_transitions_and_a_table_says_what_fires_at_each() -> None:
    text = render_lifecycle(PATHS)
    diagram = text.split("```mermaid")[1].split("```")[0]
    table = text.split("## At each transition")[1].split("\n## ")[0]
    for number, (source, target, label) in enumerate(TRANSITIONS, start=1):
        assert f"    {source} --> {target}: {label} (T{number})\n" in diagram
        assert f"\n| T{number} | " in table
    rows = {line.split(" | ")[0]: line for line in table.splitlines() if line.startswith("| T")}
    # The first missed day after a return of one day, which only the scenario resurrected has.
    missed = next(
        n for n, t in enumerate(TRANSITIONS, 1) if t[:2] == ("resurrected", "at_risk_wau")
    )
    assert "| resurrected |" in rows[f"| T{missed}"]
    assert "push: N-PRACTICE-REMINDER, N-STREAK-SAVER" in rows[f"| T{missed}"]
    # A transition that a scenario makes and that brings nothing, one that brings only the
    # weekly email of the Saturday it falls on, and one that no scenario makes.
    home = next(n for n, t in enumerate(TRANSITIONS, 1) if t[1] == "reactivated")
    assert rows[f"| T{home}"].rstrip(" |").endswith("no rule fires")
    back = next(n for n, t in enumerate(TRANSITIONS, 1) if t[:2] == ("dormant", "resurrected"))
    assert rows[f"| T{back}"].rstrip(" |").endswith("email: N-WEEKLY-PROGRESS-EMAIL")
    # The scenarios make 11 of the 13 transitions (findings/longitudinal/README.md). Until
    # 2026-12-13 the list had a fourteenth, from at-risk WAU straight to reactivated, which
    # Duolingo's formulas do not have (EV-0263).
    assert (len(TRANSITIONS), table.count("no scenario makes it |")) == (13, 2)
    assert ("at_risk_wau", "reactivated") not in {t[:2] for t in TRANSITIONS}


def test_every_catalog_entry_is_placed_or_listed_as_not_placed() -> None:
    found = firings(files.simulate_all(PATHS))
    entries = files.catalog_entries(PATHS)
    placed = {f.emits for f in found}
    missing = {u.entry.id for u in unplaced(entries, files.load_ruleset(PATHS), found)}
    assert placed | missing == {entry.id for entry in entries}
    assert not placed & missing
    section = render_lifecycle(PATHS).split(
        "## What the catalogs hold that the model does not place"
    )[1]
    for entry_id in missing:
        assert f"| {entry_id}" in section


def test_an_entry_that_is_not_placed_names_its_rules_or_says_that_it_has_none() -> None:
    found = firings(files.simulate_all(PATHS))
    by_id = {
        u.entry.id: u
        for u in unplaced(files.catalog_entries(PATHS), files.load_ruleset(PATHS), found)
    }
    assert by_id["N-WEB-PUSH"].rules == ()
    assert "R-ANDROID-FREE-FREEZE-RETURN" in by_id["N-FREE-STREAK-FREEZE"].rules
    assert by_id["A-WEB-OS-NOTIF-PERMISSION"].rules == ("R-WEB-OS-NOTIF-PERMISSION",)
    text = render_lifecycle(PATHS)
    row = next(line for line in text.splitlines() if line.startswith("| N-WEB-PUSH "))
    assert "| no rule |" in row


def test_what_the_model_leaves_out_agrees_with_the_tables() -> None:
    runs = files.simulate_all(PATHS)
    found = firings(runs)
    ruleset = files.load_ruleset(PATHS)
    text = "\n".join(LEFT_OUT)
    # Every catalog id the section names is one the model does not place.
    absent = {u.entry.id: u for u in unplaced(files.catalog_entries(PATHS), ruleset, found)}
    named = set(re.findall(r"\b[NA]-[A-Z0-9]+(?:-[A-Z0-9]+)+", text))
    assert named and named <= set(absent)
    # The one it says has a rule that no scenario exercises, and the ones it says have none.
    assert absent["A-WEB-OS-NOTIF-PERMISSION"].rules
    assert all(not absent[i].rules for i in named - {"A-WEB-OS-NOTIF-PERMISSION"})
    # "The one into `reactivated` brings nothing. The one into `resurrected` brings the weekly
    # progress email and nothing else, because ... the day of the return is a Saturday."
    made = crossings(runs)
    back = {key[1]: made[key] for key in made if key[1] in ("reactivated", "resurrected")}
    assert set(back) == {"reactivated", "resurrected"}
    assert back["reactivated"].by_surface == {}
    assert back["resurrected"].by_surface == {"email": ("N-WEEKLY-PROGRESS-EMAIL",)}
    (returner,) = [s for s, _ in runs if s.id == "resurrected"]
    returns = next(b for a, b in pairwise(returner.lessons) if (b - a).days > 30)
    assert f"{returns:%A}" == "Saturday"
    assert ruleset.params["weekly_email_weekday"].value == returns.weekday()
    # "its rules ... are among the rules that no scenario exercises", "no resurrection time".
    silent = {rule.id for rule in unexercised(ruleset, runs)}
    assert {r.id for r in ruleset.rules if r.emits == "N-FREE-STREAK-FREEZE"} <= silent
    assert not any("resurrection" in key for rule in ruleset.rules for key in rule.when)
    # "The stop and the weekly email have rules."
    emitted = {rule.emits for rule in ruleset.rules}
    assert {"N-REMINDER-STOP-NOTICE", "N-WEEKLY-PROGRESS-EMAIL"} <= emitted
    # The sections by platform, and what the scenarios of iOS and the web are.
    for heading in ("### Android", "### iOS", "### Web"):
        assert heading in text
    scenarios = files.load_scenarios(PATHS)
    ios = [s for s in scenarios.values() if s.platform == "ios"]
    web = [s for s in scenarios.values() if s.platform == "web"]
    assert len(ios) == len(web) == 1
    lesson_days = {lesson.date() for lesson in ios[0].lessons}
    assert ios[0].days == 9 and ios[0].days - len(lesson_days) == 2  # "two of them without"
    assert len({lesson.date() for lesson in web[0].lessons}) == 4  # "four evenings of lessons"
    assert not web[0].profile.get("email")  # "the web scenario has none"


def test_a_rule_that_no_scenario_exercises_is_listed_with_what_it_asks_of_the_profile() -> None:
    flagged = {
        **REMINDER,
        "id": "R-FLAGGED",
        "when": {"profile": {"some_arm": "EXPERIMENT"}},
    }
    rules = RuleSet.from_dict({"version": 1, "params": {}, "rules": [REMINDER, flagged]})
    scenario, _ = run([{"day": 0, "at": "09:10"}], days=3)
    silent = unexercised(rules, [(scenario, simulate(scenario, rules))])
    assert [rule.id for rule in silent] == ["R-FLAGGED"]
    # In the repo: the arms and flags no scenario has, each with its row.
    runs = files.simulate_all(PATHS)
    listed = [rule.id for rule in unexercised(files.load_ruleset(PATHS), runs)]
    assert "R-ANDROID-REASK-PARITY" in listed
    assert "R-PRACTICE-REMINDER" not in listed
    section = render_lifecycle(PATHS).split("### Rules that no scenario exercises")[1]
    for rule_id in listed:
        assert f"| {rule_id} |" in section
    assert "reask_arm: PARITY" in section


def test_the_lifecycle_table_has_a_column_for_surface_decider_and_platform() -> None:
    text = render_lifecycle(PATHS)
    assert (
        "| State | Event | Surface | Decided by | Platforms of the scenarios "
        "| Where the scenarios place it (simulated) | The rule's label |"
    ) in text
    row = next(line for line in text.splitlines() if "| R-IOS-NOTIF-PRIMER |" in line)
    assert "| in_app | client | ios |" in row
    row = next(line for line in text.splitlines() if "| R-EMAIL-WEEKLY-PROGRESS |" in line)
    assert "| email | server | android |" in row


def test_the_lifecycle_file_says_what_is_simulated_and_what_a_label_covers() -> None:
    text = render_lifecycle(PATHS)
    assert "| Where the scenarios place it (simulated) | The rule's label |" in text
    # The day boundaries are a choice between two sources that differ by a day (EV-0019,
    # EV-0013): the inactive states as the second account words them (EV-0270), the returning
    # states as the post's formulas need them (EV-0263). The file must say what that pairing
    # costs in each account, and must not claim that it keeps both accounts' words.
    assert "[inferred from EV-0013, EV-0019, EV-0263, EV-0270]" in text
    assert "at-risk WAU straight to reactivated, as none does" in text
    assert "exactly 7 or 30 days after the last one" in text
    assert "keep both accounts' words" not in text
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
    found = firings(files.simulate_all(PATHS))
    at_risk = [f.emits for f in found if f.state == "at_risk_wau"]
    assert at_risk.index("N-PRACTICE-REMINDER") < at_risk.index("N-STREAK-FREEZE-USED")
    # The stop notice comes on inactive day 7, the first day the model calls at-risk MAU.
    lapsed = [f.emits for f in found if f.state == "at_risk_mau"]
    assert lapsed.index("N-REMINDER-STOP-NOTICE") < lapsed.index("N-WEEKLY-PROGRESS-EMAIL")


def test_the_report_holds_the_lifecycle_diagram_and_its_transitions_as_generated() -> None:
    # The report (D9) repeats D3's diagram and its table of transitions in its own words.
    # A copy made by hand drifts, so each row is held against the generated one: the same
    # arrow, the same catalog ids, and the same reading where nothing fires (Q-075).
    report = (REPO / "findings" / "REPORT.md").read_text(encoding="utf-8")
    part = report.split("**The whole lifecycle")[1].split("\n## ")[0]
    diagram = part.split("```mermaid")[1].split("```")[0]
    generated = render_lifecycle(PATHS).split("## At each transition")[1].split("\n## ")[0]
    ids = re.compile(r"\b[NA]-[A-Z0-9]+(?:-[A-Z0-9]+)*\b")

    def rows(text: str) -> dict[str, str]:
        found = [line for line in text.splitlines() if re.match(r"\| T\d+ \| ", line)]
        return {line.split(" | ")[0].removeprefix("| "): line for line in found}

    ours, theirs = rows(part), rows(generated)
    assert list(ours) == [f"T{n}" for n in range(1, len(TRANSITIONS) + 1)] == list(theirs)
    for number, (source, target, label) in enumerate(TRANSITIONS, start=1):
        assert f"    {source} --> {target}: {label} (T{number})\n" in diagram
        mine, generated_row = ours[f"T{number}"], theirs[f"T{number}"]
        assert set(ids.findall(mine)) == set(ids.findall(generated_row)), f"T{number}"
        for nothing in ("no rule fires", "no scenario makes it"):
            assert (nothing in mine) == (nothing in generated_row), f"T{number}: {nothing}"


def test_the_report_counts_what_the_lifecycle_tables_do_not_hold() -> None:
    # The report says how many catalog entries and rules D3's tables leave out. The sentence
    # read "29 of 49" for days after the catalogs had grown to 52 entries (found in Q-084).
    runs = files.simulate_all(PATHS)
    ruleset = files.load_ruleset(PATHS)
    entries = files.catalog_entries(PATHS)
    absent = unplaced(entries, ruleset, firings(runs))
    silent = unexercised(ruleset, runs)
    report = (REPO / "findings" / "REPORT.md").read_text(encoding="utf-8")
    assert (
        f"the {len(absent)} of {len(entries)} catalog entries and the {len(silent)} of "
        f"{len(ruleset.rules)} rules that the tables do not hold"
    ) in report


def test_the_stop_days_and_practice_days_that_the_file_names_are_those_of_its_tables() -> None:
    # The bullet "Three stop days" names days in words. They are string literals in the
    # generator, so a rule change would leave them stale with nothing to say so (found in the
    # audit of Q-088). Derive them from the firings, and hold the sentence that says which of
    # the simulated pushes of days 14 to 19 the install did not receive.
    found = firings(files.simulate_all(PATHS))
    stop = sorted(
        {d for f in found if f.emits == "N-REMINDER-STOP-NOTICE" for d in f.inactive_days if d}
    )
    assert stop == [7, 8, 20]
    practice = {
        rule: sorted({d for f in found if f.rule == rule for d in f.inactive_days if d})
        for rule in ("R-PRACTICE-REMINDER", "R-CHURN-PREVENTION-PUSH", "R-CHURN-PREVENTION-SECOND")
    }
    assert practice["R-PRACTICE-REMINDER"] == [*range(1, 8), *range(14, 20)]
    assert practice["R-CHURN-PREVENTION-PUSH"] == [*range(1, 8), *range(14, 20)]
    assert practice["R-CHURN-PREVENTION-SECOND"] == [*range(4, 8), *range(14, 20)]
    text = render_lifecycle(PATHS)
    assert "stop notice on inactive days 7, 8 and 20" in " ".join(text.split())
    assert "practice reminders on days 1 to 7 and 14 to 19" in " ".join(text.split())
    # The install received no second flagged push on days 14 to 19: the observed file lists the
    # rule's six events as not seen, and the file must say that they are the rule's.
    observed = yamlio.load(PATHS.sim_rules.parent / "observed" / "q055-install.yaml")
    unseen = sorted(
        entry["day"]
        for entry in observed["not_seen"]
        if entry["rule"] == "R-CHURN-PREVENTION-SECOND" and entry["day"] >= 14
    )
    assert unseen == [*range(14, 20)]
    assert "is the rule's and not the install's: R-CHURN-PREVENTION-SECOND" in " ".join(
        text.split()
    )
    # Its rule cites no entry of the second week as evidence: those entries show days on which
    # the rule fires and the install received none.
    second = next(r for r in files.load_ruleset(PATHS).rules if r.id == "R-CHURN-PREVENTION-SECOND")
    assert not {"EV-0309", "EV-0321"} & set(second.evidence)
