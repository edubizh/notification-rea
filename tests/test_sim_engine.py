from __future__ import annotations

from typing import Any

import pytest

from nrea.sim.engine import simulate
from nrea.sim.model import RuleSet, Scenario

PARAMS: dict[str, Any] = {
    "stop_after_days": {"value": 5, "confidence": "published", "evidence": ["EV-0020"]},
    "streak_saver_time": {"value": "22:00", "confidence": "inferred", "evidence": ["EV-0013"]},
}

REMINDER: dict[str, Any] = {
    "id": "R-REMINDER",
    "emits": "N-PRACTICE-REMINDER",
    "surface": "push",
    "decided_by": "server",
    "at": {"after_last_session_hours": 24},
    "when": {
        "push_permission": True,
        "lesson_today": False,
        "inactive_days_min": 1,
        "inactive_days_max": "$stop_after_days-1",
    },
    "confidence": "published",
    "evidence": ["EV-0004", "EV-0020"],
}

STOP_NOTICE: dict[str, Any] = {
    "id": "R-STOP",
    "emits": "N-REMINDER-STOP-NOTICE",
    "surface": "push",
    "decided_by": "unknown",
    "at": {"after_last_session_hours": 24},
    "when": {
        "push_permission": True,
        "inactive_days_min": "$stop_after_days",
        "inactive_days_max": "$stop_after_days",
    },
    "confidence": "published",
    "evidence": ["EV-0004"],
}

STREAK_SAVER: dict[str, Any] = {
    "id": "R-SAVER",
    "emits": "N-STREAK-SAVER",
    "surface": "push",
    "decided_by": "unknown",
    "at": {"daily_at": "$streak_saver_time"},
    "when": {"push_permission": True, "lesson_today": False, "streak_min": 1},
    "confidence": "published",
    "evidence": ["EV-0013"],
}


def rules(*rule_docs: dict[str, Any]) -> RuleSet:
    return RuleSet.from_dict({"version": 1, "params": PARAMS, "rules": list(rule_docs)})


def scenario(lessons: list[dict[str, Any]], days: int, **overrides: Any) -> Scenario:
    doc: dict[str, Any] = {
        "id": "t",
        "title": "test",
        "platform": "android",
        "start": "2026-01-05",
        "days": days,
        "install_at": "09:00",
        "profile": {"push_permission": True},
        "lessons": lessons,
    }
    doc.update(overrides)
    return Scenario.from_dict(doc)


def sent(events: list[Any]) -> list[tuple[int, str, str]]:
    """(day, HH:MM, id) for everything the product sends or asks; user actions left out."""
    return [(e.day, e.at.strftime("%H:%M"), e.emits) for e in events if e.kind != "user"]


def test_daily_rule_fires_only_on_days_when_its_conditions_hold() -> None:
    events = simulate(scenario([{"day": 0, "at": "09:10"}], days=3), rules(STREAK_SAVER))
    # day 0: lesson done. day 1: streak alive, no lesson. day 2: the streak is already lost.
    assert sent(events) == [(1, "22:00", "N-STREAK-SAVER")]


def test_reminder_comes_24_hours_after_the_last_session_and_repeats_daily() -> None:
    events = simulate(scenario([{"day": 0, "at": "15:00"}], days=3), rules(REMINDER))
    assert sent(events) == [
        (1, "15:00", "N-PRACTICE-REMINDER"),
        (2, "15:00", "N-PRACTICE-REMINDER"),
    ]


def test_a_delay_of_23_5_hours_puts_the_reminder_half_an_hour_before_the_usual_time() -> None:
    early = {**REMINDER, "at": {"after_last_session_hours": 23.5}}
    events = simulate(scenario([{"days": [0, 2], "at": "15:00"}], days=3), rules(early))
    assert sent(events) == [
        (1, "14:30", "N-PRACTICE-REMINDER"),
        (2, "14:30", "N-PRACTICE-REMINDER"),
    ]


def test_practicing_before_the_reminder_is_due_suppresses_it_and_moves_it() -> None:
    lessons = [{"day": 0, "at": "15:00"}, {"day": 1, "at": "08:00"}]
    events = simulate(scenario(lessons, days=3), rules(REMINDER))
    assert sent(events) == [(2, "08:00", "N-PRACTICE-REMINDER")]


def test_practicing_after_the_reminder_does_not_remove_it() -> None:
    lessons = [{"day": 0, "at": "15:00"}, {"day": 1, "at": "20:00"}]
    events = simulate(scenario(lessons, days=3), rules(REMINDER))
    assert sent(events) == [
        (1, "15:00", "N-PRACTICE-REMINDER"),
        (2, "20:00", "N-PRACTICE-REMINDER"),
    ]


def test_reminders_end_with_a_stop_notice_and_then_nothing() -> None:
    events = simulate(scenario([{"day": 0, "at": "15:00"}], days=12), rules(REMINDER, STOP_NOTICE))
    assert sent(events) == [
        (1, "15:00", "N-PRACTICE-REMINDER"),
        (2, "15:00", "N-PRACTICE-REMINDER"),
        (3, "15:00", "N-PRACTICE-REMINDER"),
        (4, "15:00", "N-PRACTICE-REMINDER"),
        (5, "15:00", "N-REMINDER-STOP-NOTICE"),
    ]


def test_reminders_start_again_after_the_user_comes_back() -> None:
    lessons = [{"day": 0, "at": "15:00"}, {"day": 9, "at": "10:00"}]
    events = simulate(scenario(lessons, days=11), rules(REMINDER))
    assert sent(events)[-1] == (10, "10:00", "N-PRACTICE-REMINDER")


def test_no_push_is_sent_without_the_permission() -> None:
    denied = scenario([{"day": 0, "at": "15:00"}], days=4, profile={"push_permission": False})
    assert sent(simulate(denied, rules(REMINDER, STREAK_SAVER))) == []


def test_a_rule_for_another_platform_does_not_fire() -> None:
    ios_only = {**STREAK_SAVER, "platforms": ["ios"]}
    events = simulate(scenario([{"day": 0, "at": "09:10"}], days=3), rules(ios_only))
    assert sent(events) == []


def test_a_rule_relative_to_install_fires_once() -> None:
    primer = {
        "id": "R-PRIMER",
        "emits": "A-IOS-NOTIF-PRIMER",
        "surface": "in_app",
        "decided_by": "client",
        "at": {"after_install_minutes": 2},
        "when": {},
        "confidence": "published",
        "evidence": ["EV-0022"],
    }
    events = simulate(scenario([], days=3), rules(primer))
    assert sent(events) == [(0, "09:02", "A-IOS-NOTIF-PRIMER")]
    assert [e.kind for e in events if e.emits == "A-IOS-NOTIF-PRIMER"] == ["ask"]


def test_a_profile_condition_must_match_the_scenario_profile() -> None:
    smart_only = {**REMINDER, "when": {**REMINDER["when"], "profile": {"smart_scheduling": True}}}
    off = scenario(
        [{"day": 0, "at": "15:00"}],
        days=3,
        profile={"push_permission": True, "smart_scheduling": False},
    )
    assert sent(simulate(off, rules(smart_only))) == []


def test_every_sent_event_carries_its_rule_label_and_evidence() -> None:
    events = simulate(scenario([{"day": 0, "at": "09:10"}], days=2), rules(STREAK_SAVER))
    (event,) = [e for e in events if e.kind == "notification"]
    assert event.rule == "R-SAVER"
    assert event.surface == "push"
    assert event.decided_by == "unknown"
    assert event.confidence == "published"
    assert event.evidence == ("EV-0013",)


def test_an_event_names_the_parameters_it_assumes_with_their_labels() -> None:
    events = simulate(scenario([{"day": 0, "at": "09:10"}], days=2), rules(STREAK_SAVER))
    (event,) = [e for e in events if e.kind == "notification"]
    assert event.assumes == (("streak_saver_time", "inferred"),)


def test_user_actions_are_part_of_the_timeline() -> None:
    events = simulate(scenario([{"day": 0, "at": "09:10"}], days=1), rules())
    assert [(e.kind, e.emits, e.at.strftime("%H:%M")) for e in events] == [
        ("user", "install", "09:00"),
        ("user", "lesson", "09:10"),
    ]


def test_a_range_of_lesson_days_expands_to_one_lesson_per_day() -> None:
    events = simulate(scenario([{"days": [1, 3], "at": "08:00"}], days=5), rules())
    assert [e.day for e in events if e.emits == "lesson"] == [1, 2, 3]


def test_an_unknown_parameter_reference_is_rejected_when_rules_load() -> None:
    broken = {**STREAK_SAVER, "at": {"daily_at": "$no_such_param"}}
    with pytest.raises(ValueError, match="no_such_param"):
        rules(broken)


def test_an_unknown_timing_kind_is_rejected_when_rules_load() -> None:
    broken = {**STREAK_SAVER, "at": {"whenever": 1}}
    with pytest.raises(ValueError, match="whenever"):
        rules(broken)


def test_an_unknown_condition_is_rejected_when_rules_load() -> None:
    broken = {**STREAK_SAVER, "when": {"moon_phase": "full"}}
    with pytest.raises(ValueError, match="moon_phase"):
        rules(broken)


STREAK_GOAL: dict[str, Any] = {
    "id": "R-GOAL",
    "emits": "A-IOS-STREAK-GOAL",
    "surface": "in_app",
    "decided_by": "client",
    "at": {"after_first_lesson_minutes": 1},
    "when": {},
    "confidence": "published",
    "evidence": ["EV-0014"],
}


def test_a_rule_relative_to_the_first_lesson_fires_once_after_it() -> None:
    lessons = [{"day": 0, "at": "09:10"}, {"day": 1, "at": "08:00"}]
    events = simulate(scenario(lessons, days=3), rules(STREAK_GOAL))
    assert sent(events) == [(0, "09:11", "A-IOS-STREAK-GOAL")]


def test_a_rule_relative_to_the_first_lesson_never_fires_without_a_lesson() -> None:
    assert sent(simulate(scenario([], days=3), rules(STREAK_GOAL))) == []
