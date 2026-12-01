"""The simulator's data in the repo: rules, scenarios and the generated transcripts."""

from __future__ import annotations

from nrea.paths import RepoPaths
from nrea.sim import files

from .conftest import REPO

PATHS = RepoPaths(REPO)
REGENERATE = "run `uv run nrea sim run --all --write`"


def sent(scenario_id: str) -> list[tuple[int, str]]:
    _, _, events = files.simulate_scenario(PATHS, scenario_id)
    return [(e.day, e.emits) for e in events if e.kind != "user"]


def test_the_repo_has_the_scenarios_the_plan_names() -> None:
    wanted = {"new-user-ios", "active", "at-risk", "lapsed", "returning", "clock-run"}
    assert wanted <= set(files.load_scenarios(PATHS))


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


def test_a_lapsed_user_gets_daily_reminders_then_the_stop_notice_then_nothing() -> None:
    # The scenario's last lesson is on day 6, so day 7 is the first inactive day.
    stop = files.load_ruleset(PATHS).params["stop_after_days"].value
    reminders = [day for day, emits in sent("lapsed") if emits == "N-PRACTICE-REMINDER"]
    notices = [day for day, emits in sent("lapsed") if emits == "N-REMINDER-STOP-NOTICE"]
    assert reminders == list(range(7, 6 + stop))
    assert notices == [6 + stop]
    assert max(day for day, _ in sent("lapsed")) == 6 + stop


def test_a_user_who_always_practices_first_gets_no_push() -> None:
    days_with_pushes = {day for day, emits in sent("active") if emits.startswith("N-")}
    # Only the one day on which the user practiced late gets a reminder.
    assert len(days_with_pushes) == 1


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
