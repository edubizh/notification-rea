"""Where in a user's lifecycle each rule fires (deliverable D3).

Every scenario is replayed, and each event is filed under the lifecycle state of the day it falls
on. The result is drawn as a Mermaid state diagram and listed as a table. Both are generated, so
the lifecycle model cannot drift away from the rules and the transcripts.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.files import CatalogEntry
from nrea.sim.matrix import Matrix
from nrea.sim.model import Event, Rule, RuleSet, Scenario
from nrea.sim.state import (
    AT_RISK_MAU_DAYS,
    AT_RISK_WAU_DAYS,
    CURRENT_WITHIN_DAYS,
    RESURRECTED_AFTER_DAYS,
)
from nrea.sim.transcript import day_ranges, day_state

# state id -> (label in the diagram, meaning, the stage name used in docs/00-mission.md)
STATES: Mapping[str, tuple[str, str, str]] = {
    "new": ("New", "First active day ever", "onboarding, new"),
    "current": ("Current", "Active today and in the past week", "active"),
    "at_risk_wau": (
        "At-risk WAU",
        f"Inactive, days 1 to {AT_RISK_WAU_DAYS}",
        "streak at risk, then lapsing",
    ),
    "at_risk_mau": (
        "At-risk MAU",
        f"Inactive, days {AT_RISK_WAU_DAYS + 1} to {AT_RISK_MAU_DAYS}",
        "lapsed",
    ),
    "dormant": ("Dormant", f"Inactive, day {AT_RISK_MAU_DAYS + 1} on", "churned"),
    "reactivated": (
        "Reactivated",
        f"Active again, last active {CURRENT_WITHIN_DAYS + 1} to {RESURRECTED_AFTER_DAYS} days ago",
        "back",
    ),
    "resurrected": (
        "Resurrected",
        f"Active again, last active more than {RESURRECTED_AFTER_DAYS} days ago",
        "resurrected",
    ),
}

# The transitions follow from the state definitions, and a test derives them from the state
# function. The label is what the user does; a day number counts the days since the last practice.
TRANSITIONS = (
    ("[*]", "new", "installs"),
    ("new", "current", "practices the next day"),
    ("new", "at_risk_wau", "misses a day"),
    ("current", "at_risk_wau", "misses a day"),
    ("at_risk_wau", "current", f"practices within {CURRENT_WITHIN_DAYS} days"),
    # A state is the state at a day's end, and a return takes its state from the state of the
    # day before, as in Duolingo's formulas (EV-0263): no lesson moves a user from at-risk WAU
    # to reactivated, or from at-risk MAU to resurrected. A test in tests/test_sim_state.py
    # holds that for a lesson 2 to 44 days after the last one, and a second test holds where
    # that parts from the second account's own buckets: at exactly 7 and 30 days (EV-0270).
    ("at_risk_wau", "at_risk_mau", f"day {AT_RISK_WAU_DAYS + 1} without practice"),
    (
        "at_risk_mau",
        "reactivated",
        f"practices on days {CURRENT_WITHIN_DAYS + 1} to {RESURRECTED_AFTER_DAYS}",
    ),
    ("at_risk_mau", "dormant", f"day {AT_RISK_MAU_DAYS + 1} without practice"),
    ("dormant", "resurrected", "practices"),
    ("reactivated", "current", "keeps practicing"),
    ("reactivated", "at_risk_wau", "misses a day"),
    ("resurrected", "current", "keeps practicing"),
    ("resurrected", "at_risk_wau", "misses a day"),
)


# A state with no rule is a gap in the rules, not a finding about the product. This section says,
# platform by platform, what the findings hold where no rule fires, and what is not known (Q-080,
# Q-070). A test checks that every catalog id it names is one the model does not place.
LEFT_OUT = (
    "## What the model leaves out",
    "",
    "A state with no rule is a gap in the rules. It does not say that Duolingo sends or shows "
    "nothing there. This section says, platform by platform, what the findings hold for the "
    'cells that read "no rule fires" or "no scenario", and what is not known.',
    "",
    "### Android",
    "",
    "- **On the day of a return (reactivated, resurrected).** No rule is about a return, and "
    "the rules give the day a user comes back nothing of its own: the transitions into "
    "`reactivated` and `resurrected` in the table of transitions. The one into `reactivated` "
    "brings nothing. The one into `resurrected` brings the weekly progress email and nothing "
    "else, because in the one scenario that makes it the day of the return is a Saturday, the "
    "weekday on which the rule sends that email to any account that practiced in the last "
    "three weeks; on another weekday that row would read as the other does. "
    "What our two installs showed came at opens of the app with no lesson: two "
    "offline and with the device's clock moved forward, and a third, on 2026-12-15, online "
    "and on the real clock [observed: EV-0304]. None of the three included a lesson, so by "
    "the model's own definition no install changed state. One install showed "
    '"Am I dreaming? You came back!" with the button "LET\'S GO!" at an open 31 days after '
    # The app's string has a typographic apostrophe, kept as it is.
    'its one lesson [observed: EV-0147]. The other showed "Welcome back! It’s so good to see '  # noqa: RUF001
    'you again!" with the button "START MINI REVIEW" at an open 14 days and 17 hours after '
    "its sign-up's asks and 8 days after an earlier open, and closing that screen led to the "
    "ask to create a profile [observed: EV-0150]. The third open, of the first install 13 "
    'days after its lesson, showed the same "Welcome back!" screen, and closing it led to '
    "the home screen with no profile ask [observed: EV-0304]. A day after that third open the "
    "install's practice pushes came back: for each of the next six days it received one "
    "that was first sent within five seconds after the second at which the app wrote its "
    "copy of the user at the open, plus whole days, and a flagged one first sent in the "
    "afternoon; then a second stop notice, first sent on the seventh day after the open "
    "[observed: EV-0309, EV-0321, EV-0322]. That the open brought them back is one of at "
    "least two readings of that one install [inferred from EV-0322], and no install left "
    "unopened after a notice had been read when this was written (Q-089). The rule set "
    "gives those days with two switches, and not all of their sends: `contact_moves_stop`, "
    "the first of those readings (the count of seven days that ends the practice pushes "
    "and places the stop notice runs from the last lesson or from a later contact that a "
    "scenario lists), and `contact_moves_reminder` for the reminder's minute. It also sends "
    "a second flagged push on each of the six days, which the install did not receive, and "
    "each notice at the reminder's minute, about an hour after the install's was first sent "
    '(`findings/sim/README.md`, "What the fifteenth to twentieth day added"). '
    "Both texts are in the app's code "
    "[confirmed: EV-0214]; what picks between the two screens was not read. After the first "
    "of these opens the icon's checks ran again on seven evenings, which the icon rule covers "
    "[observed: EV-0147]. The model counts only a lesson as activity for its states. In the "
    "rule set two things also run from a contact that a scenario lists: the count of days "
    "that starts and ends the practice pushes, and the reminder's minute. The app's own names "
    "for the two screens, `OnboardingResurrectWelcomeFragment` and "
    "`ReactivatedWelcomeActivity`, suggest that the product treats an open after a lapse as "
    "a return [inferred from EV-0214, EV-0150].",
    "- **Pushes for a return.** The app's code handles six push kinds whose names point to a "
    "lapse or a return: `reactivation`, `resurrection`, `resurrected_quest`, "
    "`continuous_resurrection`, `comeback_boost` and `friends_resurrection` [confirmed: "
    "EV-0237]. Handed to the phone offline as payloads we wrote ourselves, each was shown as "
    "a notification [observed: EV-0253]; that shows what the phone does with them, not that "
    "the server sends them. Two of the six have been received. One was received by each of "
    "two users, the Android install and the web test account, in six copies on Android, "
    "where it had waited for the phone, and once on the "
    "web: a push of the type `reactivation`, on the Android install first sent 13 days to the "
    "second after the app last wrote its copy of the user, on its twenty-sixth day without a "
    "lesson, and on the web test account's browser on the thirteenth day after its one "
    "lesson, each six days after its stop notice [observed: EV-0372, EV-0368]. The rule set "
    "has one rule for it, `R-REACTIVATION-PUSH`: one push on the thirteenth day of the count "
    "that places the stop notice, at the reminder's time of day [inferred from EV-0368, "
    "EV-0372]. Both pushes were in hand when the rule was written, so it fits them and tests "
    "neither, and the days it prints in the tables above are the rule's. On 2026-12-30 a "
    "second of the six was received: the service worker of each of the two trial web users' "
    "browsers reported one push of the type `continuous_resurrection`, with a day offset of "
    "21, whose send-time field lies 21 days and 1 second after a History visit of "
    "the profile's walk of 2026-12-09; no words were seen, and both walks fell on one "
    "evening [observed: EV-0382]. No rule sends it: the two pushes are data "
    "(`findings/sim/observed/web-trial-pushes.yaml`), and that one count of days gives "
    "every user both pushes is one of at least three readings [inferred from EV-0368, "
    "EV-0372, EV-0382]. When the server "
    "sends the other four is not known, and they have no rule. None of the six was "
    "among the 64 messages of the queue read on 2026-12-09, which were sent from the evening "
    "of the install's fourth day without a lesson to the evening of its seventh [observed: "
    "EV-0243], nor among the 7 of the queue read on 2026-12-12, sent on its eighth and its "
    "tenth day [observed: EV-0259], nor among the 3 of the queue read on 2026-12-15, sent on "
    "its eleventh and its twelfth day [observed: EV-0302]; that install was not opened in "
    "those days. Nor was one among the 14 of the queue read on 2026-12-16, sent on its "
    "thirteenth and its fourteenth day, after one open without a lesson [observed: EV-0304, "
    "EV-0309], nor among the 66 of the queue read on 2026-12-25, sent on its fifteenth to "
    "its twentieth day [observed: EV-0321]. By the rule's count none of those days was a "
    "thirteenth: the open of 2026-12-15 came a day before the thirteenth day of the count "
    "from the write of 2026-12-03 [inferred from EV-0304, EV-0372].",
    "- **Two code paths at an open after a lapse.** The free streak freeze at an app open "
    "needs a streak of at least 1 and fewer than two freezes [confirmed: EV-0152], so its "
    "rules give nothing at an open with no streak, and they are among the rules that no "
    "scenario exercises. The code lets the count of the re-asks at a lesson's end be reset "
    "only within 10 minutes of a new resurrection time in the app's saved record, at most "
    "once per such time [confirmed: EV-0213]; the callers of that step were not read, so "
    "when it runs is not known. The simulator has no resurrection time, so no rule models "
    "the reset.",
    "- **After the first week, on the phone (at-risk MAU, dormant).** The rules give an "
    "Android scenario two things here: the icon's week after an open, and the weekly progress "
    "email on Saturdays, the weekday in the account's zone of the one such mail an inbox of "
    "ours received, which falls on the sixth day after its Sunday sign-up as well [inferred "
    "from EV-0312]. By the rules, in `resurrected` the seventh day without a lesson is a "
    "Saturday, so the stop mail and the weekly mail come on one day, which no record shows "
    "[simulated; rules inferred from EV-0312, EV-0052, EV-0053]. "
    "What a phone does by itself was run offline with the clock "
    "moved forward, on one install: from 2026-12-03 to 2027-01-02 on its clock it posted no "
    "notification, and it held no alarm after the icon check of the seventh midnight "
    '[observed: EV-0145]. Its widget\'s card then stood at "1 week without you" to the end of '
    "that run, which is the run's doing: a clock move does not trigger Android's hourly "
    "update of a widget. One update given by hand on day 31 built a card that counted 31 "
    "days [observed: EV-0146], and after one open of the app that day the card was rebuilt "
    'at the icon\'s checks and counted on, as far as "37 days waiting for you" [observed: '
    "EV-0147]. The count's rule in the code has no last step [confirmed: EV-0142]; that the "
    "widget of a phone left alone keeps counting is our reading of the three [inferred from "
    "EV-0142, EV-0146, EV-0147]. The widget is a surface and not an event, so it has no rule "
    "(N-WIDGET-STREAK).",
    "- **After the first week, from the server.** From our own install this is known up to "
    "its twenty-eighth day without a lesson, 2026-12-30, when its queue was last read: "
    "three practice pushes on the seventh day and no stop notice received by then [observed: "
    "EV-0243]; the stop notice, a push of the type `passive_aggressive`, first sent on the "
    "eighth day and received on the tenth, and no practice push received that was sent from "
    "the eighth day to the evening of the tenth [observed: EV-0259], nor any with a send time "
    "from then to 03:11:41 on the fourteenth, five days and eight hours after the notice's "
    "first send; in that pause the queues held a second year-in-review push and one silent "
    "push a day [observed: EV-0302, EV-0309]. The install was opened once on the thirteenth "
    "day, without a lesson [observed: EV-0304], and the two practice pushes of the "
    "fourteenth followed: the paragraph on the day of a return, above. Two a day were "
    "received for each day to the nineteenth, then a second stop notice, first sent on the "
    "twentieth, 6 days and 23 hours after the app's write of its user copy at the open, as "
    "the first had been after the write of 2026-12-03; no message received was sent in the "
    "3 days and 8 hours from that notice's last send to the read, and none of the queue's "
    "66 was a silent push [observed: EV-0321, EV-0322]. The queue read on 2026-12-30, 7 days "
    "and 22 hours after that notice's first send, held seven messages and among them no "
    "practice push, no stop notice and no silent push: six were one push of the type "
    "`reactivation`, first sent on the twenty-sixth day, 13 days to the second after the "
    "write at the open and six days and an hour after the notice's first send, and one was "
    "a campaign push of the type `notify_promo`, first sent on the twenty-seventh [observed: "
    "EV-0372, EV-0373]. The app had not been opened since the thirteenth day, and its copy of "
    "the user kept that day's write time through both reads [observed: EV-0374]. How long "
    "the pause lasts for a user who does nothing is not known, nor what follows the "
    "come-back push on this install (Q-098); on the web two trial users each received a "
    "push of another come-back kind, with a day offset of 21 [observed: EV-0382]. "
    "Set beside this model's states, the "
    "seven days with a reminder before the first notice are the six it calls at-risk WAU "
    "and the first it calls at-risk MAU, and that notice was first sent on the second day "
    "it calls at-risk MAU "
    "[inferred from EV-0013, EV-0127, EV-0134, EV-0243, EV-0259]; with the blog post's "
    "seven days of at-risk WAU, "
    "taken to the day, the seven days with a reminder are the at-risk WAU days and the "
    "notice's day is the first at-risk MAU day [inferred from EV-0019]. The rule set's own "
    "stop, on the seventh day without a lesson, falls on the first day this model calls "
    "at-risk MAU. "
    "Whether the server counts by that state is not known. For the first notice, one "
    "install could not tell it "
    "from a count of seven reminders, from seven days less one hour counted from the app's "
    "last write of its user copy at 20:01:34 on 2026-12-03, or from five days that no streak "
    "freeze covered, if the notice comes the day after the fifth "
    "(`findings/sim/rules.yaml`, `stop_after_days`). The second notice, first sent on the "
    "twentieth day without a lesson, is not given by a count of seven days from the lesson, "
    "by seven reminders and then the notice (thirteen came before it from the lesson, six "
    "since the open's write) or by a number of all practice pushes (16 before the first and "
    "12 before the second, counted from each write). Counted from each write, six reminders "
    "without the churn-prevention flag came before each notice [observed: EV-0134, EV-0243, "
    "EV-0309, EV-0321]. So the second notice lies seven days less one hour, to within a "
    "second, after the write at the open, and equally six days less one hour after the first "
    "reminder at the reminders' new second, after six reminders counting that one [inferred "
    "from EV-0322]. The rule set places its "
    "stop seven days after the last lesson: the number is published (EV-0004, EV-0050), and "
    "counting it from the last lesson is our reading. Since 2026-12-25 the count also runs "
    "from a later contact that a scenario lists (`contact_moves_stop`, the first of those "
    "two readings), which gives the day of the first notice in the three scenarios of that "
    "install and the day of the second in `q055-install`, and they state no stop day of "
    "their own. Each notice's hour, about an hour before the minute at which the simulator "
    "sends it, is a named disagreement "
    '(`findings/sim/README.md`, "What the fifteenth to twentieth day added"). '
    "No email reached the test users whose days are read here: they are "
    "trial users without an account, on the web [observed: EV-0047, EV-0233] and on Android "
    "[observed: EV-0150, EV-0243]. The one account with an email address, made on the web on "
    "2026-12-13, did one lesson and then stayed away. Its inbox held a reminder mail for the "
    "first, second and fifth evening after the lesson, a weekly mail and no reminder for the "
    "sixth, a Saturday in the account's zone (EST), and a stop mail for the seventh "
    "[observed: EV-0296, EV-0312, EV-0313]; the "
    "third and fourth evening were not seen [observed: EV-0313], and no message beyond those "
    "was held five days after the stop mail, by which time the mailbox's domain had left the "
    "mail service's list, so that does not show that nothing was sent [observed: EV-0356]. "
    "The email rules were written from that week (Q-086), and it tests none of them: they fit "
    "its days with the account's own delay of 23 hours, and at the rule set's 23.5 hours the "
    "rule's hour lies 30 to 90 minutes after each of its reminder mails and its stop mail "
    "[simulated; rule inferred from EV-0295, EV-0296, EV-0312]. "
    "Published: Duolingo's retention lead says in 2025 that the practice reminders are turned "
    "off at seven days, and describes a weekly progress email in the first weeks, campaigns "
    "tied to the seasons of the year, and prompts to a user's friends to bring them back "
    "[published: EV-0050]. One writer's log of 2024 has a stop email on day 8, reminder "
    "emails again three days later, and a second stop email on day 18 [published: EV-0053]. "
    "The stop and the weekly email have rules; the campaigns and the prompts to friends have "
    "none (N-YEAR-IN-REVIEW, N-FRIEND-WINBACK-PROMPT).",
    "- **The sign-up.** On its first day the model gives an Android scenario the primer and "
    "Android's own dialog, and in some scenarios the streak-alarm promotion or the re-ask at "
    "a lesson's end. The ask catalog holds six more asks that the two walks of the Android "
    "sign-up met, each in at least one walk, and none has a rule: A-ANDROID-DAILY-GOAL, "
    "A-ANDROID-ONBOARDING-WIDGET, A-ANDROID-FIRST-LESSON-NOTIF-ASK, A-ANDROID-STREAK-GOAL, "
    "A-ANDROID-SESSION-END-WIDGET and A-ANDROID-CREATE-PROFILE [observed: EV-0112, EV-0116]. "
    "Their moments and their order are in `findings/catalog/asks.yaml`.",
    "",
    "### iOS",
    "",
    "Everything about iOS comes from public sources; no code was read and no device was used "
    "(`findings/ios/README.md`). The pushes in the iOS column come from rules that name no "
    "platform. That an iOS user gets them on the same days is the model's assumption: no "
    "public source read gives when an iOS reminder arrives (Q-061).",
    "",
    "- **Beyond the first day, from Duolingo's own posts.** The Reminders screen in a "
    "walkthrough of December 2024, whose screenshots are iOS by their look (our reading), "
    "lists, for one account, a practice reminder with smart scheduling and a reminder time, "
    "Streak Freeze Used, Streak Saver, Early Bird Reward, Night Owl Reward and a weekly "
    "progress email [published: EV-0022, EV-0171]. The two "
    "rewards have no rule (N-EARLY-BIRD-REWARD, N-NIGHT-OWL-REWARD). The home-screen widget, "
    "on iOS since July 2022, shows the streak and whether the day's lesson is done, with a "
    'Duo who looks "more and more desperate as it nears midnight" [published: EV-0010].',
    "- **From one witness and the press.** One first-hand report of 2025-12-30 (UTC) and two "
    "press reports of January 2026, which cite users' posts, say that the app used a Live "
    "Activity to show an ad, by the press an offer for its paid subscription; one outlet "
    "says it could not replicate the ad and the other that the ad could no longer be "
    "reproduced, and neither carries a statement by Duolingo [published: EV-0163, "
    "EV-0165, EV-0166, EV-0194]. What the Live Activity shows otherwise, no source read says. "
    "It is in the catalog as a reported use, with no rule (N-IOS-LIVE-ACTIVITY-OFFER).",
    "- **Campaigns.** Duolingo's blog has an image of its Super Bowl push of February 2024 on "
    "an iPhone [published: EV-0187], and a talk by two of its engineers names themed sends "
    "to real users that tested the system before it, for Halloween, the year in review and "
    "a New Year comeback [published: EV-0188].",
    '- **Not known.** What an iOS user is shown after "Don\'t Allow", and whether the app '
    "asks again (Q-060). For a return and for the time after the first week no source read "
    "says anything about iOS in particular: the retention lead's statements above name no "
    "platform [published: EV-0050].",
    "",
    "### Web",
    "",
    "The web column rests on the site's scripts and on six passes over the site; the sixth, "
    "on 2026-12-13, is the one that finished a lesson and made an account "
    "(`findings/web/README.md`). Its scenario follows the walk of 2026-11-30, in "
    "which the visitor declined the notification primer [observed: EV-0040], and adds four "
    "evenings of lessons, where the passes finished one lesson in all. So it is asked on its "
    "first day and gets nothing after.",
    "",
    "- **A browser that allows notifications.** In two walks of 2026-12-09 the permission was "
    "granted through Chrome's debugging interface, and in one of 2026-12-13 through Chrome's "
    "own dialog, whose Allow was pressed by the tool through Chrome's interface port "
    "[observed: EV-0234, EV-0241, EV-0279]. That this press answered the request is "
    "inferred, and a person at the Mac cannot be excluded [inferred from EV-0279]. Each "
    "time the page subscribed to push, in the first walk only on the reload after the "
    "grant, and sent `POST /api/1/me/register_device`, which was "
    "answered with 200 [observed: EV-0234, EV-0241, EV-0279], and later full loads "
    "subscribed and registered again with no click [observed: EV-0242, EV-0279]. The service "
    'worker shows a push with the payload\'s title, body and icon, or else "Duolingo" and a '
    "practice line [confirmed: EV-0034]. In a first read, on 2026-12-13, the browsers of "
    "two trial users for whom our walks record no finished lesson received no web push in "
    "11 min 29 s and 10 min 29 s online, about four days after they subscribed, which does "
    "not show what was sent [observed: EV-0277]. On 2026-12-14, in browsers kept online, two "
    "were received, both of type `practice`: one by one of those trial users, in two "
    "deliveries 30 minutes apart [observed: EV-0289, EV-0290], and one by the account made "
    "on 2026-12-13, whose payload names a send time 23 hours after its one lesson's end, in "
    "whole seconds on two clocks [observed: EV-0295]. On 2026-12-26, the thirteenth day "
    "after that lesson and six days after the account's stop mail, its browser received one "
    "push of the type `reactivation`, whose payload names a send time 12 days 23 hours and "
    "one second after the lesson's end and a day offset of 13 [observed: EV-0368, EV-0312]; "
    "and on 2026-12-29 the worker of one trial user's browser reported a campaign push of "
    "the type `notify_promo` [observed: EV-0370]; and on 2026-12-30 the worker of each "
    "trial user's browser reported a push of the type `continuous_resurrection` with a day "
    "offset of 21 [observed: EV-0382]. Which other "
    "notification types are sent over Web Push is not known "
    "(Q-084). No scenario is a web user with the permission: the reminder rules name no "
    "platform, so such a scenario would be given the phone's pushes, and two pushes to one "
    "account give the rules no platform yet; the account's two are held against the push "
    "rules as data (`findings/sim/observed/web-account-mails.yaml`), and the six that the "
    "two trial users' browsers are on record with are listed beside the rules "
    "(`findings/sim/observed/web-trial-pushes.yaml`). The browser's own "
    "dialog has a rule that no scenario exercises (A-WEB-OS-NOTIF-PERMISSION).",
    "- **After the first lesson.** In the one walk that finished a lesson, on 2026-12-13, "
    "seven tracked end screens followed it (`num_end_screens` 7, shown as eight views). "
    "Among them were a streak screen that named the reset on the streak's first day, a "
    "streak goal to commit to, and an offer to create a profile whose email form had no "
    "checkbox by a read of the page [observed: EV-0280]. No second notification ask came, "
    "with the permission already granted at the primer [observed: EV-0280]. The two asks "
    "have no rule (A-WEB-STREAK-GOAL, A-WEB-CREATE-PROFILE).",
    "- **The home message.** In the site's code a home message named "
    "`turningNotificationsOn` is a candidate while the permission is `default` [confirmed: "
    "EV-0036]. On three loads by one trial user, nine days after it had declined the primer, "
    "the page named that message as a candidate and the server's reply was empty, so nothing "
    "was shown [observed: EV-0233]. It has no rule (A-WEB-HOME-TURN-ON-NOTIFICATIONS).",
    "- **The streak nudge and email.** The scripts hold six text ids of a streak nudge, "
    "`se_streak_nudge_title_1` to `3` and `se_streak_nudge_body_1` to `3` [confirmed: "
    "EV-0038]; that it shows at a session's end is our reading of the prefix `se_` [inferred "
    "from EV-0038]. It was not among the seven tracked end screens of the one lesson "
    "finished, the first lesson of a new user [observed: EV-0280], and it has no rule "
    "(N-WEB-STREAK-NUDGE). The settings page's code lists six general email switches and a "
    "practice reminder by email with a reminder time [confirmed: EV-0049], and for the one "
    "account made, on 2026-12-13, one read of that page showed all seven on [observed: "
    "EV-0282]. The model's email "
    "rules need a profile with email on, and the web scenario has none: the trial user of "
    "the walk it follows had no email address [observed: EV-0047]. The account of 2026-12-13 "
    "received two mails whose Date headers fall within 16 seconds of its sign-up's answer "
    "[observed: EV-0281], and on 2026-12-14 its first reminder mail, dated two seconds after "
    "the send time its first web push names, 23 hours after its one lesson's end, and not at "
    "its reminder time of 17:00 [observed: EV-0295, EV-0296]. The email rules take that "
    "week's mails since 2026-12-25 (Q-086; `findings/sim/observed/web-account-mails.yaml`): "
    "the reminder mail on the push reminder's delay, none on the weekly mail's Saturday, the "
    "stop mail on the seventh day [inferred from EV-0312]. The three subscribed browsers were "
    "watched from 23:05 EST on 2026-12-24 to 22:14 EST on 2026-12-25, 23 hours 9 minutes, "
    "much of the night and morning in sleep or dark wake, on the eleventh and twelfth day "
    "after the account's lesson and 25 and 16 days after the two trial users were made "
    "[observed: EV-0287]: none logged a push, with the Mac awake at one trial user's expected "
    "second and through the account's evening [observed: EV-0355]. That does not show that "
    "nothing was sent: the server may no longer hold the subscriptions, and a push with a "
    "short lifetime sent while the Mac slept would have expired unseen [inferred from "
    "EV-0355]. Later, on 2026-12-30, one push whose send field fell into a sleep of the Mac "
    "was received an hour and two seconds after that field, with a retry count of 2 "
    "[observed: EV-0382]. The watch went on, and the account's browser logged the one push of "
    "2026-12-26 named above; it logged nothing at that second on the evenings of 12-25, "
    "12-27 and 12-28, with the Mac in a full wake [observed: EV-0368, EV-0369]. That the "
    "server still held that subscription on 12-26 is our reading of the delivery [inferred "
    "from EV-0368].",
)


@dataclass(frozen=True)
class Firing:
    """One rule firing in one lifecycle state, across all scenarios."""

    state: str
    emits: str
    rule: str
    confidence: str
    evidence: tuple[str, ...]
    inactive_days: tuple[int, ...]  # 0 means the day ended active
    scenarios: tuple[str, ...]
    surface: str = ""
    decided_by: str = ""
    platforms: tuple[str, ...] = ()  # of the scenarios in which it fired

    @property
    def when(self) -> str:
        if self.state == "new":
            return "on the first day"
        away = [d for d in self.inactive_days if d > 0]
        parts = []
        if 0 in self.inactive_days:
            parts.append("on a day the user practices")
        if away:
            parts.append(f"on inactive day{'s' if len(away) > 1 else ''} {day_ranges(away)}")
        return " and ".join(parts)


def _reached_the_user(event: Event) -> bool:
    """Whether the event is something the user was sent or asked, and got.

    A push that never reached the phone in its scenario is left out, and so is a silent re-post
    that found no notification to post again: the user got nothing.
    """
    if event.kind == "user":
        return False
    delivery = event.delivery
    return delivery is None or (delivery.arrived is not None and delivery.posts != 0)


def firings(runs: Iterable[tuple[Scenario, Sequence[Event]]]) -> list[Firing]:
    """File every sent or asked event that reached the user under the end-of-day state of its
    day."""
    days: dict[tuple[str, str], set[int]] = defaultdict(set)
    seen_in: dict[tuple[str, str], set[str]] = defaultdict(set)
    seen_on: dict[tuple[str, str], set[str]] = defaultdict(set)
    first: dict[tuple[str, str], Event] = {}
    for scenario, events in runs:
        for event in events:
            if not _reached_the_user(event):
                continue
            state, inactive, _ = day_state(scenario, event.day)
            key = (state, event.rule)
            days[key].add(inactive)
            seen_in[key].add(scenario.id)
            seen_on[key].add(scenario.platform)
            first.setdefault(key, event)
    order = list(STATES)
    return [
        Firing(
            state=state,
            emits=first[(state, rule)].emits,
            rule=rule,
            confidence=first[(state, rule)].confidence,
            evidence=first[(state, rule)].evidence,
            inactive_days=tuple(sorted(days[(state, rule)])),
            scenarios=tuple(sorted(seen_in[(state, rule)])),
            surface=first[(state, rule)].surface,
            decided_by=first[(state, rule)].decided_by,
            platforms=tuple(sorted(seen_on[(state, rule)])),
        )
        # Within a state: by how long the user has been away, then by time of day.
        for state, rule in sorted(
            first,
            key=lambda key: (order.index(key[0]), min(days[key]), first[key].at.time(), key[1]),
        )
    ]


def mermaid(found: Sequence[Firing]) -> str:
    lines = ["stateDiagram-v2"]
    lines += [
        f'    state "{label}: {meaning}" as {state}'
        for state, (label, meaning, _) in STATES.items()
    ]
    # The number links a transition to its row in the table of transitions.
    lines += [
        f"    {source} --> {target}: {label} (T{number})"
        for number, (source, target, label) in enumerate(TRANSITIONS, start=1)
    ]
    for state in STATES:
        here = [f for f in found if f.state == state]
        if here:
            lines.append(f"    note right of {state}: {_note(here)}")
    return "\n".join(lines) + "\n"


def _note(here: Sequence[Firing], per_line: int = 3) -> str:
    """What fires in a state as one line of the diagram. Ids that fire on the same days share a
    group, and Mermaid breaks the text at each <br/>, so the source stays one line per state."""
    groups: dict[str, list[str]] = defaultdict(list)
    for firing in _one_per_id(here):
        groups[firing.when].append(firing.emits)
    return "<br/>".join(
        ",<br/>".join(", ".join(ids[i : i + per_line]) for i in range(0, len(ids), per_line))
        + f" {when}"
        for when, ids in groups.items()
    )


def _one_per_id(here: Sequence[Firing]) -> list[Firing]:
    """Rules that emit the same id in one state share a note line, over the days of all of them."""
    merged: dict[str, Firing] = {}
    for firing in here:
        seen = merged.get(firing.emits)
        if seen is not None:
            days = tuple(sorted({*seen.inactive_days, *firing.inactive_days}))
            firing = replace(seen, inactive_days=days)
        merged[firing.emits] = firing
    return list(merged.values())


PLATFORMS = {"android": "Android", "ios": "iOS", "web": "Web"}
# The order in which a cell of the platform table lists the surfaces: asks first.
SURFACES = ("in_app", "os_dialog", "push", "local", "app_icon", "widget", "email")


def platform_cells(runs: Sequence[tuple[Scenario, Sequence[Event]]]) -> dict[str, dict[str, str]]:
    """For each state and platform, what that platform's scenarios are sent or asked, by surface.

    "no scenario" says that no scenario of the platform reaches the state, so the model is silent
    there. "no rule fires" says that one does, and gets nothing from the rules.
    """
    reached: dict[str, set[str]] = defaultdict(set)
    for scenario, _ in runs:
        for day in range(scenario.days):
            reached[scenario.platform].add(day_state(scenario, day)[0])
    met: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for firing in firings(runs):
        for platform in firing.platforms:
            ids = met[(firing.state, platform)][firing.surface]
            if firing.emits not in ids:
                ids.append(firing.emits)
    cells: dict[str, dict[str, str]] = {}
    for state in STATES:
        cells[state] = {}
        for platform in PLATFORMS:
            by_surface = met.get((state, platform))
            if by_surface:
                cells[state][platform] = _by_surface(by_surface)
            else:
                gap = "no rule fires" if state in reached[platform] else "no scenario"
                cells[state][platform] = gap
    return cells


def _by_surface(met: Mapping[str, Sequence[str]]) -> str:
    """One cell: the ids by surface, the asks first."""
    return "; ".join(
        f"{surface}: {', '.join(met[surface])}" for surface in SURFACES if surface in met
    )


@dataclass(frozen=True)
class Crossing:
    """One transition as the scenarios make it: which make it, and what fires on that day."""

    scenarios: tuple[str, ...]
    by_surface: Mapping[str, tuple[str, ...]]  # the ids in the order in which they first fire

    @property
    def cell(self) -> str:
        return _by_surface(self.by_surface) or "no rule fires"


def crossings(
    runs: Iterable[tuple[Scenario, Sequence[Event]]],
) -> dict[tuple[str, str], Crossing]:
    """What reaches the user on each day on which a scenario changes state, by transition.

    The key is the state of the day before and the state of the day; a scenario's first day is
    the transition from the start, ``[*]``. Events are counted as in ``firings``.
    """
    who: dict[tuple[str, str], set[str]] = defaultdict(set)
    met: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for scenario, events in runs:
        states = [day_state(scenario, day)[0] for day in range(scenario.days)]
        changed = {
            day: ("[*]" if day == 0 else states[day - 1], state)
            for day, state in enumerate(states)
            if day == 0 or states[day - 1] != state
        }
        for key in changed.values():
            who[key].add(scenario.id)
        for event in events:
            made = changed.get(event.day)
            if made is None or not _reached_the_user(event):
                continue
            ids = met[made][event.surface]
            if event.emits not in ids:
                ids.append(event.emits)
    return {
        key: Crossing(
            scenarios=tuple(sorted(who[key])),
            by_surface={surface: tuple(ids) for surface, ids in met.get(key, {}).items()},
        )
        for key in who
    }


@dataclass(frozen=True)
class Unplaced:
    """A catalog entry that no table of the model holds."""

    entry: CatalogEntry
    rules: tuple[str, ...]  # the rules that emit it; none of them fired in a scenario


def unplaced(
    entries: Iterable[CatalogEntry], ruleset: RuleSet, found: Sequence[Firing]
) -> list[Unplaced]:
    """The catalog entries that no scenario was sent or asked, each with the rules it has."""
    placed = {firing.emits for firing in found}
    return [
        Unplaced(entry, tuple(rule.id for rule in ruleset.rules if rule.emits == entry.id))
        for entry in entries
        if entry.id not in placed
    ]


def unexercised(ruleset: RuleSet, runs: Iterable[tuple[Scenario, Sequence[Event]]]) -> list[Rule]:
    """The rules that fire in no scenario, in the order of the rules file."""
    fired = {event.rule for _, events in runs for event in events if event.kind != "user"}
    return [rule for rule in ruleset.rules if rule.id not in fired]


def _asks_of_profile(rule: Rule) -> str:
    """The profile values a rule's condition names, as text."""

    def show(value: object) -> str:
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, Mapping):
            return " ".join(f"{bound} {limit}" for bound, limit in value.items())
        return str(value)

    asked = rule.when.get("profile") or {}
    return ", ".join(f"{key}: {show(value)}" for key, value in asked.items()) or "none"


def _in_matrix(rule: Rule, matrix: Matrix) -> bool:
    """Whether the matrix can meet the rule: its platform, and every profile value it asks for."""
    dimensions = {dimension.key for dimension in matrix.dimensions}
    on_platform = not rule.platforms or matrix.platform in rule.platforms
    return on_platform and set(rule.when.get("profile") or {}) <= dimensions


BY_PLATFORM = (
    "## By platform",
    "",
    "What the scenarios of each platform are sent or asked in each state, by surface "
    '(simulated). "no scenario" means that no scenario of that platform reaches the state, so '
    'the cell says nothing about the product. "no rule fires" means that one reaches it and '
    "gets nothing from the rules. What each column rests on:",
    "",
    "- **Android:** the app's code, two test installs and the real sends to one of them "
    "(`findings/android/README.md`). Most scenarios are Android users, so this column is the "
    "widest.",
    "- **iOS:** public sources only, with no code read and no device "
    "(`findings/ios/README.md`). Its one scenario is a new user's first nine days, two of "
    "them without a lesson, so the later states have no scenario. The pushes in its column "
    "come from rules that name no platform.",
    "- **Web:** the site's scripts and five passes over the site, none with an account "
    "(`findings/web/README.md`). Its one scenario follows the logged-out walk of the sign-up "
    "in which the visitor declined the notification primer, so it gets the asks and no push. "
    "Which pushes Duolingo sends to a browser that allowed them is not known.",
    "",
    'What the findings hold for a cell that reads "no rule fires" or "no scenario" is in '
    '"What the model leaves out", by platform.',
    "",
)


def render_lifecycle(paths: RepoPaths) -> str:
    """The whole of ``findings/flows/lifecycle.md``."""
    runs = list(files.simulate_all(paths))
    found = firings(runs)
    names = files.catalog_names(paths)
    out = [
        "# Lifecycle flow model (D3)",
        "",
        "Question: Q-070. Generated by `uv run nrea sim lifecycle --write` from "
        "`findings/sim/rules.yaml` and the scenarios in `findings/sim/scenarios/`. "
        "Do not edit it by hand.",
        "",
        "It shows where in a user's lifecycle each reconstructed rule fires. Every scenario is "
        "replayed, and each event is filed under the state of the day it falls on. A rule that "
        "no scenario exercises is not in the tables of states and transitions; those rules, "
        "and the catalog entries that have no place in them, are listed in a section of their "
        "own. What the rules cover so far, and what they leave out, is in "
        "`findings/sim/README.md`.",
        "",
        "**How to read it.** Everything here is simulated, and a simulated event is never "
        "evidence.",
        "",
        '- **The days are the scenarios\' days.** "On inactive days 1-3" says where the named '
        "scenarios place a rule's events. The freezes a scenario holds, its settings and arms, "
        "and the hours its phone is off shape that. No day range here was published by "
        "Duolingo or seen on a device as a range, whatever the rule's label.",
        "- **Three stop days.** The rule set stops the practice reminders seven days after "
        "the last lesson, the published number, and sends the stop notice that day. Where a "
        "scenario lists a later contact of the app with the server, the seven days run from "
        "that contact (`contact_moves_stop`: inferred, the first of at least two readings of "
        "one install, which give the same sends in these scenarios). The scenarios of "
        "our own install list one on their first day, so their notice falls on the eighth "
        "day without a lesson: that install's first notice was first sent on that day, after "
        "a practice push for each of the seven days before [observed: EV-0127, EV-0134, "
        "EV-0243, EV-0259]. `q055-install` lists a second contact, at one open without a "
        "lesson on its thirteenth day, and has practice pushes again on days 14 to 19 and a "
        "second notice on day 20, the day on which the install's second notice was first "
        "sent [observed: EV-0321, EV-0322]. Of those "
        "scenarios only the phone of `q055-install` comes back online after those days, so "
        "only its events of those days reach a phone. So the tables hold a "
        "stop notice on inactive days 7, 8 and 20, and practice reminders on days 1 to 7 and "
        "14 to 19: the notices of days 8 and 20, the three practice pushes of day 7 and "
        "those of days 14 to 19 are that scenario's. Days 14 to 19 are in the tables only "
        "through that switch, which is inferred, whatever label the rule in their row "
        "carries. One of its three a day on days 14 to 19 "
        "is the rule's and not the install's: R-CHURN-PREVENTION-SECOND fires there, and the "
        "install received one flagged push for each of those days and no second one "
        "[observed: EV-0309, EV-0321], which `findings/sim/observed/q055-install.yaml` lists "
        "as not seen. "
        "The clock-run scenarios of the same install send those of days 2 to 8 too, but "
        "with no network they never reach the phone, and the tables list only what did.",
        "- **The label and the evidence ids are the rule's.** They say what the rule's trigger "
        "rests on, and the rule's own reasoning in `findings/sim/rules.yaml` gives its limits. "
        "`confirmed` means the condition was read in the app's code, not that the rule was "
        "seen to fire: several rules here need an experiment arm or a flag that neither of "
        "our two installs had. `published` means a public source describes the notification, "
        "not its day.",
        "- **An event is filed under the state its day ended in.** So a check that runs after "
        "midnight, on a day the user later practices, appears under `current`.",
        "- **A push that waited** for a phone that was off is filed under the day it was sent. "
        "One that never reached the phone in its scenario is left out, and so is a silent "
        "re-post that arrived after the phone had been off and posted nothing.",
        "- **Surface, decider and platform.** The surface is where the user meets the event: "
        "`push` for a notification the server sends, `local` for one the phone posts itself, "
        '`app_icon`, `in_app`, `os_dialog` and `email`. "Decided by" is the rule\'s: the '
        "server, the client, or unknown. The platform column lists the platforms of the "
        "scenarios in which the rule fired, not every platform it may hold on: a rule without "
        "a platform of its own fires for whichever scenario meets its conditions, and no "
        "scenario here is a web user who allowed notifications.",
        "",
        "## States",
        "",
        "The names of the states are those of Duolingo's growth model [published: EV-0019]. "
        "The day boundaries are our choice between two accounts by Duolingo that differ by a "
        'day. The blog post keeps a user at risk WAU "for their first 7 days of inactivity", '
        'says one at risk MAU "can remain for up to 22 days", and has a user dormant once '
        '"inactive for at least 30 days" (EV-0019, EV-0263). The account of a former chief '
        'product officer has a user at risk WAU when "inactive today, but active in at least '
        'one of the prior 6 days", at risk MAU when "inactive in the past seven days, but '
        'active in at least one of the prior 23 days", and dormant when "inactive in the '
        'past 31 days or longer" (EV-0013, EV-0270). The model pairs the two. It takes the '
        f"inactive states as the second account defines them: days 1 to {AT_RISK_WAU_DAYS} "
        f"for at-risk WAU and days {AT_RISK_WAU_DAYS + 1} to {AT_RISK_MAU_DAYS} for at-risk "
        "MAU, where both accounts end at-risk MAU on the same day, and dormant from day "
        f"{AT_RISK_MAU_DAYS + 1}. It takes the returning states from the post: current when "
        "active in the past week, reactivated when active in the past month but not in the "
        "past week, resurrected when last active more than 30 days ago (EV-0019), which the "
        f"model reads as a lesson up to {CURRENT_WITHIN_DAYS} days after the last one, "
        f"{CURRENT_WITHIN_DAYS + 1} to {RESURRECTED_AFTER_DAYS} days after it, and "
        f"{RESURRECTED_AFTER_DAYS + 1} or more. There are two reasons for the pairing. The "
        "post's own formulas give a user who comes back the state that follows from the "
        "state of the day before: current after at-risk WAU, reactivated after at-risk MAU, "
        "resurrected after dormant (EV-0263), and only with this pairing is every return in "
        "the model one of those three moves. And the second account's own sum, "
        '"At-risk WAU + DAU = WAU" (EV-0270), gives six days of at-risk WAU for a week of '
        "seven that counts today. Neither account, taken whole, fits the formulas, by our "
        "working from their words. By the post's a lesson on day 8 comes from at-risk WAU and "
        "is reactivated, which is how this model stood until 2026-12-13. By the second "
        'account\'s a lesson on day 7 has no other active day "in the prior 6 days", so it is '
        "not current; that account has every user in one bucket on any day, so the lesson is "
        "reactivated, straight from at-risk WAU, and a lesson on day 30 is resurrected, "
        "straight from at-risk MAU. The post does not say whether its past week counts today "
        "(EV-0263); if it does, its own definitions too make a lesson on day 7 reactivated. "
        "What the pairing costs: the post's seven days of at-risk WAU and its 22 of at-risk "
        f"MAU ({AT_RISK_WAU_DAYS} and {AT_RISK_MAU_DAYS - AT_RISK_WAU_DAYS} here); the second "
        "account's buckets for a lesson exactly 7 or 30 days after the last one (reactivated "
        "and resurrected there, current and reactivated here); and that account's 31 days "
        "for dormant, where its own sums give day 30. Which day Duolingo's own data uses is "
        "not known. A day counts as active here when it has a lesson, which is also our "
        "choice [inferred from EV-0013, EV-0019, EV-0263, EV-0270]. The last column maps the "
        "states to the stage names of "
        "`docs/00-mission.md`, and is ours.",
        "",
        "| State | Meaning | Stage |",
        "|---|---|---|",
    ]
    out += [f"| {state} | {meaning} | {stage} |" for state, (_, meaning, stage) in STATES.items()]
    out += [
        "",
        "## Diagram",
        "",
        "A transition's label is what the user does. The transitions are derived from the "
        "state definitions above, with the same day boundaries [inferred from EV-0013, "
        "EV-0019, EV-0263, EV-0270]. A day number in a label counts the days since the last "
        "practice. "
        "A state is the state at a day's end. A user who practices on day "
        f"{CURRENT_WITHIN_DAYS} was at risk WAU the day before and is current; one who "
        f"practices on day {CURRENT_WITHIN_DAYS + 1} has had a day as at-risk MAU and is "
        f"reactivated; a lesson on day {RESURRECTED_AFTER_DAYS} still makes the user "
        "reactivated, and one a day later, after a first dormant day, makes them resurrected. "
        "So no lesson moves a user from at-risk WAU straight to reactivated, as none does in "
        "Duolingo's formulas [published: EV-0263, the same page as EV-0019, read on two "
        "dates]. The second account's definitions do give that move, for a lesson on day 7, "
        "and it names no transitions (EV-0270). The notes list where the scenarios place "
        "each event. The "
        "number on a "
        'transition is its row in the table "At each transition", which holds what fires on '
        "the day of the transition: a list of ids does not fit on an arrow.",
        "",
        "```mermaid",
        mermaid(found).rstrip("\n"),
        "```",
        "",
        "## What fires in each state",
        "",
        "| State | Event | Surface | Decided by | Platforms of the scenarios "
        "| Where the scenarios place it (simulated) | The rule's label "
        "| Evidence | Rule | Scenarios |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for state in STATES:
        here = [f for f in found if f.state == state]
        if not here:
            out.append(f"| {state} | no rule of the simulator fires here | | | | | | | | |")
        for f in here:
            name = f"{f.emits} {names[f.emits]}" if f.emits in names else f.emits
            out.append(
                f"| {state} | {name} | {f.surface} | {f.decided_by} | {', '.join(f.platforms)} "
                f"| {f.when} | {f.confidence} | {', '.join(f.evidence)} "
                f"| {f.rule} | {', '.join(f.scenarios)} |"
            )
    out += [
        "",
        "Three things these rows do not show, and the table of transitions below shares them. "
        "The weekly progress email's day counts (R-EMAIL-WEEKLY-PROGRESS) are the days on which "
        "the scenarios that reach the state have a Saturday: the rule reads the weekday, not a "
        "count of inactive days, so other scenarios would list other days [inferred from "
        "EV-0312]. The email rows name Android because only Android scenarios carry an account "
        "with email on (`active`, `lapsed`, `resurrected`, `returning`); the mails the email "
        "rules were written from were read in one web account's inbox [observed: EV-0312], and "
        "no scenario of that account exists (`findings/sim/observed/web-account-mails.yaml` "
        "says why). R-CHURN-PREVENTION-SECOND, the second flagged push, is printed for inactive "
        "days 14 to 19 of `q055-install`, six days for each of which the one install received "
        "one flagged push and no second one [observed: EV-0309, EV-0321]: "
        "`findings/sim/observed/q055-install.yaml` lists the six as not seen, and of the rule's "
        "days only 4 to 7 brought a second one [observed: EV-0134, EV-0243].",
        "",
        *_at_each_transition(runs),
    ]
    out += ["", *BY_PLATFORM]
    out += [f"| State | {' | '.join(PLATFORMS.values())} |", "|---|---|---|---|"]
    cells = platform_cells(runs)
    out += [
        f"| {state} | {' | '.join(cells[state][platform] for platform in PLATFORMS)} |"
        for state in STATES
    ]
    out += ["", *_not_placed(paths, runs, found, names)]
    out += ["", *LEFT_OUT]
    return "\n".join(out) + "\n"


def _at_each_transition(runs: Sequence[tuple[Scenario, Sequence[Event]]]) -> list[str]:
    """The table of transitions: which scenarios make each, and what fires on that day."""
    made = crossings(runs)
    everyone = {scenario.id for scenario, _ in runs}
    out = [
        "## At each transition",
        "",
        "The diagram labels a transition with what the user does, and with a number. This table "
        "gives, for each number, what the scenarios that make the transition are sent or asked "
        "on the day they make it (simulated): the first day in the new state, with the events "
        "filed as above. The ids are those of the catalogs: `N-` in "
        "`findings/catalog/notifications.yaml` (D1), `A-` in `findings/catalog/asks.yaml` (D2). "
        'A cell lists what any of the named scenarios gets, not what each gets. "no scenario '
        'makes it" means that the scenarios do not take this path, so the row says nothing '
        'about the product. "no rule fires" means that one takes it and gets nothing from the '
        "rules that day.",
        "",
        "| # | From | To | What the user does | Scenarios that make it "
        "| What fires that day, by surface (simulated) |",
        "|---|---|---|---|---|---|",
    ]
    for number, (source, target, label) in enumerate(TRANSITIONS, start=1):
        crossing = made.get((source, target))
        if crossing is None:
            who, cell = "none", "no scenario makes it"
        else:
            cell = crossing.cell
            who = (
                f"all {len(everyone)}"
                if set(crossing.scenarios) == everyone
                else ", ".join(crossing.scenarios)
            )
        start = "(start)" if source == "[*]" else source
        out.append(f"| T{number} | {start} | {target} | {label} | {who} | {cell} |")
    return out


def _not_placed(
    paths: RepoPaths,
    runs: Sequence[tuple[Scenario, Sequence[Event]]],
    found: Sequence[Firing],
    names: Mapping[str, str],
) -> list[str]:
    """What the tables do not hold: catalog entries without a place, and rules that never fire."""
    entries = files.catalog_entries(paths)
    ruleset = files.load_ruleset(paths)
    matrix = files.load_matrix(paths)
    missing = unplaced(entries, ruleset, found)
    in_d1 = [entry for entry in entries if entry.catalog == "D1"]
    in_d2 = [entry for entry in entries if entry.catalog == "D2"]
    absent = {u.entry.id for u in missing}
    out = [
        "## What the catalogs hold that the model does not place",
        "",
        f"The notification catalog (D1) has {len(in_d1)} entries and the ask catalog (D2) has "
        f"{len(in_d2)}. The tables above place "
        f"{sum(entry.id not in absent for entry in in_d1)} and "
        f"{sum(entry.id not in absent for entry in in_d2)} of them. The other {len(missing)} "
        'are listed here, so that every entry is either placed or named. "no rule" means that '
        "the simulator has no rule for the entry. A rule id means that the rule exists and "
        "fires in no scenario. Neither says that the product does not send or show the entry. "
        "The stages are the catalog's own, where an entry gives them, and the label is the "
        "catalog's label for the entry as a whole. For an Android push kind, that label covers "
        "what the code holds (the kind, its handler, its channel, its strings); that the server "
        "sends the kind is our reading, and no install of ours received 60 of the build's 65 "
        "kinds [inferred from EV-0348, EV-0350, EV-0352, EV-0372, EV-0378].",
        "",
        "| Entry | Catalog | Surfaces or platform | The catalog's stages | The catalog's label "
        "| Rules |",
        "|---|---|---|---|---|---|",
    ]
    for u in missing:
        entry = u.entry
        name = f"{entry.id} {entry.name}" if entry.name else entry.id
        out.append(
            f"| {name} | {entry.catalog} | {', '.join(entry.where)} "
            f"| {', '.join(entry.stages) or 'not given'} | {entry.confidence} "
            f"| {', '.join(u.rules) or 'no rule'} |"
        )
    silent = unexercised(ruleset, runs)
    out += [
        "",
        "### Rules that no scenario exercises",
        "",
        f"{len(silent)} of the {len(ruleset.rules)} rules fire in no scenario. Most need an "
        "experiment arm or a flag that no scenario has; a rule can also stay silent in a "
        "scenario that has its profile values, when its other conditions or its timing are not "
        'met. "In the matrix" says whether the matrix of combinations '
        "(`findings/longitudinal/matrix.md`) is of the rule's platform and has every profile "
        "value the rule asks for among its dimensions.",
        "",
        "| Rule | Event | Surface | Decided by | Platform | The rule's label | Evidence "
        "| Profile values the rule asks for | In the matrix |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for rule in silent:
        name = f"{rule.emits} {names[rule.emits]}" if rule.emits in names else rule.emits
        out.append(
            f"| {rule.id} | {name} | {rule.surface} | {rule.decided_by} "
            f"| {', '.join(rule.platforms) or 'any'} | {rule.confidence} "
            f"| {', '.join(rule.evidence)} | {_asks_of_profile(rule)} "
            f"| {'yes' if _in_matrix(rule, matrix) else 'no'} |"
        )
    return out
