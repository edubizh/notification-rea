from __future__ import annotations

from typing import Any

from nrea.sim.engine import simulate
from nrea.sim.model import RuleSet, Scenario
from nrea.sim.transcript import render

DOC: dict[str, Any] = {
    "version": 1,
    "params": {
        "streak_saver_time": {
            "value": "22:00",
            "confidence": "inferred",
            "evidence": ["EV-0013"],
            "note": "Late at night; the hour is not published.",
        },
        "unused": {"value": 1, "confidence": "inferred", "evidence": ["EV-0001"]},
    },
    "rules": [
        {
            "id": "R-SAVER",
            "emits": "N-STREAK-SAVER",
            "surface": "push",
            "decided_by": "unknown",
            "at": {"daily_at": "$streak_saver_time"},
            "when": {"push_permission": True, "lesson_today": False, "streak_min": 1},
            "confidence": "published",
            "evidence": ["EV-0013", "EV-0022"],
        }
    ],
}
RULES = RuleSet.from_dict(DOC)
NAMES = {"N-STREAK-SAVER": "Streak saver"}


def transcript(days: int = 12, lessons: list[dict[str, Any]] | None = None) -> str:
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "platform": "android",
            "start": "2026-01-05",
            "days": days,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": lessons or [{"days": [0, 1], "at": "09:10"}],
        }
    )
    return render(scenario, RULES, simulate(scenario, RULES), names=NAMES)


def test_a_day_after_a_frozen_day_shows_the_streak_the_freeze_kept() -> None:
    scenario = Scenario.from_dict(
        {
            "id": "frozen",
            "title": "One lesson, one freeze",
            "platform": "android",
            "start": "2026-01-05",
            "days": 4,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [{"days": [0, 1], "at": "09:10"}],
        }
    )
    ruleset = RuleSet.from_dict({**DOC, "freezes": {"start": 1}})
    text = render(scenario, ruleset, simulate(scenario, ruleset), names=NAMES)
    # Day 2 is missed and frozen, so the saver comes on day 3 too, with the streak still at 2.
    assert "### Day 2 (Wed 2026-01-07): at_risk_wau, inactive 1 day, streak 2\n" in text
    day_3 = "### Day 3 (Thu 2026-01-08): at_risk_wau, inactive 2 days, streak 2, kept by a freeze\n"
    assert day_3 in text


def test_the_header_names_the_scenario_and_says_it_is_simulated() -> None:
    text = transcript()
    assert text.startswith("# Transcript: demo\n")
    assert "Two lessons, then silence" in text
    assert "android" in text
    assert "simulated event, not an observation" in text


def test_the_header_states_the_users_settings() -> None:
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "platform": "android",
            "start": "2026-01-05",
            "days": 2,
            "install_at": "09:00",
            "profile": {"push_permission": True, "smart_scheduling": False},
            "lessons": [],
        }
    )
    text = render(scenario, RULES, simulate(scenario, RULES))
    assert "Settings: push permission on, smart scheduling off." in text


def test_a_sent_event_row_shows_label_evidence_assumptions_and_rule() -> None:
    row = (
        "| 22:00 | N-STREAK-SAVER Streak saver | push | unknown | published "
        "| EV-0013, EV-0022 | streak_saver_time (inferred) | R-SAVER |"
    )
    assert row in transcript()


LATE_LESSON = [{"days": [0, 1], "at": "09:10"}, {"day": 2, "at": "23:00"}]


def test_on_a_day_with_a_send_the_users_actions_are_context_rows() -> None:
    # Day 2: the streak saver at 22:00, then a lesson at 23:00.
    assert "| 23:00 | user: lesson | | | | | | |" in transcript(lessons=LATE_LESSON)


def test_an_active_day_header_shows_the_lifecycle_state_and_streak() -> None:
    assert "### Day 2 (Wed 2026-01-07): current, streak 3" in transcript(lessons=LATE_LESSON)


def test_days_on_which_nothing_is_sent_collapse_even_when_the_user_practices() -> None:
    text = transcript()
    assert "### Days 0 to 1: nothing is sent" in text
    assert "State: new from day 0, current from day 1." in text
    assert "User: install at 09:00 on day 0; lesson at 09:10 on days 0-1." in text
    assert "### Day 0 (" not in text


def test_a_quiet_block_without_user_actions_has_no_user_line() -> None:
    quiet = transcript().split("### Days 3 to 11: nothing is sent")[1]
    assert "User:" not in quiet.split("##")[0]


def test_an_inactive_day_header_shows_how_long_the_user_has_been_away() -> None:
    assert "### Day 2 (Wed 2026-01-07): at_risk_wau, inactive 1 day, streak 2" in transcript()


def test_quiet_days_collapse_into_one_block_that_names_the_state_changes() -> None:
    text = transcript()
    assert "### Days 3 to 11: nothing is sent" in text
    assert "State: at_risk_wau from day 3, at_risk_mau from day 9." in text
    assert "### Day 4" not in text


HAPTIC: dict[str, Any] = {
    "id": "R-HAPTIC",
    "channel": "haptic",
    "applies_to": ["R-SAVER"],
    "when": {"profile": {"response_rate_2h": {"max": 0.3}}},
    "decided_by": "client",
    "confidence": "confirmed",
    "evidence": ["EV-0106"],
}


def channel_transcript(rate: float) -> str:
    rules = RuleSet.from_dict({**DOC, "channels": [HAPTIC]})
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "One lesson, then a streak at risk",
            "platform": "android",
            "start": "2026-01-05",
            "days": 2,
            "install_at": "09:00",
            "profile": {"push_permission": True, "response_rate_2h": rate},
            "lessons": [{"day": 0, "at": "09:10"}],
        }
    )
    return render(scenario, rules, simulate(scenario, rules), names=NAMES)


def test_an_event_on_a_channel_names_the_channel_and_the_channel_rule() -> None:
    row = (
        "| 22:00 | N-STREAK-SAVER Streak saver, haptic channel | push | unknown | published "
        "| EV-0013, EV-0022 | streak_saver_time (inferred) | R-SAVER + R-HAPTIC |"
    )
    assert row in channel_transcript(0.2)


def test_the_channels_table_gives_each_channel_rule_its_label_and_evidence() -> None:
    text = channel_transcript(0.2)
    assert "## Channels" in text
    assert "| R-HAPTIC | haptic | R-SAVER | client | confirmed | EV-0106 |" in text


def test_a_transcript_without_channel_events_has_no_channels_table() -> None:
    assert "## Channels" not in channel_transcript(0.5)
    assert "haptic" not in channel_transcript(0.5)


def test_the_assumptions_table_lists_only_the_parameters_that_were_used() -> None:
    text = transcript()
    assert (
        "| streak_saver_time | 22:00 | inferred | EV-0013 "
        "| Late at night; the hour is not published. |"
    ) in text
    assert "| unused |" not in text


def test_the_totals_table_counts_each_id_and_lists_its_days() -> None:
    assert "| N-STREAK-SAVER Streak saver | 1 | 2 |" in transcript()


def test_the_output_ends_with_exactly_one_newline() -> None:
    text = transcript()
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_the_scenario_description_is_printed_under_the_title() -> None:
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "description": "It tests the streak saver.",
            "platform": "android",
            "start": "2026-01-05",
            "days": 2,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [],
        }
    )
    text = render(scenario, RULES, simulate(scenario, RULES))
    assert "Two lessons, then silence\n\nIt tests the streak saver.\n" in text
