"""What must hold for every simulated user, whatever the combination (Q-056).

Hypothesis draws a user: a profile (the settings, the phone, the experiment arms and the values the
server computes per user) and a timeline of lessons. Each property replays the repo's own rules,
`findings/sim/rules.yaml`, over that user, so every rule is checked against every combination the
strategies can draw. The reachability tests at the end check that the strategies do reach every
Android rule, so that no property holds only because nothing fired.
"""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import datetime, time, timedelta
from itertools import pairwise
from typing import Any

import pytest
from hypothesis import Phase, find, given, settings
from hypothesis import strategies as st

from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.matrix import meet, read
from nrea.sim.model import Event, Scenario
from nrea.sim.transcript import render

from .conftest import REPO

PATHS = RepoPaths(REPO)
RULES = files.load_ruleset(PATHS)
NAMES = files.catalog_names(PATHS)

LABELS = {"confirmed", "observed", "published", "inferred"}
EVIDENCE_ID = re.compile(r"^EV-[0-9]{4}$")
# Where a notification shows: a push from the server, or one that the phone posts by itself.
NOTIFICATION_SURFACES = {"push", "local"}

# The end-of-lesson re-asks by arm of notif_android_contextual_se_opt_in_v2, as the code has them
# (EV-0081, EV-0094, EV-0109): what is asked, at most how many times, and the calendar days required
# before the 2nd, 3rd and each later ask, the last value repeating.
REASKS: dict[str, tuple[str, int, tuple[int, ...]]] = {
    "CONTROL": ("A-ANDROID-SESSION-END-TURN-ON", 2, (3,)),
    "PARITY": ("A-ANDROID-SESSION-END-CONTEXTUAL", 2, (2,)),
    "SPREAD_OUT": ("A-ANDROID-SESSION-END-CONTEXTUAL", 8, (2, 2, 2, 7, 7, 14)),
    "SHOW_MORE": ("A-ANDROID-SESSION-END-CONTEXTUAL", 12, (2, 2, 2, 7, 7, 7, 7, 14)),
}
REASK_IDS = {emits for emits, _, _ in REASKS.values()}

# The profile keys and their values come from the combination matrix, so that the properties and
# the matrix vary the same dimensions. The threshold of a number is tested in the engine's tests.
MATRIX = files.load_matrix(PATHS)
PROFILE: dict[str, st.SearchStrategy[Any]] = {
    dimension.key: st.sampled_from(dimension.values) for dimension in MATRIX.dimensions
}

PROPERTY = settings(max_examples=150, deadline=None)
SEARCH = settings(max_examples=3000, deadline=None, database=None, phases=[Phase.generate])


ANDROID = st.just("android")
ANY_PLATFORM = st.sampled_from(["android", "ios", "web"])


def _clock(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


@st.composite
def users(
    draw: st.DrawFn,
    platform: st.SearchStrategy[str] = ANDROID,
    max_days: int = 60,
    **profile: st.SearchStrategy[Any],
) -> Scenario:
    """A user who installs on day 0 and practices on some of the following days, at any time."""
    days = draw(st.integers(1, max_days))
    install = draw(st.integers(0, 24 * 60 - 1))
    practiced = draw(st.lists(st.booleans(), min_size=days, max_size=days))
    lessons = [
        {"day": day, "at": _clock(draw(st.integers(install if day == 0 else 0, 24 * 60 - 1)))}
        for day, did in enumerate(practiced)
        if did
    ]
    return Scenario.from_dict(
        {
            "id": "generated",
            "title": "a generated user",
            "platform": draw(platform),
            "start": "2026-01-05",
            "days": days,
            "install_at": _clock(install),
            "profile": draw(st.fixed_dictionaries({**PROFILE, **profile})),
            "lessons": lessons,
        }
    )


def _sent(events: list[Event]) -> list[Event]:
    return [event for event in events if event.kind != "user"]


@PROPERTY
@given(users(platform=ANY_PLATFORM, push_permission=st.just(False)))
def test_no_notification_shows_while_notifications_are_off(user: Scenario) -> None:
    shown = [e for e in simulate(user, RULES) if e.surface in NOTIFICATION_SURFACES]
    assert shown == []


@PROPERTY
@given(users(push_permission=st.just(True)))
def test_no_reask_comes_while_notifications_are_on(user: Scenario) -> None:
    assert [e for e in simulate(user, RULES) if e.emits in REASK_IDS] == []


@PROPERTY
@given(users(max_days=120, push_permission=st.just(False)))
def test_reasks_keep_to_the_cap_and_the_ladder_of_the_users_arm(user: Scenario) -> None:
    asks = [e for e in simulate(user, RULES) if e.emits in REASK_IDS]
    emits, cap, gaps = REASKS[user.profile["reask_arm"]]
    assert {e.emits for e in asks} <= {emits}
    assert len(asks) <= cap
    for shown, (before, after) in enumerate(pairwise(asks), start=1):
        required = gaps[min(shown, len(gaps)) - 1]
        assert (after.at.date() - before.at.date()).days >= required


@PROPERTY
@given(users())
def test_no_streak_alarm_goes_off_after_a_lesson_that_day(user: Scenario) -> None:
    for alarm in (e for e in simulate(user, RULES) if e.emits == "N-STREAK-ALARM"):
        same_day = [at for at in user.lessons if at.date() == alarm.at.date()]
        assert all(at > alarm.at for at in same_day)


@PROPERTY
@given(users(platform=ANY_PLATFORM))
def test_every_event_carries_its_rule_a_label_and_evidence_ids(user: Scenario) -> None:
    rule_ids = {rule.id for rule in RULES.rules}
    channel_ids = {channel.id for channel in RULES.channels}
    for event in _sent(simulate(user, RULES)):
        assert event.rule in rule_ids
        assert event.confidence in LABELS
        assert event.evidence
        assert all(EVIDENCE_ID.match(ev) for ev in event.evidence)
        assert bool(event.channel) == bool(event.channel_rule)
        assert not event.channel_rule or event.channel_rule in channel_ids


@PROPERTY
@given(users(platform=ANY_PLATFORM))
def test_the_timeline_is_in_time_order_and_inside_the_scenario(user: Scenario) -> None:
    events = simulate(user, RULES)
    assert [e.at for e in events] == sorted(e.at for e in events)
    assert all(user.installed_at <= e.at < user.end for e in events)


@PROPERTY
@given(users(platform=ANY_PLATFORM))
def test_the_same_user_always_gets_the_same_transcript(user: Scenario) -> None:
    first, second = simulate(user, RULES), simulate(user, RULES)
    assert first == second
    assert render(user, RULES, first, NAMES) == render(user, RULES, second, NAMES)


# A phone that is off, and a contact that is no lesson (Q-054, from the real sends of Q-055).


@st.composite
def phones(draw: st.DrawFn, **profile: st.SearchStrategy[Any]) -> Scenario:
    """A user whose phone is off for up to four spans, and whose app reaches the server at times.

    The spans lie between pairs of drawn minutes, so they come in order and apart. One that would
    hold the install or a lesson is left out, and so is a contact inside a span.
    """
    user = draw(users(max_days=30, **profile))
    midnight = datetime.combine(user.start, time.min)
    total = user.days * 24 * 60
    cuts = sorted(draw(st.lists(st.integers(0, total), max_size=8, unique=True)))
    busy = (user.installed_at, *user.lessons)
    off = [
        (first, back)
        for first, back in (
            (midnight + timedelta(minutes=a), midnight + timedelta(minutes=b))
            for a, b in zip(cuts[::2], cuts[1::2], strict=False)
        )
        if not any(first <= at < back for at in busy)
    ]
    minutes = draw(st.lists(st.integers(0, total - 1), max_size=3, unique=True))
    contacts = sorted(
        at
        for at in (midnight + timedelta(minutes=minute) for minute in minutes)
        if at >= user.installed_at and not any(first <= at < back for first, back in off)
    )
    return replace(user, off=tuple(off), contacts=tuple(contacts))


@PROPERTY
@given(phones())
def test_a_phone_that_is_off_decides_nothing(user: Scenario) -> None:
    for event in _sent(simulate(user, RULES)):
        assert event.decided_by != "client" or not user.is_off(event.at)


@PROPERTY
@given(phones())
def test_only_a_push_sent_to_a_phone_that_is_off_waits(user: Scenario) -> None:
    for event in _sent(simulate(user, RULES)):
        waits = event.surface == "push" and user.is_off(event.at)
        assert (event.delivery is not None) == waits


@PROPERTY
@given(phones(push_permission=st.just(True)))
def test_a_push_that_waited_arrives_when_the_phone_is_on_and_is_posted_then(user: Scenario) -> None:
    most = len(RULES.params["resend_minutes"].value) + 1
    silent = {rule.id for rule in RULES.rules if rule.silent}
    for event in simulate(user, RULES):
        delivery = event.delivery
        if delivery is None:
            continue
        assert 1 <= delivery.sends <= most
        assert list(delivery.sent) == sorted(delivery.sent)
        if delivery.arrived is None:
            assert delivery.posts == 0
            continue
        assert not user.is_off(delivery.arrived)
        assert all(sent < delivery.arrived for sent in delivery.sent)
        if event.rule in silent:
            # Sent once, and nothing is left to post again on a phone that was off.
            assert (delivery.sends, delivery.posts) == (1, 0)
        else:
            assert 1 <= delivery.posts <= delivery.sends


CHURN_PUSHES = ("R-CHURN-PREVENTION-PUSH", "R-CHURN-PREVENTION-SECOND")


def _too_close(user: Scenario) -> list[tuple[datetime, datetime]]:
    """(a reminder's send, a churn-prevention send less than the distance before it)."""
    events = simulate(user, RULES)
    distance = timedelta(minutes=RULES.params["reminder_spacing_minutes"].value)
    others = [sent for e in events if e.rule in CHURN_PUSHES for sent in e.send_times]
    reminders = [e.at for e in events if e.rule == "R-PRACTICE-REMINDER"]
    return [(at, sent) for at in reminders for sent in others if at - distance < sent <= at]


@PROPERTY
@given(phones(push_permission=st.just(True), churn_prevention=st.just(True)))
def test_the_reminder_never_goes_out_within_the_distance_of_a_churn_prevention_send(
    user: Scenario,
) -> None:
    # Repeats to a phone that is off count as sends (EV-0243).
    assert _too_close(user) == []


def test_the_generated_phones_reach_a_reminder_that_is_held() -> None:
    held = ("reminder_spacing_step_minutes", "inferred")
    find(
        phones(push_permission=st.just(True), churn_prevention=st.just(True)),
        lambda user: any(
            held in e.assumes for e in simulate(user, RULES) if e.rule == "R-PRACTICE-REMINDER"
        ),
        settings=SEARCH,
    )


@PROPERTY
@given(phones())
def test_the_timeline_of_a_phone_that_goes_off_is_in_time_order(user: Scenario) -> None:
    events = simulate(user, RULES)
    assert [e.at for e in events] == sorted(e.at for e in events)
    assert all(user.installed_at <= e.at < user.end for e in events if e.kind != "user")


def test_the_generated_phones_reach_a_push_that_is_posted_more_than_once() -> None:
    # Two pushes whose repeats interleave while the phone is off, so the properties above are
    # not about single pushes only.
    find(
        phones(push_permission=st.just(True), churn_prevention=st.just(True)),
        lambda user: any(e.delivery and e.delivery.posts > 1 for e in simulate(user, RULES)),
        settings=SEARCH,
    )


# The free streak freeze by arm (EV-0108, EV-0111): the calendar days required between two gifts.
FREE_FREEZE_WAIT = {"OLD_CONTROL": 8, "COOLDOWN": 4, "MODEL_0_THRESHOLD": 8, "MODEL_1_THRESHOLD": 8}
AFTER_A_FROZEN_DAY = {"R-STREAK-FREEZE-USED", "R-ANDROID-ICON-FROZEN"}


@PROPERTY
@given(users(max_days=90))
def test_free_freezes_come_only_in_the_arms_that_give_them_and_keep_their_wait(
    user: Scenario,
) -> None:
    gifts = [e for e in simulate(user, RULES) if e.emits == "N-FREE-STREAK-FREEZE"]
    arm = user.profile["free_freeze_arm"]
    if arm == "CONTROL":
        assert gifts == []
    for earlier, later in pairwise(gifts):
        assert (later.at.date() - earlier.at.date()).days >= FREE_FREEZE_WAIT[arm]


@PROPERTY
@given(users(max_days=90))
def test_a_frozen_day_follows_a_missed_day_and_no_more_are_frozen_than_held(
    user: Scenario,
) -> None:
    """The freeze-used push and the frozen icon come the day after a frozen day, one freeze each."""
    events = simulate(user, RULES)
    lesson_days = {user.day_of(lesson) for lesson in user.lessons}
    after = sorted({e.day for e in events if e.rule in AFTER_A_FROZEN_DAY})
    for day in after:
        assert day - 1 not in lesson_days
        assert lesson_days and day - 1 > min(lesson_days)
        gifts = sum(e.emits == "N-FREE-STREAK-FREEZE" and e.day < day for e in events)
        assert sum(d <= day for d in after) <= user.profile["streak_freezes"] + gifts


@PROPERTY
@given(users(max_days=90, push_permission=st.just(True)))
def test_a_streak_saver_after_a_missed_day_comes_only_when_a_freeze_covered_it(
    user: Scenario,
) -> None:
    events = simulate(user, RULES)
    lesson_days = {user.day_of(lesson) for lesson in user.lessons}
    used = {e.day for e in events if e.rule == "R-STREAK-FREEZE-USED"}
    for event in events:
        if event.rule == "R-STREAK-SAVER" and event.day - 1 not in lesson_days:
            assert event.day in used


@PROPERTY
@given(users(max_days=90))
def test_the_icon_changes_only_within_six_days_of_the_last_open(user: Scenario) -> None:
    """The icon's week (EV-0145, EV-0147, EV-0149 to EV-0151): no check more than six days on."""
    opened = sorted({user.installed_at.date(), *(lesson.date() for lesson in user.lessons)})
    for event in simulate(user, RULES):
        if event.surface == "app_icon":
            last = max(day for day in opened if day <= event.at.date())
            assert (event.at.date() - last).days <= 6, event.rule


@PROPERTY
@given(users(streak_freezes=st.just(0), free_freeze_arm=st.just("CONTROL")))
def test_without_a_freeze_no_day_is_frozen(user: Scenario) -> None:
    events = simulate(user, RULES)
    assert not {e.rule for e in events} & AFTER_A_FROZEN_DAY
    assert not any(e.emits == "N-FREE-STREAK-FREEZE" for e in events)


@settings(max_examples=40, deadline=None)
@given(users(), st.data())
def test_the_matrix_gives_each_combination_what_a_plain_run_gives_it(
    user: Scenario, data: st.DataObject
) -> None:
    """The matrix reads each rule once for all combinations. A plain run of one must agree."""
    reading = read(user, RULES, MATRIX)
    combinations = st.fixed_dictionaries(PROFILE).filter(MATRIX.allows)
    for _ in range(5):
        combination = data.draw(combinations)
        plain = simulate(replace(user, profile=combination), RULES)
        for rule_id, found in reading.variants.items():
            (variant,) = [
                v for v in found if any(meet(c, MATRIX.cube(combination)) for c in v.cubes)
            ]
            assert variant.events == tuple(e for e in plain if e.rule == rule_id)


ANDROID_RULES = (
    "R-ANDROID-NOTIF-PRIMER",
    "R-ANDROID-OS-NOTIF-PERMISSION",
    "R-ANDROID-LOCAL-PRACTICE-REMINDER",
    "R-ANDROID-RESEND-PRACTICE",
    "R-ANDROID-RESEND-PRACTICE-TARGETED",
    "R-ANDROID-RESEND-STREAK-SAVER",
    "R-ANDROID-RESEND-STREAK-SAVER-TARGETED",
    # R-ANDROID-LATE-STREAK-SAVER is out of reach at the default streak saver hour of 22:00: it
    # follows a one-hour copy that came before 23:00 (EV-0155). test_sim_files reaches it at 20:03.
    "R-ANDROID-STREAK-ALARM-PROMO",
    "R-ANDROID-STREAK-ALARM",
    "R-ANDROID-ICON-NOON",
    "R-ANDROID-ICON-EVENING",
    "R-ANDROID-ICON-NIGHT",
    "R-ANDROID-REASK-CONTROL",
    "R-ANDROID-REASK-PARITY",
    "R-ANDROID-REASK-SPREAD-OUT",
    "R-ANDROID-REASK-SHOW-MORE",
    "R-ANDROID-ICON-FROZEN",
    "R-ANDROID-ICON-LOST-STREAK",
    "R-ANDROID-FREE-FREEZE-RETURN",
    "R-ANDROID-FREE-FREEZE-COOLDOWN",
    "R-ANDROID-FREE-FREEZE-MODEL-0",
    "R-ANDROID-FREE-FREEZE-MODEL-1",
    "R-ANDROID-HAPTIC-LOW-RATE",
    "R-ANDROID-HAPTIC-AR-WAU",
    "R-STREAK-FREEZE-USED",
    "R-CHURN-PREVENTION-PUSH",
    "R-CHURN-PREVENTION-SECOND",
    "R-SERVER-REPOST-PRACTICE",
    "R-SERVER-REPOST-STREAK-SAVER",
    "R-EMAIL-PRACTICE-REMINDER",
    "R-EMAIL-PRACTICE-REMINDER-FIXED",
    "R-EMAIL-LAST-REMINDER",
    "R-EMAIL-LAST-REMINDER-FIXED",
    "R-EMAIL-WEEKLY-PROGRESS",
)


def _fired(user: Scenario) -> set[str]:
    events = _sent(simulate(user, RULES))
    return {e.rule for e in events} | {e.channel_rule for e in events if e.channel_rule}


@pytest.mark.parametrize("rule_id", ANDROID_RULES)
def test_the_generated_users_reach_every_android_rule(rule_id: str) -> None:
    find(users(), lambda user: rule_id in _fired(user), settings=SEARCH)


@pytest.mark.parametrize("arm", ["SPREAD_OUT", "SHOW_MORE"])
def test_the_generated_users_reach_the_cap_of_each_global_arm(arm: str) -> None:
    emits, cap, _ = REASKS[arm]
    strategy = users(max_days=120, push_permission=st.just(False), reask_arm=st.just(arm))
    find(
        strategy,
        lambda user: sum(e.emits == emits for e in simulate(user, RULES)) == cap,
        settings=SEARCH,
    )
