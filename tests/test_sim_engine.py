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


def rules(
    *rule_docs: dict[str, Any],
    params: dict[str, Any] | None = None,
    channels: tuple[dict[str, Any], ...] = (),
    freezes: dict[str, Any] | None = None,
) -> RuleSet:
    doc: dict[str, Any] = {
        "version": 1,
        "params": {**PARAMS, **(params or {})},
        "rules": list(rule_docs),
        "channels": list(channels),
    }
    if freezes is not None:
        doc["freezes"] = freezes
    return RuleSet.from_dict(doc)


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


# --- A user setting as a parameter --------------------------------------------------------------

ALARM_TIME: dict[str, Any] = {
    "value": "21:00",
    "confidence": "inferred",
    "evidence": ["EV-0098"],
    "setting": True,
}
ALARM: dict[str, Any] = {
    "id": "R-ALARM",
    "emits": "N-STREAK-ALARM",
    "surface": "local",
    "decided_by": "client",
    "at": {"daily_at": "$alarm_time"},
    "when": {},
    "confidence": "confirmed",
    "evidence": ["EV-0099"],
}


def _alarm(user: Scenario) -> Any:
    ruleset = rules(ALARM, params={"alarm_time": ALARM_TIME})
    (event,) = [e for e in simulate(user, ruleset) if e.kind != "user"]
    return event


def test_a_profile_value_replaces_a_setting_and_is_then_no_assumption() -> None:
    event = _alarm(scenario([], days=1, profile={"push_permission": True, "alarm_time": "20:15"}))
    assert (f"{event.at:%H:%M}", event.assumes) == ("20:15", ())


def test_without_a_profile_value_a_setting_keeps_its_default_and_its_label() -> None:
    event = _alarm(scenario([], days=1))
    assert (f"{event.at:%H:%M}", event.assumes) == ("21:00", (("alarm_time", "inferred"),))


def test_a_profile_value_does_not_replace_a_parameter_that_is_no_setting() -> None:
    user = scenario(
        [{"day": 0, "at": "09:10"}],
        days=2,
        profile={"push_permission": True, "streak_saver_time": "08:00"},
    )
    assert sent(simulate(user, rules(STREAK_SAVER))) == [(1, "22:00", "N-STREAK-SAVER")]


# --- Timing at each lesson ----------------------------------------------------------------------

END_OF_LESSON: dict[str, Any] = {
    "id": "R-END",
    "emits": "A-ANDROID-SESSION-END-CONTEXTUAL",
    "surface": "in_app",
    "decided_by": "client",
    "at": {"after_each_lesson_minutes": 1},
    "when": {},
    "confidence": "confirmed",
    "evidence": ["EV-0094"],
}


def test_a_rule_at_the_end_of_each_lesson_fires_after_every_lesson() -> None:
    lessons = [{"day": 0, "at": "09:10"}, {"day": 2, "at": "18:00"}]
    events = simulate(scenario(lessons, days=3), rules(END_OF_LESSON))
    assert sent(events) == [
        (0, "09:11", "A-ANDROID-SESSION-END-CONTEXTUAL"),
        (2, "18:01", "A-ANDROID-SESSION-END-CONTEXTUAL"),
    ]


def test_a_rule_before_each_lesson_sees_the_user_as_they_open_the_app() -> None:
    at_open = {
        **END_OF_LESSON,
        "at": {"before_each_lesson_minutes": 1},
        "when": {"lesson_today": False, "streak_min": 1},
    }
    lessons = [{"day": 0, "at": "10:00"}, {"day": 1, "at": "10:00"}, {"day": 3, "at": "10:00"}]
    events = simulate(scenario(lessons, days=4), rules(at_open))
    # Day 0: no streak yet. Day 1: yesterday's streak and no lesson yet today. Day 3: streak lost.
    assert sent(events) == [(1, "09:59", "A-ANDROID-SESSION-END-CONTEXTUAL")]


# --- Memory per rule: a cap and a growing gap ---------------------------------------------------


def test_a_limit_caps_how_many_times_a_rule_fires() -> None:
    capped = {**END_OF_LESSON, "limit": {"max": 2}}
    events = simulate(scenario([{"days": [0, 4], "at": "09:10"}], days=5), rules(capped))
    assert [day for day, _, _ in sent(events)] == [0, 1]


def test_a_limit_spaces_events_by_the_gap_for_how_many_came_before() -> None:
    spaced = {**END_OF_LESSON, "limit": {"gaps_days": [1, 3]}}
    events = simulate(scenario([{"days": [0, 9], "at": "09:10"}], days=10), rules(spaced))
    # No gap before the first; 1 day after one event; 3 days after two or more (the last repeats).
    assert [day for day, _, _ in sent(events)] == [0, 1, 4, 7]


def test_a_gap_counts_calendar_days_not_hours() -> None:
    spaced = {**END_OF_LESSON, "limit": {"gaps_days": [1]}}
    lessons = [{"day": 0, "at": "23:00"}, {"day": 1, "at": "08:00"}]
    assert [day for day, _, _ in sent(simulate(scenario(lessons, days=2), rules(spaced)))] == [0, 1]


# --- A rule that follows another rule -----------------------------------------------------------

SAVER_COPY: dict[str, Any] = {
    "id": "R-COPY",
    "emits": "N-STREAK-SAVER",
    "surface": "local",
    "decided_by": "client",
    "at": {"follows": {"rules": ["R-SAVER"], "minutes": 60}},
    "when": {"lesson_today": False},
    "confidence": "inferred",
    "evidence": ["EV-0078"],
}


def test_a_follow_on_rule_fires_minutes_after_each_event_of_its_source() -> None:
    events = simulate(
        scenario([{"day": 0, "at": "09:10"}], days=3), rules(STREAK_SAVER, SAVER_COPY)
    )
    assert sent(events) == [(1, "22:00", "N-STREAK-SAVER"), (1, "23:00", "N-STREAK-SAVER")]
    assert [e.rule for e in events if e.kind != "user"] == ["R-SAVER", "R-COPY"]


def test_a_follow_on_rule_can_fire_at_a_clock_time_on_the_source_day() -> None:
    late = {**SAVER_COPY, "at": {"follows": {"rules": ["R-SAVER"], "clock": "23:50"}}}
    events = simulate(scenario([{"day": 0, "at": "09:10"}], days=3), rules(STREAK_SAVER, late))
    assert sent(events)[-1] == (1, "23:50", "N-STREAK-SAVER")


def test_a_clock_follow_on_rule_with_before_follows_only_sources_that_came_earlier() -> None:
    def late_after(before: str) -> dict[str, Any]:
        follows = {"rules": ["R-COPY"], "clock": "23:50", "before": before}
        return {**SAVER_COPY, "id": "R-LATE", "at": {"follows": follows}}

    user = scenario([{"day": 0, "at": "09:10"}], days=3)
    # The copy reaches the phone at 23:00, which is not before 23:00.
    assert [
        e.rule
        for e in simulate(user, rules(STREAK_SAVER, SAVER_COPY, late_after("23:00")))
        if e.kind != "user"
    ] == ["R-SAVER", "R-COPY"]
    late = simulate(user, rules(STREAK_SAVER, SAVER_COPY, late_after("23:30")))
    assert sent(late)[-1] == (1, "23:50", "N-STREAK-SAVER")


def test_a_follow_on_rule_still_checks_its_own_conditions() -> None:
    lessons = [{"day": 0, "at": "09:10"}, {"day": 1, "at": "22:30"}]
    events = simulate(scenario(lessons, days=2), rules(STREAK_SAVER, SAVER_COPY))
    assert sent(events) == [(1, "22:00", "N-STREAK-SAVER")]


def test_a_follow_on_rule_may_come_before_its_source_in_the_file() -> None:
    user = scenario([{"day": 0, "at": "09:10"}], days=3)
    assert simulate(user, rules(SAVER_COPY, STREAK_SAVER)) == simulate(
        user, rules(STREAK_SAVER, SAVER_COPY)
    )


PRIMER: dict[str, Any] = {
    "id": "R-PRIMER",
    "emits": "A-ANDROID-NOTIF-PRIMER",
    "surface": "in_app",
    "decided_by": "client",
    "at": {"after_install_minutes": 3},
    "when": {},
    "confidence": "inferred",
    "evidence": ["EV-0081"],
}


def test_a_rule_can_wait_until_another_rule_fired_some_days_before() -> None:
    later = {**END_OF_LESSON, "when": {"after_rule": {"rule": "R-PRIMER", "days_min": 3}}}
    events = simulate(scenario([{"days": [0, 4], "at": "09:10"}], days=5), rules(PRIMER, later))
    assert [day for day, _, emits in sent(events) if emits != "A-ANDROID-NOTIF-PRIMER"] == [3, 4]


def test_a_rule_that_waits_for_another_never_fires_without_it() -> None:
    later = {**END_OF_LESSON, "when": {"after_rule": {"rule": "R-PRIMER"}}}
    ios_primer = {**PRIMER, "platforms": ["ios"]}
    events = simulate(scenario([{"day": 0, "at": "09:10"}], days=1), rules(ios_primer, later))
    assert sent(events) == []


def test_a_reference_to_an_unknown_rule_is_rejected_when_rules_load() -> None:
    broken = {**SAVER_COPY, "at": {"follows": {"rules": ["R-NOWHERE"], "minutes": 60}}}
    with pytest.raises(ValueError, match="R-NOWHERE"):
        rules(broken)


def test_rules_that_wait_for_each_other_in_a_circle_are_rejected() -> None:
    first = {**SAVER_COPY, "id": "R-A", "at": {"follows": {"rules": ["R-B"], "minutes": 1}}}
    second = {**SAVER_COPY, "id": "R-B", "at": {"follows": {"rules": ["R-A"], "minutes": 1}}}
    with pytest.raises(ValueError, match="circle"):
        rules(first, second)


# --- A channel on an event ----------------------------------------------------------------------

HAPTIC: dict[str, Any] = {
    "id": "R-HAPTIC",
    "channel": "haptic",
    "applies_to": ["R-REMINDER"],
    "when": {"profile": {"response_rate_2h": {"max": 0.3}}},
    "decided_by": "client",
    "confidence": "confirmed",
    "evidence": ["EV-0106"],
}


def _reminders(rate: float) -> list[Any]:
    user = scenario(
        [{"day": 0, "at": "15:00"}],
        days=2,
        profile={"push_permission": True, "response_rate_2h": rate},
    )
    return [e for e in simulate(user, rules(REMINDER, channels=(HAPTIC,))) if e.kind != "user"]


def test_a_channel_rule_puts_the_events_it_applies_to_on_its_channel() -> None:
    (event,) = _reminders(0.2)
    assert (event.channel, event.channel_rule) == ("haptic", "R-HAPTIC")


def test_a_channel_rule_leaves_an_event_alone_when_its_conditions_fail() -> None:
    (event,) = _reminders(0.5)
    assert (event.channel, event.channel_rule) == ("", "")


def test_a_channel_rule_must_apply_to_rules_that_exist() -> None:
    with pytest.raises(ValueError, match="R-NOWHERE"):
        rules(REMINDER, channels=({**HAPTIC, "applies_to": ["R-NOWHERE"]},))


# --- New conditions -----------------------------------------------------------------------------

DAILY_17: dict[str, Any] = {
    "id": "R-DAILY",
    "emits": "N-PRACTICE-REMINDER",
    "surface": "local",
    "decided_by": "client",
    "at": {"daily_at": "17:00"},
    "when": {},
    "confidence": "confirmed",
    "evidence": ["EV-0085"],
}


def _days_fired(
    when: dict[str, Any], lessons: list[dict[str, Any]], days: int, **profile: Any
) -> list[int]:
    user = scenario(lessons, days=days, profile={"push_permission": True, **profile})
    return [day for day, _, _ in sent(simulate(user, rules({**DAILY_17, "when": when})))]


def test_streak_max_holds_while_the_streak_is_at_most_that() -> None:
    lessons = [{"days": [0, 1], "at": "09:10"}]
    assert _days_fired({"streak_max": 0}, lessons, days=5) == [3, 4]


def test_last_lesson_within_hours_counts_from_the_last_lesson() -> None:
    lessons = [{"day": 0, "at": "18:00"}]
    # 17:00 is 23 hours later on day 1, 47 on day 2, 71 on day 3. Day 0 has no lesson by 17:00.
    assert _days_fired({"last_lesson_within_hours": 48}, lessons, days=4) == [1, 2]


def test_weekday_holds_on_that_day_of_the_week_only() -> None:
    # The test scenario starts on Monday 2026-01-05, and Monday is weekday 0.
    assert _days_fired({"weekday": 0}, [], days=15) == [0, 7, 14]
    assert _days_fired({"weekday": 6}, [], days=15) == [6, 13]


def test_weekday_can_be_a_parameter() -> None:
    user = scenario([], days=8)
    weekly = {**DAILY_17, "when": {"weekday": "$weekly_day"}}
    params = {"weekly_day": {"value": 2, "confidence": "inferred", "note": "a placeholder day"}}
    events = simulate(user, rules(weekly, params=params))
    assert [day for day, _, _ in sent(events)] == [2]
    assert [event.assumes for event in events if event.kind != "user"] == [
        (("weekly_day", "inferred"),)
    ]


def test_days_since_install_min_holds_from_that_many_calendar_days_after_the_install() -> None:
    assert _days_fired({"days_since_install_min": 3}, [], days=6) == [3, 4, 5]
    assert _days_fired({"days_since_install_min": 0}, [], days=2) == [0, 1]


def test_a_weekday_outside_the_week_is_rejected_when_rules_load() -> None:
    with pytest.raises(ValueError, match="weekday"):
        rules({**DAILY_17, "when": {"weekday": 7}})


def test_weekday_not_holds_on_every_other_day_of_the_week() -> None:
    # The test scenario starts on Monday 2026-01-05, so Saturday, weekday 5, is day 5 and day 12.
    assert _days_fired({"weekday_not": 5}, [], days=14) == [0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 13]


def test_weekday_not_can_be_a_parameter() -> None:
    user = scenario([], days=7)
    daily = {**DAILY_17, "when": {"weekday_not": "$weekly_day"}}
    params = {"weekly_day": {"value": 2, "confidence": "inferred", "note": "a placeholder day"}}
    events = simulate(user, rules(daily, params=params))
    assert [day for day, _, _ in sent(events)] == [0, 1, 3, 4, 5, 6]
    assert {event.assumes for event in events if event.kind != "user"} == {
        (("weekly_day", "inferred"),)
    }


def test_a_weekday_not_outside_the_week_is_rejected_when_rules_load() -> None:
    with pytest.raises(ValueError, match="weekday_not"):
        rules({**DAILY_17, "when": {"weekday_not": 7}})


def test_a_profile_condition_with_a_list_accepts_any_of_its_values() -> None:
    when = {"profile": {"maker": ["samsung", "google", "motorola"]}}
    assert _days_fired(when, [], days=1, maker="google") == [0]
    assert _days_fired(when, [], days=1, maker="other") == []
    assert _days_fired(when, [], days=1) == []


@pytest.mark.parametrize(
    ("bound", "value", "fires"),
    [
        ({"max": 0.3}, 0.3, True),
        ({"max": 0.3}, 0.31, False),
        ({"above": 0.5}, 0.5, False),
        ({"above": 0.5}, 0.51, True),
        ({"min": 0.01}, 0.01, True),
        ({"min": 0.01}, 0.0, False),
    ],
)
def test_a_profile_condition_with_a_bound_compares_the_profile_number(
    bound: dict[str, float], value: float, fires: bool
) -> None:
    assert _days_fired({"profile": {"rate": bound}}, [], days=1, rate=value) == (
        [0] if fires else []
    )


def test_a_profile_condition_with_a_bound_fails_when_the_profile_has_no_number() -> None:
    assert _days_fired({"profile": {"rate": {"max": 0.3}}}, [], days=1) == []


# --- Streak freezes (Q-057) ---------------------------------------------------------------------

FREE_FREEZE: dict[str, Any] = {
    "id": "R-FREE-FREEZE",
    "emits": "N-FREE-STREAK-FREEZE",
    "surface": "in_app",
    "decided_by": "client",
    "at": {"before_each_lesson_minutes": 1},
    "when": {"freezes_max": 0},
    "gives": "streak_freeze",
    "confidence": "confirmed",
    "evidence": ["EV-0108"],
}

FREEZES_SETTING: dict[str, Any] = {
    "streak_freezes": {
        "value": 1,
        "confidence": "inferred",
        "evidence": ["EV-0042"],
        "setting": True,
    }
}


def _saver_days(
    lessons: list[dict[str, Any]], days: int, *extra: dict[str, Any], **kw: Any
) -> list[int]:
    events = simulate(scenario(lessons, days=days), rules(STREAK_SAVER, *extra, **kw))
    return [day for day, _, emits in sent(events) if emits == "N-STREAK-SAVER"]


def test_a_freeze_keeps_the_streak_alive_through_the_day_it_covers() -> None:
    lesson = [{"day": 0, "at": "09:10"}]
    assert _saver_days(lesson, 4) == [1]
    # Day 1 is missed and frozen, so the streak is still alive on day 2. Day 2 has none left.
    assert _saver_days(lesson, 4, freezes={"start": 1}) == [1, 2]
    assert _saver_days(lesson, 5, freezes={"start": 2}) == [1, 2, 3]


def test_streak_frozen_holds_on_the_day_after_a_covered_day() -> None:
    user = scenario([{"day": 0, "at": "09:10"}], days=5)
    ruleset = rules({**DAILY_17, "when": {"streak_frozen": True}}, freezes={"start": 2})
    assert [day for day, _, _ in sent(simulate(user, ruleset))] == [2, 3]


def test_an_event_that_relies_on_a_frozen_day_assumes_the_freezes() -> None:
    lesson = [{"day": 0, "at": "09:10"}]
    ruleset = rules(STREAK_SAVER, params=FREEZES_SETTING, freezes={"start": "$streak_freezes"})
    first, second = [e for e in simulate(scenario(lesson, days=4), ruleset) if e.kind != "user"]
    assert first.assumes == (("streak_saver_time", "inferred"),)
    assert second.assumes == (("streak_saver_time", "inferred"), ("streak_freezes", "inferred"))
    stated = scenario(lesson, days=4, profile={"push_permission": True, "streak_freezes": 1})
    assert all(("streak_freezes", "inferred") not in e.assumes for e in simulate(stated, ruleset))


def test_a_rule_that_gives_a_freeze_adds_one_to_the_count() -> None:
    lesson = [{"day": 0, "at": "09:10"}]
    assert _saver_days(lesson, 4, FREE_FREEZE, freezes={"start": 0}) == [1, 2]


def test_freezes_max_holds_while_the_count_is_at_most_that() -> None:
    # Day 0 gives one, held on days 1 and 2. Day 3 uses it, day 4 ends the streak, day 5 gives one.
    lessons = [{"days": [0, 2], "at": "09:10"}, {"day": 5, "at": "09:10"}]
    events = simulate(scenario(lessons, days=6), rules(FREE_FREEZE, freezes={"start": 0}))
    assert sent(events) == [
        (0, "09:09", "N-FREE-STREAK-FREEZE"),
        (5, "09:09", "N-FREE-STREAK-FREEZE"),
    ]


def test_rules_that_give_freezes_run_before_the_rules_that_read_the_streak() -> None:
    ruleset = rules(STREAK_SAVER, FREE_FREEZE, freezes={"start": 0})
    assert [rule.id for rule in ruleset.in_order] == ["R-FREE-FREEZE", "R-SAVER"]


def test_a_rule_alone_keeps_the_rules_that_give_freezes_when_it_reads_the_streak() -> None:
    ruleset = rules(STREAK_SAVER, REMINDER, FREE_FREEZE, freezes={"start": 0})
    assert {rule.id for rule in ruleset.for_rule("R-SAVER").rules} == {"R-SAVER", "R-FREE-FREEZE"}
    assert {rule.id for rule in ruleset.for_rule("R-REMINDER").rules} == {"R-REMINDER"}


def test_a_channel_that_reads_the_streak_keeps_the_rules_that_give_freezes() -> None:
    on_streak = {**HAPTIC, "when": {"streak_max": 0}}
    ruleset = rules(REMINDER, FREE_FREEZE, channels=(on_streak,), freezes={"start": 0})
    assert {rule.id for rule in ruleset.for_rule("R-REMINDER").rules} == {
        "R-REMINDER",
        "R-FREE-FREEZE",
    }


def test_an_unknown_gift_is_rejected_when_rules_load() -> None:
    with pytest.raises(ValueError, match="gives"):
        rules({**FREE_FREEZE, "gives": "gems"})


# --- an open of the app with no lesson (Q-050) --------------------------------------------------


def test_a_scenario_lists_the_opens_of_the_app_in_time_order() -> None:
    user = scenario([], days=9, opens=[{"day": 8, "at": "20:00"}, {"day": 3, "at": "04:08"}])
    assert [f"{at:%d %H:%M}" for at in user.opens] == ["08 04:08", "13 20:00"]


def test_an_open_while_the_phone_is_off_is_refused() -> None:
    off = [{"from": {"day": 1, "at": "08:00"}, "to": {"day": 1, "at": "20:00"}}]
    with pytest.raises(ValueError, match="open"):
        scenario([], days=3, phone_off=off, opens=[{"day": 1, "at": "09:00"}])


def test_an_open_without_a_network_is_allowed() -> None:
    user = scenario(
        [],
        days=3,
        no_network=[{"from": {"day": 0, "at": "10:00"}}],
        opens=[{"day": 1, "at": "09:00"}],
    )
    assert user.is_offline(user.opens[0])


def test_the_timeline_shows_the_open() -> None:
    events = simulate(scenario([], days=2, opens=[{"day": 1, "at": "09:00"}]), rules())
    assert [(e.day, f"{e.at:%H:%M}", e.emits) for e in events if e.kind == "user"] == [
        (0, "09:00", "install"),
        (1, "09:00", "open"),
    ]


def test_opened_within_days_counts_from_the_last_lesson_or_open() -> None:
    lesson = [{"day": 0, "at": "09:10"}]
    within = {"opened_within_days": 6}
    # The lesson of day 0 holds to day 6. The open of day 8 holds from day 8 to day 14.
    assert _days_fired(within, lesson, days=16) == [0, 1, 2, 3, 4, 5, 6]
    user = scenario(lesson, days=16, opens=[{"day": 8, "at": "09:00"}])
    events = simulate(user, rules({**DAILY_17, "when": within}))
    assert [day for day, _, _ in sent(events)] == [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14]


def test_an_open_counts_only_from_its_own_moment() -> None:
    lesson = [{"day": 0, "at": "09:10"}]
    user = scenario(lesson, days=16, opens=[{"day": 8, "at": "20:00"}])
    events = simulate(user, rules({**DAILY_17, "when": {"opened_within_days": 6}}))
    # At 17:00 on day 8 the open has not come yet, and on day 15 it is seven days back.
    assert [day for day, _, _ in sent(events)] == [0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14]


def test_the_install_is_an_open_and_a_contact_is_not() -> None:
    assert _days_fired({"opened_within_days": 2}, [], days=5) == [0, 1, 2]
    user = scenario([], days=5, contacts=[{"day": 3, "at": "09:00"}])
    events = simulate(user, rules({**DAILY_17, "when": {"opened_within_days": 2}}))
    assert [day for day, _, _ in sent(events)] == [0, 1, 2]


def test_streak_lost_holds_while_the_streak_is_0_after_a_lesson() -> None:
    lessons = [{"days": [0, 1], "at": "09:10"}]
    assert _days_fired({"streak_lost": True}, lessons, days=5) == [3, 4]
    # Before the first lesson there is no streak to lose.
    assert _days_fired({"streak_lost": True}, [{"day": 3, "at": "09:10"}], days=6) == [5]
    assert _days_fired({"streak_lost": True}, [], days=4) == []
    assert _days_fired({"streak_lost": False}, lessons, days=5) == [0, 1, 2]


def test_a_freeze_puts_off_the_loss_of_the_streak() -> None:
    user = scenario([{"day": 0, "at": "09:10"}], days=5)
    ruleset = rules({**DAILY_17, "when": {"streak_lost": True}}, freezes={"start": 1})
    # Day 1 is frozen, day 2 is the last on which the streak can be saved.
    assert [day for day, _, _ in sent(simulate(user, ruleset))] == [3, 4]


def test_a_rule_on_a_lost_streak_runs_after_the_rules_that_give_freezes() -> None:
    lost = {**DAILY_17, "id": "R-LOST", "when": {"streak_lost": True}}
    ruleset = rules(lost, FREE_FREEZE, freezes={"start": 0})
    assert [rule.id for rule in ruleset.in_order] == ["R-FREE-FREEZE", "R-LOST"]


# The count of inactive days written as {days, contacts}: it also runs from the scenario's
# contacts, as the reminder's timing does. PARAMS stops after 5 days.
STOP_SWITCH: dict[str, Any] = {
    "contact_moves_stop": {
        "value": True,
        "confidence": "inferred",
        "evidence": ["EV-0322"],
        "note": "a switch for the tests",
    }
}
FROM_CONTACT: dict[str, Any] = {"after_last_session_hours": {"hours": 24, "contacts": True}}


def _counted(days: Any, contacts: Any = "$contact_moves_stop") -> dict[str, Any]:
    return {"days": days, "contacts": contacts}


def _stop_rules(contacts: Any = "$contact_moves_stop", switch: bool = True) -> RuleSet:
    reminder = {
        **REMINDER,
        "at": FROM_CONTACT,
        "when": {
            "push_permission": True,
            "lesson_today": False,
            "inactive_days_max": _counted("$stop_after_days-1", contacts),
        },
    }
    notice = {
        **STOP_NOTICE,
        "at": FROM_CONTACT,
        "when": {
            "push_permission": True,
            "inactive_days_min": _counted("$stop_after_days", contacts),
            "inactive_days_max": _counted("$stop_after_days", contacts),
        },
    }
    param = {**STOP_SWITCH["contact_moves_stop"], "value": switch}
    return rules(reminder, notice, params={"contact_moves_stop": param})


def test_the_count_of_inactive_days_can_run_from_a_contact() -> None:
    user = scenario([{"day": 0, "at": "15:00"}], days=10, contacts=[{"day": 2, "at": "20:00"}])
    # Two reminders count from the lesson. The contact of day 2 moves the reminder to 20:00 and
    # starts the count again: four more reminders, and the notice five days after the contact.
    assert sent(simulate(user, _stop_rules())) == [
        (1, "15:00", "N-PRACTICE-REMINDER"),
        (2, "15:00", "N-PRACTICE-REMINDER"),
        (3, "20:00", "N-PRACTICE-REMINDER"),
        (4, "20:00", "N-PRACTICE-REMINDER"),
        (5, "20:00", "N-PRACTICE-REMINDER"),
        (6, "20:00", "N-PRACTICE-REMINDER"),
        (7, "20:00", "N-REMINDER-STOP-NOTICE"),
    ]


def test_with_the_switch_off_the_count_runs_from_the_lessons_alone() -> None:
    user = scenario([{"day": 0, "at": "15:00"}], days=10, contacts=[{"day": 2, "at": "20:00"}])
    lessons_alone = [
        (1, "15:00", "N-PRACTICE-REMINDER"),
        (2, "15:00", "N-PRACTICE-REMINDER"),
        (3, "20:00", "N-PRACTICE-REMINDER"),
        (4, "20:00", "N-PRACTICE-REMINDER"),
        (5, "20:00", "N-REMINDER-STOP-NOTICE"),
    ]
    assert sent(simulate(user, _stop_rules(contacts=False))) == lessons_alone
    assert sent(simulate(user, _stop_rules(switch=False))) == lessons_alone


def test_a_contact_after_the_stop_brings_the_reminders_and_a_second_notice() -> None:
    user = scenario([{"day": 0, "at": "15:00"}], days=16, contacts=[{"day": 8, "at": "10:00"}])
    events = sent(simulate(user, _stop_rules()))
    assert events[:5] == [
        (1, "15:00", "N-PRACTICE-REMINDER"),
        (2, "15:00", "N-PRACTICE-REMINDER"),
        (3, "15:00", "N-PRACTICE-REMINDER"),
        (4, "15:00", "N-PRACTICE-REMINDER"),
        (5, "15:00", "N-REMINDER-STOP-NOTICE"),
    ]
    # Nothing on days 6 to 8. The contact of day 8 is followed by four reminders and a notice.
    assert events[5:] == [
        (9, "10:00", "N-PRACTICE-REMINDER"),
        (10, "10:00", "N-PRACTICE-REMINDER"),
        (11, "10:00", "N-PRACTICE-REMINDER"),
        (12, "10:00", "N-PRACTICE-REMINDER"),
        (13, "10:00", "N-REMINDER-STOP-NOTICE"),
    ]


def test_a_contact_counts_from_its_own_moment_on() -> None:
    daily = {**DAILY_17, "when": {"inactive_days_min": _counted(1, True)}}
    late = scenario([], days=5, contacts=[{"day": 3, "at": "20:00"}])
    early = scenario([], days=5, contacts=[{"day": 3, "at": "09:00"}])
    # At 17:00 on day 3 a contact of 20:00 has not come yet; one of 09:00 makes it day 0.
    assert [day for day, _, _ in sent(simulate(late, rules(daily)))] == [1, 2, 3, 4]
    assert [day for day, _, _ in sent(simulate(early, rules(daily)))] == [1, 2, 4]


def test_an_event_whose_count_ran_from_a_contact_assumes_the_switch() -> None:
    user = scenario([{"day": 0, "at": "15:00"}], days=10, contacts=[{"day": 2, "at": "20:00"}])
    events = [event for event in simulate(user, _stop_rules()) if event.kind != "user"]
    switch = ("contact_moves_stop", "inferred")
    # The reminders of days 1 and 2 count from the lesson; from day 3 the contact shortens the
    # count, and those events say so.
    assert [switch in event.assumes for event in events] == [False, False, *[True] * 5]


def test_a_contact_on_a_lesson_day_changes_no_count_and_is_no_assumption() -> None:
    user = scenario([{"day": 0, "at": "15:00"}], days=4, contacts=[{"day": 0, "at": "20:00"}])
    daily = {**DAILY_17, "when": {"inactive_days_min": _counted(1)}}
    events = [e for e in simulate(user, rules(daily, params=STOP_SWITCH)) if e.kind != "user"]
    assert [event.day for event in events] == [1, 2, 3]
    assert all(("contact_moves_stop", "inferred") not in event.assumes for event in events)
