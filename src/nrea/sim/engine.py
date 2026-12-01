"""Replay a rule set over one scenario.

For every rule the engine lists the moments at which the rule could fire (its timing), then keeps
the moments at which the rule's conditions hold for the user's state at that moment.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, time, timedelta

from nrea.sim.model import Assumed, Event, Rule, RuleSet, Scenario
from nrea.sim.state import days_inactive, streak


def simulate(scenario: Scenario, ruleset: RuleSet) -> list[Event]:
    """Everything that happens in the scenario, in time order: user actions, sends and asks."""
    events = [_user_event(scenario, scenario.installed_at, "install")]
    events += [_user_event(scenario, at, "lesson") for at in scenario.lessons]
    for rule in ruleset.rules:
        if rule.platforms and scenario.platform not in rule.platforms:
            continue
        for at, timing_assumed in _candidates(rule, scenario, ruleset):
            if not scenario.installed_at <= at < scenario.end:
                continue
            condition_assumed = _holds(rule, at, scenario, ruleset)
            if condition_assumed is None:
                continue
            events.append(
                Event(
                    at=at,
                    day=scenario.day_of(at),
                    kind="ask" if rule.emits.startswith("A-") else "notification",
                    emits=rule.emits,
                    surface=rule.surface,
                    decided_by=rule.decided_by,
                    rule=rule.id,
                    confidence=rule.confidence,
                    evidence=rule.evidence,
                    assumes=tuple(dict.fromkeys(timing_assumed + condition_assumed)),
                )
            )
    # Stable sort: at equal times the user's own action comes first, then rules in file order.
    return sorted(events, key=lambda e: (e.at, e.kind != "user"))


def _user_event(scenario: Scenario, at: datetime, action: str) -> Event:
    return Event(at=at, day=scenario.day_of(at), kind="user", emits=action)


def _candidates(
    rule: Rule, scenario: Scenario, ruleset: RuleSet
) -> Iterator[tuple[datetime, Assumed]]:
    value, assumed = ruleset.resolve(rule.timing_value)
    if rule.timing == "daily_at":
        clock = time.fromisoformat(value)
        for day in range(scenario.days):
            yield datetime.combine(scenario.start + timedelta(days=day), clock), assumed
    elif rule.timing == "after_install_minutes":
        yield scenario.installed_at + timedelta(minutes=value), assumed
    elif rule.timing == "after_first_lesson_minutes":
        if scenario.lessons:
            yield scenario.lessons[0] + timedelta(minutes=value), assumed
    elif rule.timing == "after_last_session_hours":
        # Each session is an anchor until the next one replaces it.
        sessions = sorted((scenario.installed_at, *scenario.lessons))
        for anchor, following in zip(sessions, [*sessions[1:], scenario.end], strict=True):
            at = anchor + timedelta(hours=value)
            while at < following:
                yield at, assumed
                at += timedelta(days=1)


def _holds(rule: Rule, at: datetime, scenario: Scenario, ruleset: RuleSet) -> Assumed | None:
    """The parameters the rule's conditions relied on, or None if a condition fails at ``at``."""
    today = at.date()
    lesson_days = {lesson.date() for lesson in scenario.lessons if lesson <= at}
    active_days = lesson_days | {scenario.installed_at.date()}
    assumed: Assumed = ()
    for name, raw in rule.when.items():
        want, used = ruleset.resolve(raw)
        assumed += used
        if name == "push_permission":
            ok = bool(scenario.profile.get("push_permission", False)) == want
        elif name == "lesson_today":
            ok = (today in lesson_days) == want
        elif name == "streak_min":
            ok = streak(lesson_days, today) >= want
        elif name == "inactive_days_min":
            ok = days_inactive(active_days, today) >= want
        elif name == "inactive_days_max":
            ok = days_inactive(active_days, today) <= want
        else:  # "profile": every listed setting must match
            ok = all(scenario.profile.get(key) == expected for key, expected in want.items())
        if not ok:
            return None
    return assumed
