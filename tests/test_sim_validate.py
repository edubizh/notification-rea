from __future__ import annotations

from typing import Any

import yaml

from nrea.paths import RepoPaths
from nrea.validate import validate


def _ev(id_: str, kind: str) -> dict[str, str]:
    return {
        "id": id_,
        "kind": kind,
        "title": f"title {id_}",
        "collected": "2026-12-01",
        "source": "https://example.com",
        "summary": "a summary of the thing",
    }


def rule(**overrides: Any) -> dict[str, Any]:
    rule: dict[str, Any] = {
        "id": "R-SAVER",
        "emits": "N-STREAK-SAVER",
        "surface": "push",
        "decided_by": "unknown",
        "at": {"daily_at": "$streak_saver_time"},
        "when": {"lesson_today": False, "streak_min": 1},
        "confidence": "published",
        "evidence": ["EV-0001"],
        "reasoning": "A source says a late-night push goes to users about to lose a streak.",
    }
    rule.update(overrides)
    return rule


def param(**overrides: Any) -> dict[str, Any]:
    param: dict[str, Any] = {
        "value": "22:00",
        "confidence": "inferred",
        "evidence": ["EV-0001"],
        "note": "The hour is not published.",
    }
    param.update(overrides)
    return param


def write_rules(
    repo: RepoPaths,
    rules: list[dict[str, Any]],
    params: dict[str, Any],
    channels: list[dict[str, Any]] | None = None,
) -> None:
    repo.evidence_index.write_text(
        yaml.safe_dump({"version": 1, "evidence": [_ev("EV-0001", "publication")]})
    )
    repo.notifications.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "notifications": [
                    {
                        "id": "N-STREAK-SAVER",
                        "name": "Streak saver",
                        "surfaces": ["android_push"],
                        "delivery": "unknown",
                        "trigger": "t",
                        "confidence": "published",
                        "evidence": ["EV-0001"],
                    }
                ],
            }
        )
    )
    repo.sim_rules.parent.mkdir(parents=True)
    doc: dict[str, Any] = {"version": 1, "params": params, "rules": rules}
    if channels is not None:
        doc["channels"] = channels
    repo.sim_rules.write_text(yaml.safe_dump(doc))


def scenario(repo: RepoPaths, **overrides: Any) -> None:
    doc: dict[str, Any] = {
        "id": "demo",
        "title": "A demo",
        "platform": "android",
        "start": "2026-01-05",
        "days": 3,
        "install_at": "09:00",
        "profile": {"push_permission": True, "smart_scheduling": True},
        "lessons": [{"day": 0, "at": "09:10"}],
    }
    doc.update(overrides)
    repo.sim_scenarios.mkdir(parents=True, exist_ok=True)
    (repo.sim_scenarios / "demo.yaml").write_text(yaml.safe_dump(doc))


def test_a_repo_without_simulator_files_is_still_valid(repo: RepoPaths) -> None:
    assert validate(repo).ok


def test_well_formed_rules_and_scenarios_pass(repo: RepoPaths) -> None:
    write_rules(repo, [rule()], {"streak_saver_time": param()})
    scenario(repo)
    report = validate(repo)
    assert report.ok, report.errors


def test_a_rule_citing_unknown_evidence_fails(repo: RepoPaths) -> None:
    write_rules(repo, [rule(evidence=["EV-0099"])], {"streak_saver_time": param()})
    assert any("R-SAVER cites unknown evidence EV-0099" in e for e in validate(repo).errors)


def test_a_parameter_citing_unknown_evidence_fails(repo: RepoPaths) -> None:
    write_rules(repo, [rule()], {"streak_saver_time": param(evidence=["EV-0099"])})
    errors = validate(repo).errors
    assert any("streak_saver_time cites unknown evidence EV-0099" in e for e in errors)


def test_a_rule_that_emits_an_id_missing_from_the_catalogs_fails(repo: RepoPaths) -> None:
    write_rules(repo, [rule(emits="N-NOT-IN-CATALOG")], {"streak_saver_time": param()})
    errors = validate(repo).errors
    assert any("R-SAVER emits unknown id N-NOT-IN-CATALOG" in e for e in errors)


def test_a_rule_label_needs_evidence_of_a_kind_that_supports_it(repo: RepoPaths) -> None:
    write_rules(repo, [rule(confidence="confirmed")], {"streak_saver_time": param()})
    errors = validate(repo).errors
    assert any("R-SAVER is 'confirmed'" in e for e in errors)


def test_a_reference_to_an_undefined_parameter_fails(repo: RepoPaths) -> None:
    write_rules(repo, [rule()], {})
    assert any("unknown parameter $streak_saver_time" in e for e in validate(repo).errors)


def test_duplicate_rule_ids_fail(repo: RepoPaths) -> None:
    write_rules(repo, [rule(), rule()], {"streak_saver_time": param()})
    assert any("duplicate id R-SAVER" in e for e in validate(repo).errors)


def test_an_unquoted_time_that_yaml_reads_as_a_number_fails(repo: RepoPaths) -> None:
    write_rules(repo, [rule(at={"daily_at": 1320})], {"streak_saver_time": param()})
    assert any(e.startswith("sim rules:") for e in validate(repo).errors)


def test_a_parameter_may_hold_a_fractional_number(repo: RepoPaths) -> None:
    # Duolingo's published reminder delay is 23.5 hours.
    reminder = rule(at={"after_last_session_hours": "$delay"})
    write_rules(repo, [reminder], {"delay": param(value=23.5)})
    report = validate(repo)
    assert report.ok, report.errors


def test_a_delay_in_hours_may_be_fractional(repo: RepoPaths) -> None:
    write_rules(repo, [rule(at={"after_last_session_hours": 23.5})], {})
    report = validate(repo)
    assert report.ok, report.errors


def test_a_count_of_days_must_be_whole(repo: RepoPaths) -> None:
    half_a_day = rule(when={"inactive_days_max": 2.5})
    write_rules(repo, [half_a_day], {"streak_saver_time": param()})
    assert any(e.startswith("sim rules:") for e in validate(repo).errors)


def test_a_count_of_days_may_also_run_from_contacts(repo: RepoPaths) -> None:
    switch = param(value=True, note="Whether a contact starts the count again.")
    counted = {"days": 6, "contacts": "$contact_moves_stop"}
    params = {"streak_saver_time": param(), "contact_moves_stop": switch}
    write_rules(repo, [rule(when={"inactive_days_max": counted})], params)
    report = validate(repo)
    assert report.ok, report.errors


def test_a_count_of_days_from_contacts_needs_its_days(repo: RepoPaths) -> None:
    params = {"streak_saver_time": param()}
    write_rules(repo, [rule(when={"inactive_days_max": {"contacts": True}})], params)
    assert any(e.startswith("sim rules:") for e in validate(repo).errors)


def test_a_count_of_days_takes_no_other_key(repo: RepoPaths) -> None:
    params = {"streak_saver_time": param()}
    write_rules(repo, [rule(when={"inactive_days_max": {"days": 6, "since": "x"}})], params)
    assert any(e.startswith("sim rules:") for e in validate(repo).errors)


def test_a_scenario_that_breaks_its_schema_fails(repo: RepoPaths) -> None:
    write_rules(repo, [rule()], {"streak_saver_time": param()})
    scenario(repo, platform="blackberry")
    assert any(e.startswith("sim scenario demo.yaml:") for e in validate(repo).errors)


def test_a_scenario_must_say_whether_smart_scheduling_is_on(repo: RepoPaths) -> None:
    # Without it neither reminder rule would match, and the transcript would silently lose them.
    write_rules(repo, [rule()], {"streak_saver_time": param()})
    scenario(repo, profile={"push_permission": True})
    errors = validate(repo).errors
    assert any(e.startswith("sim scenario demo.yaml:") and "smart_scheduling" in e for e in errors)


def test_a_scenario_id_must_match_its_file_name(repo: RepoPaths) -> None:
    write_rules(repo, [rule()], {"streak_saver_time": param()})
    scenario(repo, id="other")
    assert any("id 'other' does not match the file name" in e for e in validate(repo).errors)


def channel(**overrides: Any) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "id": "R-HAPTIC",
        "channel": "haptic",
        "applies_to": ["R-SAVER"],
        "platforms": ["android"],
        "when": {"profile": {"response_rate_2h": {"max": 0.3}}},
        "decided_by": "client",
        "confidence": "published",
        "evidence": ["EV-0001"],
        "reasoning": "A low response rate moves the push to the channel that vibrates.",
    }
    doc.update(overrides)
    return doc


def test_the_schema_takes_the_timings_conditions_and_limits_of_the_android_rules(
    repo: RepoPaths,
) -> None:
    rules = [
        rule(),
        rule(
            id="R-END",
            surface="in_app",
            at={"after_each_lesson_minutes": 1},
            when={"after_rule": {"rule": "R-SAVER", "days_min": 3}, "streak_max": 0},
            limit={"max": 8, "gaps_days": [2, 2, 2, 7, 7, 14]},
        ),
        rule(
            id="R-OPEN",
            surface="app_icon",
            at={"before_each_lesson_minutes": 1},
            when={"last_lesson_within_hours": 144, "profile": {"maker": ["google"]}},
        ),
        rule(id="R-COPY", surface="local", at={"follows": {"rules": ["R-SAVER"], "minutes": 60}}),
        rule(
            id="R-LATE", surface="local", at={"follows": {"rules": ["R-SAVER"], "clock": "23:50"}}
        ),
    ]
    write_rules(repo, rules, {"streak_saver_time": param(setting=True)}, [channel()])
    report = validate(repo)
    assert report.ok, report.errors


def test_a_follow_on_timing_takes_minutes_or_a_clock_but_not_both(repo: RepoPaths) -> None:
    both = rule(
        id="R-COPY", at={"follows": {"rules": ["R-SAVER"], "minutes": 60, "clock": "23:50"}}
    )
    write_rules(repo, [rule(), both], {"streak_saver_time": param()})
    assert any(e.startswith("sim rules:") for e in validate(repo).errors)


def test_a_channel_rule_citing_unknown_evidence_fails(repo: RepoPaths) -> None:
    write_rules(repo, [rule()], {"streak_saver_time": param()}, [channel(evidence=["EV-0099"])])
    assert any("R-HAPTIC cites unknown evidence EV-0099" in e for e in validate(repo).errors)


def test_a_channel_rule_may_not_reuse_the_id_of_a_rule(repo: RepoPaths) -> None:
    write_rules(repo, [rule()], {"streak_saver_time": param()}, [channel(id="R-SAVER")])
    assert any("duplicate id R-SAVER" in e for e in validate(repo).errors)


def write_matrix(repo: RepoPaths, **overrides: Any) -> None:
    """Rules, the demo scenario, and a combination matrix over them."""
    write_rules(repo, [rule()], {"streak_saver_time": param()})
    scenario(repo)
    doc: dict[str, Any] = {
        "platform": "android",
        "dimensions": {
            "push_permission": {"values": [True, False], "means": "Notifications can show."},
            "maker": {"values": ["samsung", "other"], "means": "The phone's maker."},
        },
        "excluded": [
            {
                "when": {"push_permission": False, "maker": "samsung"},
                "why": "A made-up combination that cannot exist.",
                "evidence": ["EV-0001"],
            }
        ],
        "timelines": [{"scenario": "demo", "title": "The demo user"}],
    }
    doc.update(overrides)
    repo.sim_matrix.write_text(yaml.safe_dump(doc))


def test_a_well_formed_matrix_passes(repo: RepoPaths) -> None:
    write_matrix(repo)
    report = validate(repo)
    assert report.ok, report.errors


def test_a_matrix_timeline_must_be_a_scenario(repo: RepoPaths) -> None:
    write_matrix(repo, timelines=[{"scenario": "nobody", "title": "A user with no scenario"}])
    assert any(
        e.startswith("sim matrix:") and "unknown scenario nobody" in e
        for e in validate(repo).errors
    )


def test_a_matrix_exclusion_must_name_a_dimension(repo: RepoPaths) -> None:
    excluded = [{"when": {"arm": "A"}, "why": "No such dimension here.", "evidence": ["EV-0001"]}]
    write_matrix(repo, excluded=excluded)
    assert any("unknown dimension arm" in e for e in validate(repo).errors)


def test_a_matrix_exclusion_citing_unknown_evidence_fails(repo: RepoPaths) -> None:
    excluded = [
        {"when": {"maker": "other"}, "why": "Cites a missing entry.", "evidence": ["EV-0099"]}
    ]
    write_matrix(repo, excluded=excluded)
    assert any(
        e.startswith("sim matrix:") and "unknown evidence EV-0099" in e
        for e in validate(repo).errors
    )


def test_a_matrix_dimension_needs_two_values(repo: RepoPaths) -> None:
    write_matrix(repo, dimensions={"maker": {"values": ["samsung"], "means": "Only one."}})
    assert any(e.startswith("sim matrix:") for e in validate(repo).errors)
