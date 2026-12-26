"""Replay a rule set over one scenario.

For every rule the engine lists the moments at which the rule could fire (its timing), then keeps
the moments at which the rule's conditions hold for the user's state at that moment, and at which
its limit allows another event. Rules run in dependency order, so a rule can follow another rule's
events or wait for them. Channel rules then move matching events onto their channel.

The streak runs through the missed days that streak freezes covered. The freezes held at install
are read only when a missed day needs them, and an event whose streak ran through a frozen day
lists them among its assumptions.

While the scenario's phone is off, nothing the phone decides fires. A push the server sends then
waits: the server sends it again on its ladder until the phone confirms it, everything arrives at
once when the phone is back, and the phone posts what arrived by the rule in ``delivery.posts``.
A silent push is sent once, and posts nothing once the phone has been off.

A rule may keep its distance from other rules' sends (``delivery.held``): its event goes out
later, a step at a time, while one of their sends, repeats included, is too young. So it runs
after them, and a lesson that comes during the hold ends it.
"""

from __future__ import annotations

import operator
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from typing import Any

from nrea.sim.delivery import held, posts, send_times
from nrea.sim.model import Assumed, Channel, Delivery, Event, Limit, Rule, RuleSet, Scenario
from nrea.sim.state import Freezes, days_inactive, freezes, missed_after_a_lesson, streak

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
    ledger = _Ledger(scenario, ruleset, fired)
    for channel in ruleset.channels:
        if channel.platforms and scenario.platform not in channel.platforms:
            continue
        for rule_id in channel.applies_to:
            fired[rule_id] = [
                _channelled(event, channel, scenario, ruleset, fired, ledger)
                for event in fired[rule_id]
            ]
    events = [_user_event(scenario, scenario.installed_at, "install")]
    events += [_user_event(scenario, at, "lesson") for at in scenario.lessons]
    for first, back in scenario.off:
        events.append(_user_event(scenario, first, "phone off"))
        if back < scenario.end:
            events.append(_user_event(scenario, back, "phone on"))
    for first, back in scenario.offline:
        events.append(_user_event(scenario, first, "network off"))
        # A span that ends where the phone goes off does not bring the network back.
        if back < scenario.end and not scenario.is_off(back):
            events.append(_user_event(scenario, back, "network on"))
    events += [_user_event(scenario, at, "contact") for at in scenario.contacts]
    events += [_user_event(scenario, at, "open") for at in scenario.opens]
    silent = frozenset(rule.id for rule in ruleset.rules if rule.silent)
    events += _posted(
        [event for rule in ruleset.rules for event in fired[rule.id]], scenario, silent
    )
    # Stable sort: at equal times the user's own action comes first, then rules in file order.
    return sorted(events, key=lambda e: (e.at, e.kind != "user"))


def _posted(sent: Sequence[Event], scenario: Scenario, silent: frozenset[str]) -> list[Event]:
    """The events, each late push with the number of times the phone posted it on arrival.

    Everything that waited for the same moment arrives at once, in the order of its first sends.
    A silent push is no notification of its own: it is left out of that order, and it posts the
    notification it names again only if the phone was on throughout, since a phone that was off
    has none left to post again (EV-0244).
    """
    waited: dict[datetime, list[int]] = {}
    out = list(sent)
    for index, event in enumerate(sent):
        delivery = event.delivery
        if delivery is None or delivery.arrived is None:
            continue
        if event.rule in silent:
            was_off = any(
                first < delivery.arrived and event.at < back for first, back in scenario.off
            )
            out[index] = replace(event, delivery=replace(delivery, posts=0 if was_off else 1))
        else:
            waited.setdefault(delivery.arrived, []).append(index)
    for indexes in waited.values():
        indexes.sort(key=lambda index: sent[index].at)  # stable: rules in file order at a tie
        deliveries = [delivery for i in indexes if (delivery := sent[i].delivery) is not None]
        counts = posts([delivery.sent for delivery in deliveries])
        for index, delivery, count in zip(indexes, deliveries, counts, strict=True):
            out[index] = replace(sent[index], delivery=replace(delivery, posts=count))
    return out


class _Ledger:
    """The streak freezes as one rule sees them, worked out once the freezes held are needed.

    A rule that gives freezes sees its own events so far as well as those of the rules it reads.
    """

    def __init__(
        self, scenario: Scenario, ruleset: RuleSet, fired: Fired, own: Sequence[Event] = ()
    ) -> None:
        self._scenario, self._ruleset, self._own = scenario, ruleset, own
        self._others = [event.at for rule_id in ruleset.givers for event in fired.get(rule_id, ())]
        self._lesson_days = {lesson.date() for lesson in scenario.lessons}
        self._known: dict[tuple[datetime, ...], tuple[Freezes, Assumed]] = {}

    def freezes(self) -> tuple[Freezes, Assumed]:
        awards = tuple(sorted([*self._others, *(event.at for event in self._own)]))
        if awards not in self._known:
            start, assumed = self._ruleset.resolve(
                self._ruleset.freezes_start, self._scenario.profile
            )
            last = self._scenario.end.date() - timedelta(days=1)
            self._known[awards] = (freezes(self._lesson_days, awards, start, last), assumed)
        return self._known[awards]

    def frozen(self, lesson_days: set[date], today: date) -> tuple[frozenset[date], Assumed]:
        """The frozen days before ``today``, read only if a missed day before it needs them."""
        if not missed_after_a_lesson(lesson_days, today):
            return frozenset(), ()
        ledger, assumed = self.freezes()
        return frozenset(day for day in ledger.frozen if day < today), assumed

    def streak(self, lesson_days: set[date], today: date) -> tuple[int, Assumed]:
        """The streak on ``today``, and what it assumed if it ran through a frozen day."""
        frozen, assumed = self.frozen(lesson_days, today)
        length = streak(lesson_days, today, frozen)
        return length, (assumed if length != streak(lesson_days, today) else ())


def _fire(rule: Rule, scenario: Scenario, ruleset: RuleSet, fired: Fired) -> list[Event]:
    events: list[Event] = []
    ledger = _Ledger(scenario, ruleset, fired, own=events if rule.gives else ())
    due = _candidates(rule, scenario, ruleset, fired)
    candidates = sorted(_spaced(rule, due, scenario, ruleset, fired), key=lambda c: c[0])
    for at, timing_assumed in candidates:
        if not scenario.installed_at <= at < scenario.end:
            continue
        off = scenario.is_off(at)
        if off and rule.decided_by == "client":
            continue  # a phone that is off decides nothing
        condition_assumed = _holds(rule.when, at, scenario, ruleset, fired, ledger)
        if condition_assumed is None:
            continue
        limit_assumed = _allows(rule.limit, at, events, ruleset, scenario)
        if limit_assumed is None:
            continue
        # A push waits for a phone that is off or has no network. The phone's own posts do not.
        unreachable = off or scenario.is_offline(at)
        waits = unreachable and rule.surface == "push" and rule.decided_by != "client"
        delivery, delivery_assumed = _waiting(at, rule, scenario, ruleset) if waits else (None, ())
        assumed = timing_assumed + condition_assumed + limit_assumed + delivery_assumed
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
                assumes=tuple(dict.fromkeys(assumed)),
                delivery=delivery,
            )
        )
    return events


def _spaced(
    rule: Rule,
    due: Iterable[tuple[datetime, Assumed]],
    scenario: Scenario,
    ruleset: RuleSet,
    fired: Fired,
) -> Iterator[tuple[datetime, Assumed]]:
    """The moments at which the rule's events go out, for a rule that keeps its distance.

    Each is held while a send of the rules it names is too young. Only a held event assumes the
    distance and the step. A lesson during the hold ends it: the event is not sent.
    """
    if rule.spacing is None:
        yield from due
        return
    spec = rule.spacing
    others = [
        sent for rule_id in spec["rules"] for event in fired[rule_id] for sent in event.send_times
    ]
    minutes, minutes_assumed = ruleset.resolve(spec["minutes"], scenario.profile)
    step, step_assumed = ruleset.resolve(spec["step_minutes"], scenario.profile)
    for at, assumed in due:
        out = held(at, others, minutes, step)
        if out == at:
            yield at, assumed
        elif not any(at < lesson <= out for lesson in scenario.lessons):
            yield out, assumed + minutes_assumed + step_assumed


def _waiting(
    at: datetime, rule: Rule, scenario: Scenario, ruleset: RuleSet
) -> tuple[Delivery, Assumed]:
    """A push first sent at ``at`` to a phone that is off: its sends and its arrival.

    The ladder is an assumption of the event only if it gave the push a second send. A silent
    push has no repeats (EV-0243).
    """
    arrived = scenario.back_on(at)
    if rule.silent:
        return Delivery(sent=(at,), arrived=arrived), ()
    ladder, assumed = ruleset.resolve(ruleset.resend_minutes, scenario.profile)
    sent = send_times(at, ladder, arrived, scenario.end)
    return Delivery(sent=sent, arrived=arrived), (assumed if len(sent) > 1 else ())


def frozen_days(scenario: Scenario, ruleset: RuleSet, events: Sequence[Event]) -> frozenset[date]:
    """The missed days that a streak freeze covered, given a run's events."""
    awards = [event.at for event in events if event.rule in ruleset.givers]
    start, _ = ruleset.resolve(ruleset.freezes_start, scenario.profile)
    last = scenario.end.date() - timedelta(days=1)
    return freezes({lesson.date() for lesson in scenario.lessons}, awards, start, last).frozen


def _user_event(scenario: Scenario, at: datetime, action: str) -> Event:
    return Event(at=at, day=scenario.day_of(at), kind="user", emits=action)


def _channelled(
    event: Event,
    channel: Channel,
    scenario: Scenario,
    ruleset: RuleSet,
    fired: Fired,
    ledger: _Ledger,
) -> Event:
    """The event on the channel, unless an earlier channel rule took it or a condition fails."""
    if event.channel:
        return event
    assumed = _holds(channel.when, event.at, scenario, ruleset, fired, ledger)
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
    if rule.timing == "after_last_session_hours":
        yield from _after_each_session(rule.timing_value, scenario, ruleset)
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


def _after_each_session(
    spec: Any, scenario: Scenario, ruleset: RuleSet
) -> Iterator[tuple[datetime, Assumed]]:
    """Hours after each session, then daily until the next session replaces it as the anchor.

    The install and the lessons are sessions. Written as ``{hours, contacts}``, the timing also
    counts the scenario's contacts when ``contacts`` is true, and an event that counts from a
    contact assumes that switch.
    """
    contacts: tuple[datetime, ...] = ()
    counted: Assumed = ()
    if isinstance(spec, Mapping):
        counts, counted = ruleset.resolve(spec.get("contacts", False), scenario.profile)
        contacts = scenario.contacts if counts else ()
        spec = spec["hours"]
    hours, assumed = ruleset.resolve(spec, scenario.profile)
    anchors = sorted({scenario.installed_at, *scenario.lessons, *contacts})
    for anchor, following in zip(anchors, [*anchors[1:], scenario.end], strict=True):
        moved = counted if anchor in contacts else ()
        at = anchor + timedelta(hours=hours)
        while at < following:
            yield at, assumed + moved
            at += timedelta(days=1)


def _following(
    spec: Mapping[str, Any], scenario: Scenario, ruleset: RuleSet, fired: Fired
) -> Iterator[tuple[datetime, Assumed]]:
    """Minutes after each event of the source rules reached the phone, or at a clock time later
    on that day, and then only for a source that reached it before the clock time ``before``,
    when one is given. A push that never arrives is not followed.

    With ``latest``, the sources share one follow-up: a source is followed only if no other one
    reaches the phone after it and before its follow-up is due, and of those that arrive together
    only the one sent last.
    """
    arrivals = sorted(
        (
            (reached, source.at, index)
            for index, source in enumerate(
                event for rule_id in spec["rules"] for event in fired[rule_id]
            )
            if (reached := source.reaches) is not None
        ),
    )
    for position, (reached, _, _) in enumerate(arrivals):
        if "minutes" in spec:
            minutes, assumed = ruleset.resolve(spec["minutes"], scenario.profile)
            due = reached + timedelta(minutes=minutes)
            replaced = position + 1 < len(arrivals) and arrivals[position + 1][0] < due
            if not (spec.get("latest") and replaced):
                yield due, assumed
        else:
            clock, assumed = ruleset.resolve(spec["clock"], scenario.profile)
            at = datetime.combine(reached.date(), time.fromisoformat(clock))
            if "before" in spec:
                before, used = ruleset.resolve(spec["before"], scenario.profile)
                assumed += used
                if reached.time() >= time.fromisoformat(before):
                    continue
            if at > reached:
                yield at, assumed


def _holds(
    when: Mapping[str, Any],
    at: datetime,
    scenario: Scenario,
    ruleset: RuleSet,
    fired: Fired,
    ledger: _Ledger,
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
        elif name in ("streak_min", "streak_max"):
            length, used = ledger.streak(lesson_days, today)
            assumed += used
            ok = length >= want if name == "streak_min" else length <= want
        elif name == "streak_frozen":
            # Yesterday was a missed day that a freeze covered, so the streak was not extended.
            frozen, used = ledger.frozen(lesson_days, today)
            yesterday_frozen = today - timedelta(days=1) in frozen
            ok = yesterday_frozen == want
            assumed += used if yesterday_frozen else ()
        elif name == "freezes_max":
            held, used = ledger.freezes()
            assumed += used
            ok = held.held(at) <= want
        elif name in ("inactive_days_min", "inactive_days_max"):
            limit, days, used = _inactive(want, at, active_days, scenario, ruleset)
            assumed += used
            ok = days >= limit if name == "inactive_days_min" else days <= limit
        elif name == "last_lesson_within_hours":
            ok = bool(past_lessons) and at - max(past_lessons) <= timedelta(hours=want)
        elif name in ("weekday", "weekday_not"):
            ok = (today.weekday() == want) == (name == "weekday")  # Monday is 0
        elif name == "days_since_install_min":
            ok = (today - scenario.installed_at.date()).days >= want
        elif name == "opened_within_days":
            # The install, a lesson and an open with no lesson open the app; a contact does not.
            opened = [scenario.installed_at, *past_lessons, *(o for o in scenario.opens if o <= at)]
            ok = (today - max(opened).date()).days <= want
        elif name == "streak_lost":
            length, used = ledger.streak(lesson_days, today)
            lost = length == 0 and any(day < today for day in lesson_days)
            ok = lost == want
            assumed += used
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


def _inactive(
    want: Any, at: datetime, active_days: set[date], scenario: Scenario, ruleset: RuleSet
) -> tuple[int, int, Assumed]:
    """The limit of an inactive-days condition, the count at ``at``, and what the two assumed.

    The count runs from the last active day: the install or a lesson. Written as
    ``{days, contacts}``, it also runs from the scenario's contacts up to ``at`` when
    ``contacts`` is true, and a count that a contact shortened assumes that switch.
    """
    today = at.date()
    plain = days_inactive(active_days, today)
    if not isinstance(want, Mapping):
        return want, plain, ()
    limit, assumed = ruleset.resolve(want["days"], scenario.profile)
    counts, counted = ruleset.resolve(want.get("contacts", False), scenario.profile)
    if not counts:
        return limit, plain, assumed
    reached = {contact.date() for contact in scenario.contacts if contact <= at}
    moved = days_inactive(active_days | reached, today)
    return limit, moved, assumed + (counted if moved != plain else ())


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
