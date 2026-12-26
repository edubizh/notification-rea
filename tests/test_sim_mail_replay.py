"""The simulator's emails beside the mails one account of ours received (Q-084, Q-086).

``findings/sim/observed/web-account-mails.yaml`` lists the seven mails that the inbox of the
project's one web test account held on its days 0 to 12, from its sign-up to the last pull, each
with its Date header (EV-0281, EV-0296, EV-0312, EV-0313), and the days of a public archive of
another sign-up (EV-0052). No scenario of the account is in ``scenarios/`` (the file says why), so
the tests build the user from the file, with the account's own delay of 23 hours that the file's
profile states (EV-0295). They hold four things:

* every mail has its simulated email, as close as the file says, or the file says what the
  simulator has instead;
* the simulator sends no other email up to the last pull, except in the span the inbox did not
  see;
* what the one account cannot tell apart stays a named stand-in: every first day of the weekly
  mail from 0 to 6 gives the same mails on it;
* the same rules give the days of the public archive, whose one day without a reminder mail is a
  Saturday too, by dates that state no zone.

The email rules were written from these two records, so each match here is a fit and not a test:
a fit for which evenings carry a mail and for the stop mail's day, at the account's own delay,
and the weekly mail's minute was taken from that same mail. At the rule set's 23.5 hours, which
the four scenarios with email use, the rules give this account 22:13:47 on each evening, 30 to 90
minutes after each of its three reminder mails and its stop mail; for the hour the rule is a
stand-in.
A disagreement is written into the file, so a rule change that removes one fails here until the
file is brought along.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Any

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.model import Event, RuleSet, Scenario

from .conftest import REPO

PATHS = RepoPaths(REPO)
OBSERVED: dict[str, Any] = yamlio.load(
    PATHS.sim_rules.parent / "observed" / "web-account-mails.yaml"
)
RULES = files.load_ruleset(PATHS)
REMINDER = "R-EMAIL-PRACTICE-REMINDER"
STOP = "R-EMAIL-LAST-REMINDER"
WEEKLY = "R-EMAIL-WEEKLY-PROGRESS"


def user(**profile: Any) -> Scenario:
    """The account as a scenario, with any setting changed that ``profile`` names."""
    return Scenario.from_dict(
        {
            "id": "web-account-mails",
            "title": "The web test account's first thirteen days by mail",
            **{key: OBSERVED[key] for key in ("platform", "start", "days", "install_at")},
            "lessons": OBSERVED["lessons"],
            "profile": {**OBSERVED["profile"], **profile},
        }
    )


USER = user()
LESSON = USER.lessons[0]
MAILS: list[dict[str, Any]] = OBSERVED["mails"]
RULED = [mail for mail in MAILS if mail["rule"] is not None]


def moment(entry: dict[str, Any]) -> datetime:
    """An entry's day and its time, with seconds where the file gives them."""
    clock = entry["at"] if len(entry["at"]) == 8 else entry["at"] + ":00"
    day = USER.start + timedelta(days=entry["day"])
    return datetime.combine(day, datetime.strptime(clock, "%H:%M:%S").time())


READ_UNTIL = moment(OBSERVED["read_until"])


def emails(scenario: Scenario = USER, ruleset: RuleSet = RULES) -> list[Event]:
    """The simulator's emails up to the last pull of the inbox."""
    events = simulate(scenario, ruleset)
    return [event for event in events if event.surface == "email" and event.at <= READ_UNTIL]


def pair() -> tuple[list[tuple[dict[str, Any], Event]], list[Event]]:
    """Each mail with the simulated email that stands for it, and the emails left over."""
    left = emails()
    pairs = []
    for mail in RULED:
        candidates = [e for e in left if e.rule == mail["rule"] and e.day == mail["day"]]
        assert candidates, f"no simulated {mail['rule']} on day {mail['day']} for {mail['at']}"
        nearest = min(candidates, key=lambda e: abs(e.at - moment(mail)))
        left.remove(nearest)
        pairs.append((mail, nearest))
    return pairs, left


def with_param(name: str, value: Any) -> RuleSet:
    """The rule set with one parameter changed."""
    return replace(RULES, params={**RULES.params, name: replace(RULES.params[name], value=value)})


def test_every_mail_with_a_rule_has_its_simulated_email_or_a_named_disagreement() -> None:
    pairs, _ = pair()
    assert len(pairs) == 5
    for mail, event in pairs:
        apart = abs(event.at - moment(mail))
        if "simulated" in mail:
            assert event.at == moment({"day": mail["day"], "at": mail["simulated"]}), mail
            assert apart > timedelta(seconds=60), f"no longer a disagreement: {mail}"
            assert mail["gap"]
        else:
            assert apart <= timedelta(seconds=mail.get("within_seconds", 60)), (mail, event.at)


def test_the_simulator_sends_no_other_email_up_to_the_last_pull_but_in_the_unseen_span() -> None:
    _, left = pair()
    assert [(e.day, f"{e.at:%H:%M:%S}", e.rule) for e in left] == [
        (entry["day"], entry["at"], entry["rule"]) for entry in OBSERVED["not_known"]
    ]
    first, last = moment(OBSERVED["unseen"]["from"]), moment(OBSERVED["unseen"]["to"])
    assert all(first <= event.at <= last for event in left)


def test_the_file_sorts_its_mails_into_matched_disagreeing_and_unruled() -> None:
    # Seven mails: the two of the sign-up have no rule; of the five others three are matched at
    # the account's own 23 hours (the first reminder and the stop mail at 2 s, the weekly mail at
    # 55 s, its minute taken from it) and two reminders are dated 15 and 60 minutes before the
    # simulated time.
    unruled = [mail for mail in MAILS if mail["rule"] is None]
    apart = [mail for mail in RULED if "simulated" in mail]
    assert (len(MAILS), len(unruled), len(RULED) - len(apart), len(apart)) == (7, 2, 3, 2)
    assert all(mail["why"] for mail in unruled)
    early = [moment({"day": m["day"], "at": m["simulated"]}) - moment(m) for m in apart]
    assert [round(gap.total_seconds() / 60) for gap in early] == [15, 60]
    assert len(OBSERVED["not_known"]) == 2


def test_the_rules_give_a_reminder_a_day_none_on_the_saturday_and_the_stop_on_day_seven() -> None:
    assert [(event.day, event.rule) for event in emails()] == [
        (1, REMINDER),
        (2, REMINDER),
        (3, REMINDER),
        (4, REMINDER),
        (5, REMINDER),
        (6, WEEKLY),
        (7, STOP),
    ]
    assert RULES.params["email_stop_after_days"].value == 7


def test_the_first_reminder_mail_is_simulated_at_the_moment_of_the_first_push() -> None:
    # The account's first mail is dated two seconds after its first web push's send time, 23
    # hours after the lesson (EV-0295, EV-0296): the rules give both from one delay, the
    # account's own 23 hours from the file's profile.
    events = simulate(USER, RULES)
    push = next(event for event in events if event.rule == "R-PRACTICE-REMINDER")
    mail = next(event for event in events if event.rule == REMINDER)
    assert push.at == mail.at == LESSON + timedelta(hours=23)


def test_each_mail_after_the_sign_up_is_dated_whole_quarter_hours_before_the_lessons_hour() -> None:
    # EV-0312: 4, 5, 8, 9 and 4 quarter-hours before the lesson's time of day, plus 2 to 8 s.
    grid = []
    for mail in RULED:
        at = moment(mail)
        before = datetime.combine(at.date(), LESSON.time()) - at
        quarters = round(before.total_seconds() / 900)
        grid.append((quarters, int(quarters * 900 - before.total_seconds())))
    assert grid == [(4, 2), (5, 3), (8, 2), (9, 8), (4, 2)]


def test_the_weekly_mail_came_on_a_saturday_with_no_reminder_that_evening() -> None:
    # A check of the file and of the params set from it, not of a rule: the file dates the weekly
    # mail on a Saturday in the account's zone (in UTC mail 6 is a Sunday), "no reminder" means
    # that the file lists none for that evening, an inbox absence (EV-0313), and the weekday and
    # the minute were taken from this mail.
    weekly = [mail for mail in MAILS if mail["campaign"] == "WeeklyUpdate"]
    assert [(mail["day"], f"{moment(mail):%A}") for mail in weekly] == [(6, "Saturday")]
    assert not [m for m in MAILS if m["day"] == 6 and m["campaign"] == "practice_reminder"]
    assert RULES.params["weekly_email_weekday"].value == moment(weekly[0]).weekday() == 5
    assert RULES.params["weekly_email_time"].value == f"{moment(weekly[0]):%H:%M}"


def test_this_account_cannot_tell_from_which_day_the_weekly_mail_starts() -> None:
    # The sign-up was on a Sunday in the account's zone (a Monday in UTC), so its first Saturday
    # is its sixth day. Every first day from
    # 0 to 6 gives the same mails here; the rule set's 6 is a stand-in that this test names.
    first = "weekly_email_first_after_days"
    assert f"{USER.start:%A}" == "Sunday"
    assert RULES.params[first].value == 6
    assert RULES.params[first].confidence == "inferred"
    as_set = [(event.at, event.rule) for event in emails()]
    for days in range(7):
        assert [(e.at, e.rule) for e in emails(ruleset=with_param(first, days))] == as_set
    assert WEEKLY not in {event.rule for event in emails(ruleset=with_param(first, 7))}


def test_the_rules_give_the_days_of_the_public_archive() -> None:
    # The archive's account: a sign-up taken as Tuesday 2026-09-29 (the archive does not state
    # it), no lesson modelled (the archive does not say what the account did), a practice mail on
    # five of the next six days, none on the fourth, a Saturday by dates that state no zone, and
    # the stop mail on the seventh (EV-0052, EV-0357). Its hours and its settings are not ours to
    # state: only the days are compared.
    archive = OBSERVED["archive"]
    start = date.fromisoformat(archive["start"])
    reader = Scenario.from_dict(
        {
            "id": "archive-2026",
            "title": "The public archive's sign-up",
            "platform": "web",
            "start": archive["start"],
            "days": 9,
            "install_at": "12:00",
            "profile": {"email": True, "smart_scheduling": True},
        }
    )
    sent = [(e.day, e.rule) for e in simulate(reader, RULES) if e.surface == "email"]
    assert [day for day, rule in sent if rule == REMINDER] == archive["reminder_days"]
    assert [day for day, rule in sent if rule == STOP] == [archive["stop_day"]]
    assert WEEKLY not in {rule for _, rule in sent}
    without = sorted(set(range(1, archive["stop_day"])) - set(archive["reminder_days"]))
    assert [f"{start + timedelta(days=day):%A}" for day in without] == ["Saturday"]


def test_with_smart_scheduling_off_the_mails_come_at_the_reminder_time() -> None:
    # Not observed: no account of ours had smart scheduling off. The settings page puts the
    # reminder time under the email reminder (EV-0049), and these rules keep that reading.
    fixed = [event for event in emails(user(smart_scheduling=False)) if event.rule != WEEKLY]
    assert [(event.day, event.rule) for event in fixed] == [
        *((day, REMINDER + "-FIXED") for day in (1, 2, 3, 4, 5)),
        (7, STOP + "-FIXED"),
    ]
    assert {f"{event.at:%H:%M}" for event in fixed} == {RULES.params["reminder_time"].value}


def test_every_entry_of_the_observed_file_cites_evidence() -> None:
    entries = [*MAILS, *OBSERVED["not_known"], OBSERVED["unseen"], OBSERVED["archive"]]
    assert all(entry["evidence"] for entry in entries)
