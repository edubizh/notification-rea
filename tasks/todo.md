# Current slice

(no slice in progress)

Next: `/kickoff Q-084` (slice 2 of 2), **on 2026-12-19 at the latest**: the test inbox keeps a mail for 7
days only. First `scripts/inbox.py pull`, which touches no screen. Then the three browser profiles, each
started with the network held first so that Chrome's log records again, as in `docs/03-environment.md`,
"Web push and the test inbox". Nothing may take Eli's screen: say in the first line to him that a stored
push may show as an ordinary macOS notification from Chrome.

On the device, plugged in and once the disk has room for a snapshot (892 MiB free at 22:52 on 2026-12-13,
where a snapshot costs 2.3 GiB): the online block (Q-005, Q-040's second slice, Q-041), and Q-083, one
short reconnect of the yes install.

## Review of the last slice (forty-third session, 2026-12-13, from 21:57; Q-084, slice 1 of 2)

- **Asked for:** `/kickoff Q-084`.
- **Result:** the first read of web pushes found nothing waiting for two trial users who never finished a
  lesson, which does not show what was sent. The instruments for a real read exist and were rehearsed.
  Chrome's own permission dialog was read for the first time. A test account with a verified address, one
  finished lesson, a push subscription and an inbox is in place.
- **Steps:**
  - [x] 1. Facts from the vendors' own pages (four Opus agents; `workspace/osint/q084/`): Chrome drops a
        push that arrives without the permission and deletes the subscription; its own log keeps the
        decrypted payload and no send time; the sender decides a push's lifetime, and 0 means now or
        never; mail.tm keeps a mail 7 days. A map of what the findings said (`workspace/web/q084/known.md`).
  - [x] 2. The two subscribed profiles read from their files with Chrome closed; the expectation written
        into `workspace/web/q084/watch.log` at 22:15, before either went online.
  - [x] 3. The read, after a rehearsal of the whole order on a scratch profile with pushes of our own:
        network held, site allowed in Chrome's settings, Chrome's log on, then online. Nothing was received
        by either user in ten minutes (`workspace/web/q084/read-20261213.md`).
  - [x] 4. The test account, walked by an Opus web analyst through the site's own pages
        (`workspace/web/q084/e1/`): the dialog, one finished lesson, the sign-up by email, the settings
        page. No challenge was shown. Two mails in the inbox (`scripts/inbox.py`).
  - [x] 5. Chrome's own dialog read through Chrome's interface port, with no OS permission: on a scratch
        page, then on duolingo.com in the walk, with its Allow pressed through the same port.
  - [x] 6. Two checkers registered eleven entries (EV-0272 to EV-0282), each against its source. The
        longitudinal notes, the web notes, both catalogs, the unknowns table and the stale sentences in
        five other files followed.
  - [x] 7. `make check` green, STATUS and lessons written, one commit, pushed.
- **Found, beyond the read:** the two profiles of 12-09 would have lost their subscriptions at the first
  push, as they were left; the page subscribes after the dialog's answer and does not wait for the result;
  seven screens follow the first lesson, with the streak framed as a loss on its first day and a streak
  goal to commit to, and no second notification ask; the sign-up form has no checkbox and the account
  starts with seven email switches on; the welcome mail is dated 16 seconds after the sign-up, belongs to
  a campaign named `D0_Welcome_Experiment`, and greets "Hi None".
- **Corrected by Eli on the way:** Chrome windows kept taking his screen. The idle browsers were closed,
  every start and every tab is now hidden and in the background, the rule is in `tasks/lessons.md`, and
  no browser is left running. The plan to keep browsers online through the next day's send hours was
  dropped for that reason.
- **Not done, and where it goes:** the two new asks in the catalog (the streak goal, the account wall),
  the carry to D7, D8, D9 and D3, and everything the account receives: slice 2.
