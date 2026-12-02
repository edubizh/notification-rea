"""Replay a rule set over one scenario.

For every rule the engine lists the moments at which the rule could fire (its timing), then keeps
the moments at which the rule's conditions hold for the user's state at that moment, and at which
its limit allows another event. Rules run in dependency order, so a rule can follow another rule's
events or wait for them. Channel rules then move matching events onto their channel.
"""

from __future__ import annotations

import operator
from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from datetime import datetime, time, timedelta
from typing import Any

from nrea.sim.model import Assumed, Channel, Event, Limit, Rule, RuleSet, Scenario
from nrea.sim.state import days_inactive, streak

# The rules' events so far, by rule id.
Fired = Mapping[str, list[Event]]

_BOUNDS: Mapping[str, Callable[[float, float], bool]] = {
    "min": operator.ge,
    "max": operator.le,
    "above": operator.gt,
}


def simulate(scenario: Scenario, ruleset: RuleSet) -> list[Event]:
    """Everything that happens in the scenario, in time order: user actions, sends and asks."""
    fired: dict[str, list[Event]] = {}
    for rule in ruleset.in_order:
        applies = not rule.platforms or scenario.platform in rule.platforms
        fired[rule.id] = _fire(rule, scenario, ruleset, fired) if applies else []
    for channel in ruleset.channels:
        if channel.platforms and scenario.platform not in channel.platforms:
            continue
        for rule_id in channel.applies_to:
            fired[rule_id] = [
                _channelled(event, channel, scenario, ruleset, fired) for event in fired[rule_id]
            ]
    events = [_user_event(scenario, scenario.installed_at, "install")]
    events += [_user_event(scenario, at, "lesson") for at in scenario.lessons]
    events += [event for rule in ruleset.rules for event in fired[rule.id]]
    # Stable sort: at equal times the user's own action comes first, then rules in file order.
    return sorted(events, key=lambda e: (e.at, e.kind != "user"))


def _fire(rule: Rule, scenario: Scenario, ruleset: RuleSet, fired: Fired) -> list[Event]:
    events: list[Event] = []
    candidates = sorted(_candidates(rule, scenario, ruleset, fired), key=lambda c: c[0])
    for at, timing_assumed in candidates:
        if not scenario.installed_at <= at < scenario.end:
            continue
        condition_assumed = _holds(rule.when, at, scenario, ruleset, fired)
        if condition_assumed is None:
            continue
        limit_assumed = _allows(rule.limit, at, events, ruleset, scenario)
        if limit_assumed is None:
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
                assumes=tuple(dict.fromkeys(timing_assumed + condition_assumed + limit_assumed)),
            )
        )
    return events


def _user_event(scenario: Scenario, at: datetime, action: str) -> Event:
    return Event(at=at, day=scenario.day_of(at), kind="user", emits=action)


def _channelled(
    event: Event, channel: Channel, scenario: Scenario, ruleset: RuleSet, fired: Fired
) -> Event:
    """The event on the channel, unless an earlier channel rule took it or a condition fails."""
    if event.channel:
        return event
    assumed = _holds(channel.when, event.at, scenario, ruleset, fired)
    if assumed is None:
        return event
    assumes = tuple(dict.fromkeys(event.assumes + assumed))
    return replace(event, channel=channel.channel, channel_rule=channel.id, assumes=assumes)


def _candidates(
    rule: Rule, scenario: Scenario, ruleset: RuleSet, fired: Fired
) -> Iterator[tuple[datetime, Assumed]]:
    if rule.timing == "follows":
        yield from _following(rule.timing_value, scenario, ruleset, fired)
        return
    value, assumed = ruleset.resolve(rule.timing_value, scenario.profile)
    if rule.timing == "daily_at":
        clock = time.fromisoformat(value)
        for day in range(scenario.days):
            yield datetime.combine(scenario.start + timedelta(days=day), clock), assumed
    elif rule.timing == "after_install_minutes":
        yield scenario.installed_at + timedelta(minutes=value), assumed
    elif rule.timing == "after_first_lesson_minutes":
        if scenario.lessons:
            yield scenario.lessons[0] + timedelta(minutes=value), assumed
    elif rule.timing == "after_each_lesson_minutes":
        for lesson in scenario.lessons:
            yield lesson + timedelta(minutes=value), assumed
    elif rule.timing == "before_each_lesson_minutes":
        for lesson in scenario.lessons:
            yield lesson - timedelta(minutes=value), assumed
    elif rule.timing == "after_last_session_hours":
        # Each session is an anchor until the next one replaces it.
        sessions = sorted((scenario.installed_at, *scenario.lessons))
        for anchor, following in zip(sessions, [*sessions[1:], scenario.end], strict=True):
            at = anchor + timedelta(hours=value)
            while at < following:
                yield at, assumed
                at += timedelta(days=1)


def _following(
    spec: Mapping[str, Any], scenario: Scenario, ruleset: RuleSet, fired: Fired
) -> Iterator[tuple[datetime, Assumed]]:
    """Minutes after each event of the source rules, or at a clock time later on its day."""
    for source in (event for rule_id in spec["rules"] for event in fired[rule_id]):
        if "minutes" in spec:
            minutes, assumed = ruleset.resolve(spec["minutes"], scenario.profile)
            yield source.at + timedelta(minutes=minutes), assumed
        else:
            clock, assumed = ruleset.resolve(spec["clock"], scenario.profile)
            at = datetime.combine(source.at.date(), time.fromisoformat(clock))
            if at > source.at:
                yield at, assumed


def _holds(
    when: Mapping[str, Any], at: datetime, scenario: Scenario, ruleset: RuleSet, fired: Fired
) -> Assumed | None:
    """The parameters the conditions relied on, or None if a condition fails at ``at``."""
    today = at.date()
    past_lessons = [lesson for lesson in scenario.lessons if lesson <= at]
    lesson_days = {lesson.date() for lesson in past_lessons}
    active_days = lesson_days | {scenario.installed_at.date()}
    assumed: Assumed = ()
    for name, raw in when.items():
        want, used = ruleset.resolve(raw, scenario.profile)
        assumed += used
        if name == "push_permission":
            ok = bool(scenario.profile.get("push_permission", False)) == want
        elif name == "lesson_today":
            ok = (today in lesson_days) == want
        elif name == "streak_min":
            ok = streak(lesson_days, today) >= want
        elif name == "streak_max":
            ok = streak(lesson_days, today) <= want
        elif name == "inactive_days_min":
            ok = days_inactive(active_days, today) >= want
        elif name == "inactive_days_max":
            ok = days_inactive(active_days, today) <= want
        elif name == "last_lesson_within_hours":
            ok = bool(past_lessons) and at - max(past_lessons) <= timedelta(hours=want)
        elif name == "after_rule":
            days_min, used = ruleset.resolve(want.get("days_min", 0), scenario.profile)
            assumed += used
            ok = any(
                event.at < at and (today - event.at.date()).days >= days_min
                for event in fired[want["rule"]]
            )
        else:  # "profile": every listed setting must match
            ok = all(_matches(scenario.profile.get(key), wanted) for key, wanted in want.items())
        if not ok:
            return None
    return assumed


def _matches(actual: Any, wanted: Any) -> bool:
    """A profile value against a condition: one of a list, inside bounds, or equal."""
    if isinstance(wanted, list):
        return actual in wanted
    if isinstance(wanted, Mapping):
        if isinstance(actual, bool) or not isinstance(actual, int | float):
            return False
        return all(_BOUNDS[bound](actual, limit) for bound, limit in wanted.items())
    return bool(actual == wanted)


def _allows(
    limit: Limit | None, at: datetime, earlier: list[Event], ruleset: RuleSet, scenario: Scenario
) -> Assumed | None:
    """The parameters the limit relied on, or None if the rule's own past rules out ``at``."""
    if limit is None:
        return ()
    assumed: Assumed = ()
    if limit.max is not None:
        cap, used = ruleset.resolve(limit.max, scenario.profile)
        assumed += used
        if len(earlier) >= cap:
            return None
    if earlier and limit.gaps_days:
        gap, used = ruleset.resolve(limit.gap_after(len(earlier)), scenario.profile)
        assumed += used
        if (at.date() - earlier[-1].at.date()).days < gap:
            return None
    return assumed
