"""The simulator's data in the repo: rules, scenarios and the generated transcripts."""

from __future__ import annotations

from dataclasses import replace

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.model import CONDITIONS, Scenario

from .conftest import REPO

PATHS = RepoPaths(REPO)
REGENERATE = "run `uv run nrea sim run --all --write`"


def sent(scenario_id: str) -> list[tuple[int, str]]:
    _, _, events = files.simulate_scenario(PATHS, scenario_id)
    return [(e.day, e.emits) for e in events if e.kind != "user"]


def sent_at(scenario_id: str, emits: str) -> list[tuple[int, str]]:
    """(day, HH:MM) of every event with this catalog id."""
    _, _, events = files.simulate_scenario(PATHS, scenario_id)
    return [(e.day, f"{e.at:%H:%M}") for e in events if e.emits == emits]


def test_the_repo_has_the_scenarios_the_plan_names() -> None:
    wanted = {"new-user-ios", "active", "at-risk", "lapsed", "returning", "clock-run", "fixed-time"}
    assert wanted | {"new-user-web"} <= set(files.load_scenarios(PATHS))


def asks_of(profile_change: dict[str, object]) -> list[str]:
    """The asks the web new user gets, with some profile settings changed."""
    scenario = files.load_scenarios(PATHS)["new-user-web"]
    variant = replace(scenario, profile={**scenario.profile, **profile_change})
    return [e.emits for e in simulate(variant, files.load_ruleset(PATHS)) if e.kind == "ask"]


def test_the_web_new_user_is_asked_in_the_observed_order() -> None:
    # The walk of 2026-11-30 declined at the primer (EV-0040), and so does the scenario.
    assert asks_of({}) == ["A-WEB-MOTIVATION-QUESTION", "A-WEB-DAILY-GOAL", "A-WEB-NOTIF-PRIMER"]


def test_accepting_the_web_primer_leads_to_the_browser_dialog() -> None:
    assert asks_of({"primer_answer": "accept"})[-2:] == [
        "A-WEB-NOTIF-PRIMER",
        "A-WEB-OS-NOTIF-PERMISSION",
    ]


def test_a_web_user_who_declined_gets_no_push() -> None:
    assert [emits for _, emits in sent("new-user-web") if emits.startswith("N-")] == []


def test_committed_transcripts_match_the_rules_and_scenarios() -> None:
    for scenario_id in files.load_scenarios(PATHS):
        path = PATHS.transcripts / f"{scenario_id}.md"
        assert path.is_file(), f"{path.name} is missing: {REGENERATE}"
        assert path.read_text(encoding="utf-8") == files.render_scenario(PATHS, scenario_id), (
            f"{path.name} is stale: {REGENERATE}"
        )


def test_there_is_no_transcript_without_a_scenario() -> None:
    transcripts = {path.stem for path in PATHS.transcripts.glob("*.md")} - {"README"}
    assert transcripts == set(files.load_scenarios(PATHS))


def test_transcripts_use_the_catalog_names() -> None:
    assert "N-PRACTICE-REMINDER Daily practice reminder" in files.render_scenario(PATHS, "lapsed")


def pushed_at(scenario_id: str, emits: str) -> list[tuple[int, str]]:
    """(day, HH:MM) of every event with this catalog id that is not an email."""
    _, _, events = files.simulate_scenario(PATHS, scenario_id)
    return [(e.day, f"{e.at:%H:%M}") for e in events if e.emits == emits and e.surface != "email"]


def test_a_lapsed_user_gets_reminders_the_stop_notice_and_one_come_back_push() -> None:
    # The scenario's last lesson is on day 6, so day 7 is the first inactive day. After the stop
    # notice the rules send one more push, the come-back push six days later (Q-097), and after
    # it nothing but email to the end of the forty days.
    params = files.load_ruleset(PATHS).params
    stop = params["stop_after_days"].value
    back = params["reactivation_after_days"].value
    _, _, events = files.simulate_scenario(PATHS, "lapsed")
    reminders = [day for day, _ in pushed_at("lapsed", "N-PRACTICE-REMINDER") if day > 6]
    notices = [day for day, _ in pushed_at("lapsed", "N-REMINDER-STOP-NOTICE")]
    assert reminders == list(range(7, 6 + stop))
    assert notices == [6 + stop]
    assert [day for day, _ in pushed_at("lapsed", "N-COMEBACK-PUSHES")] == [6 + back]
    assert (stop, back) == (7, 13)
    later = [e for e in events if e.kind != "user" and e.surface != "email" and e.day > 6 + stop]
    assert [(e.day, e.rule) for e in later] == [(6 + back, "R-REACTIVATION-PUSH")]


def test_with_smart_scheduling_on_the_reminder_comes_half_an_hour_before_the_last_lesson() -> None:
    # The lapsed user's last lesson is on day 6 at 18:00, and the published delay is 23.5 hours.
    during_the_lapse = {at for day, at in pushed_at("lapsed", "N-PRACTICE-REMINDER") if day > 6}
    assert during_the_lapse == {"17:30"}


def test_with_smart_scheduling_off_every_reminder_comes_at_the_default_time() -> None:
    # The fixed-time user practices at 08:00, 09:10, 12:00 and 20:00, never at the default time.
    default = files.load_ruleset(PATHS).params["reminder_time"].value
    assert {at for _, at in sent_at("fixed-time", "N-PRACTICE-REMINDER")} == {default}


def test_with_smart_scheduling_off_only_a_lesson_before_the_reminder_time_prevents_it() -> None:
    reminded = {day for day, _ in sent_at("fixed-time", "N-PRACTICE-REMINDER")}
    # Days 1, 2 and 6: a lesson in the morning. Days 3 and 4: a lesson in the evening.
    assert reminded & {1, 2, 3, 4, 6} == {3, 4}


def test_with_smart_scheduling_off_the_reminders_end_with_a_stop_notice_at_that_time() -> None:
    # The scenario's last lesson is on day 6, so day 7 is the first inactive day.
    ruleset = files.load_ruleset(PATHS)
    stop = ruleset.params["stop_after_days"].value
    default = ruleset.params["reminder_time"].value
    reminded = [day for day, _ in sent_at("fixed-time", "N-PRACTICE-REMINDER") if day > 6]
    assert reminded == list(range(7, 6 + stop))
    assert sent_at("fixed-time", "N-REMINDER-STOP-NOTICE") == [(6 + stop, default)]


def test_a_user_with_a_steady_hour_is_reminded_half_an_hour_before_it() -> None:
    # The active user practices at 08:00 from day 1 on, with one late day. Day 1's reminder still
    # follows the first lesson, which was at 08:10.
    reminders = pushed_at("active", "N-PRACTICE-REMINDER")
    assert {at for day, at in reminders if day > 1} == {"07:30"}
    assert len(reminders) == 12


def test_a_steady_morning_learner_gets_a_reminder_email_before_each_mornings_lesson() -> None:
    # The email comes 23.5 hours after the last lesson, half an hour before the next morning's.
    # None on a Saturday (days 5 and 12), and none on day 6: its lesson at 08:00 comes before the
    # email that the late lesson of day 5 would bring at 20:30.
    assert [(d, r) for d, r in emails("active") if r != "R-EMAIL-WEEKLY-PROGRESS"] == [
        (day, "R-EMAIL-PRACTICE-REMINDER") for day in (1, 2, 3, 4, 7, 8, 9, 10, 11, 13)
    ]
    assert [(d, r) for d, r in emails("active") if r == "R-EMAIL-WEEKLY-PROGRESS"] == [
        (12, "R-EMAIL-WEEKLY-PROGRESS")
    ]


def test_a_lesson_earlier_than_the_moved_reminder_prevents_it() -> None:
    # Day 5's lesson is at 21:00, so day 6's reminder would be due at 20:30. The lesson is at 08:00.
    assert 6 not in {day for day, _ in pushed_at("active", "N-PRACTICE-REMINDER")}


def test_the_streak_saver_comes_at_the_published_hour() -> None:
    saver = files.load_ruleset(PATHS).params["streak_saver_time"]
    assert (saver.value, saver.confidence) == ("22:00", "published")
    assert {at for _, at in sent_at("lapsed", "N-STREAK-SAVER")} == {"22:00"}


def test_the_ios_new_user_is_asked_in_the_published_order() -> None:
    asks = [emits for _, emits in sent("new-user-ios") if emits.startswith("A-")]
    assert asks == [
        "A-IOS-MOTIVATION-QUESTION",
        "A-IOS-GOAL-COMMITMENT",
        "A-IOS-NOTIF-PRIMER",
        "A-IOS-OS-NOTIF-PERMISSION",
        "A-IOS-WIDGET-PROMO",
        "A-IOS-STREAK-GOAL",
    ]


def rules_on_day(scenario_id: str, day: int) -> list[tuple[str, str]]:
    """(HH:MM, rule) of everything sent or asked on one day."""
    _, _, events = files.simulate_scenario(PATHS, scenario_id)
    return [(f"{e.at:%H:%M}", e.rule) for e in events if e.day == day and e.kind != "user"]


def test_on_android_a_missed_day_with_every_extra_on_brings_nine_events() -> None:
    # No 23:50 copy: it follows the streak saver's one-hour copy only if that copy comes before
    # 23:00 (EV-0155), and a streak saver at 22:00 has its copy at 23:00.
    assert rules_on_day("android-everything-on", 5) == [
        ("08:00", "R-PRACTICE-REMINDER"),
        ("09:00", "R-ANDROID-RESEND-PRACTICE"),
        ("12:00", "R-ANDROID-ICON-NOON"),
        ("17:00", "R-ANDROID-LOCAL-PRACTICE-REMINDER"),
        ("18:00", "R-ANDROID-ICON-EVENING"),
        ("21:00", "R-ANDROID-ICON-NIGHT"),
        ("22:00", "R-STREAK-SAVER"),
        ("22:00", "R-ANDROID-STREAK-ALARM"),
        ("23:00", "R-ANDROID-RESEND-STREAK-SAVER"),
    ]


def _variant(scenario_id: str, **profile: object) -> list[str]:
    """The rules that fire for a scenario with some profile settings changed."""
    scenario = files.load_scenarios(PATHS)[scenario_id]
    variant = replace(scenario, profile={**scenario.profile, **profile})
    return [e.rule for e in simulate(variant, files.load_ruleset(PATHS)) if e.kind != "user"]


def test_the_free_freeze_at_app_open_goes_to_a_user_unlikely_to_return() -> None:
    # yp7.a gives one at a return probability of 0.5 or less, never above (EV-0152).
    for arm in ("OLD_CONTROL", "COOLDOWN"):
        unlikely = _variant("android-everything-on", free_freeze_arm=arm, return_probability=0.3)
        likely = _variant("android-everything-on", free_freeze_arm=arm, return_probability=0.7)
        assert any(rule.startswith("R-ANDROID-FREE-FREEZE") for rule in unlikely)
        assert not any(rule.startswith("R-ANDROID-FREE-FREEZE") for rule in likely)


def test_the_phones_one_hour_copy_needs_a_push_that_leaves_the_resend_to_the_phone() -> None:
    # A payload whose resend_driver is set and not "client" only cancels the copies (EV-0156).
    copies = {"R-ANDROID-RESEND-PRACTICE", "R-ANDROID-RESEND-STREAK-SAVER"}
    assert copies <= set(_variant("android-everything-on", server_repost=False))
    assert not copies & set(_variant("android-everything-on", server_repost=True))


def test_the_last_streak_saver_follows_only_a_one_hour_copy_that_came_before_23() -> None:
    # 20:03 is the hour our install's streak saver came on two evenings (EV-0134).
    early = _variant("android-everything-on", streak_saver_time="20:03")
    assert "R-ANDROID-LATE-STREAK-SAVER" in early
    assert "R-ANDROID-LATE-STREAK-SAVER" not in _variant("android-everything-on")
    backend = _variant("android-everything-on", streak_saver_time="20:03", server_repost=True)
    assert "R-ANDROID-LATE-STREAK-SAVER" not in backend


def test_the_targeted_copy_waits_until_the_account_is_over_two_weeks_old() -> None:
    # Under notif_android_targeted_local_resend the copy needs the account and the last
    # resurrection to be more than 14 days old (yg90.a, EV-0156).
    doc = yamlio.load(PATHS.sim_scenarios / "android-everything-on.yaml")
    doc["days"] = 17
    doc["profile"] = {**doc["profile"], "targeted_local_resend": True, "server_repost": False}
    # Missed days 5 and 16: the first is too early for the targeted copy, the second is not.
    doc["lessons"] = [{"days": [0, 4], "at": "08:30"}, {"days": [6, 15], "at": "08:30"}]
    events = simulate(Scenario.from_dict(doc), files.load_ruleset(PATHS))
    copied = sorted({e.day for e in events if e.rule == "R-ANDROID-RESEND-PRACTICE-TARGETED"})
    assert copied == [16]
    assert not [e for e in events if e.rule == "R-ANDROID-RESEND-PRACTICE"]


def test_the_phones_own_reminder_stops_the_day_before_the_servers_stop_notice() -> None:
    _, _, events = files.simulate_scenario(PATHS, "android-everything-on")
    local = [e.day for e in events if e.rule == "R-ANDROID-LOCAL-PRACTICE-REMINDER"]
    (stop,) = [e.day for e in events if e.emits == "N-REMINDER-STOP-NOTICE"]
    assert max(local) == stop - 1


def test_after_three_days_away_the_practice_push_moves_to_the_vibrating_channel() -> None:
    _, _, events = files.simulate_scenario(PATHS, "android-everything-on")
    haptic = [(e.day, e.channel_rule) for e in events if e.channel]
    assert haptic == [(day, "R-ANDROID-HAPTIC-AR-WAU") for day in range(9, 13)]


def test_with_notifications_off_the_spread_out_arm_asks_eight_times_on_its_ladder() -> None:
    asked = sent_at("android-notifications-off", "A-ANDROID-SESSION-END-CONTEXTUAL")
    assert [day for day, _ in asked] == [0, 2, 4, 6, 13, 20, 34, 48]


def test_the_icon_over_a_month_offline_has_a_week_and_starts_again_at_an_open() -> None:
    """The clock runs' shape (EV-0145, EV-0147): a lesson on day 0, nobody at the phone, an open
    with no lesson on day 31. The phone is off until 20:01 on day 1, so that day has 21:00 only."""
    _, _, events = files.simulate_scenario(PATHS, "clock-run-pilot")
    icons = [
        (e.day, f"{e.at:%H:%M}", e.rule[len("R-ANDROID-ICON-") :])
        for e in events
        if e.surface == "app_icon"
    ]
    assert icons == [
        (1, "21:00", "NIGHT"),
        (2, "00:30", "FROZEN"),
        (2, "21:00", "NIGHT"),
        (3, "00:30", "FROZEN"),
        (3, "21:00", "NIGHT"),
        (4, "21:00", "LOST-STREAK"),
        (5, "21:00", "LOST-STREAK"),
        (6, "21:00", "LOST-STREAK"),
        *[(day, "21:00", "LOST-STREAK") for day in range(31, 38)],
    ]


def test_the_frozen_icon_comes_at_a_stand_in_for_the_checks_random_minute() -> None:
    check = files.load_ruleset(PATHS).params["icon_midnight_check_time"]
    assert (check.value, check.confidence) == ("00:30", "inferred")


def test_with_notifications_off_only_the_icon_and_the_asks_remain() -> None:
    _, _, events = files.simulate_scenario(PATHS, "android-notifications-off")
    assert {e.surface for e in events if e.kind != "user"} == {"in_app", "app_icon"}


def emails(scenario_id: str) -> list[tuple[int, str]]:
    """(day, rule) of every email."""
    _, _, events = files.simulate_scenario(PATHS, scenario_id)
    return [(e.day, e.rule) for e in events if e.surface == "email"]


def test_a_learner_who_stops_gets_a_reminder_email_a_day_but_on_saturdays_and_a_last_one() -> None:
    # Lessons at 18:00 through day 6. The email comes 23.5 hours after the last lesson, on a day
    # without a lesson by then: half an hour before each lesson of the active week, and then on
    # each day until the stop. None on a Saturday (days 5 and 12).
    reminders = [(d, r) for d, r in emails("lapsed") if r != "R-EMAIL-WEEKLY-PROGRESS"]
    days = (1, 2, 3, 4, 6, 7, 8, 9, 10, 11)
    assert reminders == [(day, "R-EMAIL-PRACTICE-REMINDER") for day in days] + [
        (13, "R-EMAIL-LAST-REMINDER")
    ]


def test_the_weekly_progress_email_goes_on_for_three_weeks_after_the_last_lesson() -> None:
    # The scenario starts on a Monday. Its first Saturday is day 5, before the sixth day from
    # which the rule sends; the last lesson is on day 6, and day 33 is past the three weeks.
    assert sent_at("lapsed", "N-WEEKLY-PROGRESS-EMAIL") == [
        (12, "20:28"),
        (19, "20:28"),
        (26, "20:28"),
    ]


def test_email_outlasts_the_push_reminders_after_a_stop() -> None:
    _, _, events = files.simulate_scenario(PATHS, "lapsed")
    (stop,) = [e.day for e in events if e.emits == "N-REMINDER-STOP-NOTICE" and e.surface == "push"]
    last_push = max(e.day for e in events if e.surface in ("push", "local"))
    last_email = max(e.day for e in events if e.surface == "email")
    # The last push is the come-back push, six days after the stop notice (Q-097); the weekly
    # email runs a week longer.
    assert (stop, last_push, last_email) == (13, 19, 26)
    assert [e.rule for e in events if e.surface == "push" and e.day > stop] == [
        "R-REACTIVATION-PUSH"
    ]


def test_a_user_without_an_email_address_gets_no_email() -> None:
    assert emails("android-everything-on") == []
    assert emails("clock-run") == []


def test_a_return_after_35_days_brings_only_the_weekly_email_and_the_chain_the_next_day() -> None:
    # The numbers of "A return after 35 days" in findings/longitudinal/README.md.
    _, _, events = files.simulate_scenario(PATHS, "resurrected")
    sent = [e for e in events if e.kind != "user"]
    # The stop notice on the seventh day without a lesson, by push and by mail. That day is a
    # Saturday, so the weekly email comes on it too, and on the two Saturdays after. Between
    # them the one come-back push, on the thirteenth day without a lesson (Q-097); then nothing.
    stop = [e.day for e in sent if e.emits == "N-REMINDER-STOP-NOTICE"]
    assert stop == [12, 12]
    assert [e.rule for e in sent if e.day == 12 and e.surface == "email"] == [
        "R-EMAIL-LAST-REMINDER",
        "R-EMAIL-WEEKLY-PROGRESS",
    ]
    assert [(e.day, e.rule) for e in sent if 12 < e.day < 40] == [
        (18, "R-REACTIVATION-PUSH"),
        (19, "R-EMAIL-WEEKLY-PROGRESS"),
        (26, "R-EMAIL-WEEKLY-PROGRESS"),
    ]
    # The lesson of day 40 comes 35 days after the last one. Day 40 is a Saturday, and the rules
    # give that day the weekly email and nothing else.
    assert rules_on_day("resurrected", 40) == [("20:28", "R-EMAIL-WEEKLY-PROGRESS")]
    # The missed day after it: the chain of any first missed day, from 23.5 hours after the lesson.
    # The reminder comes by push and by mail at the same minute.
    assert rules_on_day("resurrected", 41) == [
        ("08:30", "R-PRACTICE-REMINDER"),
        ("08:30", "R-EMAIL-PRACTICE-REMINDER"),
        ("12:00", "R-ANDROID-ICON-NOON"),
        ("18:00", "R-ANDROID-ICON-EVENING"),
        ("21:00", "R-ANDROID-ICON-NIGHT"),
        ("22:00", "R-STREAK-SAVER"),
    ]
    reminders = ("R-PRACTICE-REMINDER", "R-EMAIL-PRACTICE-REMINDER")
    assert rules_on_day("resurrected", 41) == [
        (at, rule) if rule not in reminders else ("08:30", rule)
        for at, rule in rules_on_day("resurrected", 6)
    ]
    # Both freezes went in the first lapse, so the second lost streak has no freeze push, and
    # the icon rule for a lost streak fires from the second day without a lesson.
    assert [e.day for e in sent if e.emits == "N-STREAK-FREEZE-USED"] == [7, 8]
    lost = [e.day for e in sent if e.rule == "R-ANDROID-ICON-LOST-STREAK" and e.day > 40]
    assert lost == [46, 47, 48, 49]
    # No condition of a rule is a lifecycle state.
    assert not any("state" in condition or "lifecycle" in condition for condition in CONDITIONS)
