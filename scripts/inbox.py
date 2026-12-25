#!/usr/bin/env python3
"""The project's test inbox (Q-084): one throwaway mailbox for one test account, read by script.

    scripts/inbox.py create     make the mailbox once; its details go to workspace/accounts/
    scripts/inbox.py pull       save every message not yet saved, and print one line for each
    scripts/inbox.py list       the saved messages, one numbered line each (no network)
    scripts/inbox.py show N     message N: header names, a few header values (decoded, then
                                masked), its links by host, and its text part, with the address
                                replaced and every link cut short
    scripts/inbox.py show N --html   the same with the mail's HTML part as text, each image by
                                its alt text and file name (a mail can have no text part)

The mailbox is at mail.tm (https://mail.tm), a public throwaway-mail service with a documented API
(https://docs.mail.tm). It keeps the address until it is deleted and EACH MESSAGE FOR 7 DAYS ONLY,
so `pull` belongs at the start of every session. A pull saves the message as the service returns
it and its raw source, under workspace/mail/q084/ (private: the mail names the test account).

The address and the password are never printed. Nothing of the project or of its owner goes into
a request: the service sees the mailbox's own address and a generic client name.
"""

from __future__ import annotations

import argparse
import json
import re
import secrets
import string
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from email.header import decode_header, make_header
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.mail.tm"
ACCOUNT = ROOT / "workspace" / "accounts" / "q084-inbox.json"
DUOLINGO = ROOT / "workspace" / "accounts" / "q084-duolingo.json"
MAIL = ROOT / "workspace" / "mail" / "q084"


def call(
    method: str, path: str, body: dict[str, Any] | None = None, token: str | None = None
) -> Any:
    headers = {"Accept": "application/json", "User-Agent": "inbox-reader/1.0"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    # The address is the constant https API above plus a path of ours: no other scheme can come in.
    request = urllib.request.Request(API + path, data=data, headers=headers, method=method)  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
            text = response.read().decode()
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")[:300]
        raise SystemExit(f"{method} {path}: HTTP {error.code} {scrub(detail)}") from None
    return json.loads(text) if text else None


def members(answer: Any) -> list[dict[str, Any]]:
    if isinstance(answer, dict):
        return list(answer.get("hydra:member", []))
    return list(answer or [])


def scrub(text: str) -> str:
    """A line as it may be printed: the mailbox's address and the account's name replaced."""
    if ACCOUNT.exists():
        address = json.loads(ACCOUNT.read_text())["address"]
        text = text.replace(address, "<test-address>").replace(address.split("@")[0], "<test-name>")
    if DUOLINGO.exists():
        name = str(json.loads(DUOLINGO.read_text()).get("name") or "")
        if len(name) >= 3:
            text = text.replace(name, "<account-name>")
    # A mail wraps each value it fills in between two left-to-right marks: a count (kept) or
    # the name it greets (seen in a subject line; replaced).
    text = re.sub("‎(\\d{1,8})‎", r"\1", text)
    text = re.sub("‎[^‎\n]{1,60}‎", "<account-name>", text)
    return re.sub(r"\d{9,}", "<id>", text)


def header_text(value: str) -> str:
    """A header's value with its encoded words decoded, so that the mask sees what they say.

    A subject with a character outside ASCII travels as `=?utf-8?b?…?=`: base64, in which the
    account's name is unreadable to `scrub` and readable to anyone who decodes it.
    """
    try:
        return str(make_header(decode_header(value)))
    except (LookupError, ValueError):
        return "<a header that could not be decoded>"


class _Words(HTMLParser):
    """The words of a mail's HTML part, a row for each block, and each image by its name."""

    BLOCK = frozenset(
        {"p", "div", "td", "th", "tr", "table", "br", "li", "ul", "ol", "hr", "center"}
        | {"blockquote", "h1", "h2", "h3", "h4", "h5", "h6"}
    )
    SKIP = frozenset({"style", "script", "head"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[str] = []
        self._buffer: list[str] = []
        self._skipping = 0

    def _flush(self) -> None:
        # A preheader is padded with zero-width non-joiners: they are no words.
        text = " ".join("".join(self._buffer).replace("‌", " ").split())
        self._buffer = []
        if text:
            self.rows.append(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.SKIP:
            self._skipping += 1
        elif tag == "img":
            self._flush()
            found = dict(attrs)
            alt = " ".join((found.get("alt") or "").split())
            # Only the file's own name: the rest of an image's address can carry a token.
            name = re.split(r"[?#]", found.get("src") or "")[0].rsplit("/", 1)[-1]
            named = bool(re.fullmatch(r"[A-Za-z0-9_-]{1,60}(@[23]x)?\.[A-Za-z0-9]{2,5}", name))
            if alt:
                self.rows.append(f"[image: {alt} | {name}]" if named else f"[image: {alt}]")
            elif named:
                self.rows.append(f"[image {name}]")
            else:
                self.rows.append("[image]")
        elif tag in self.BLOCK:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP:
            self._skipping = max(0, self._skipping - 1)
        elif tag in self.BLOCK:
            self._flush()

    def handle_data(self, data: str) -> None:
        if not self._skipping:
            self._buffer.append(data)


def html_text(html: str) -> list[str]:
    """A mail's HTML part as rows of text: no address of a link or an image, no style, no script."""
    parser = _Words()
    parser.feed(html)
    parser.close()
    parser._flush()
    return parser.rows


def create() -> int:
    if ACCOUNT.exists():
        print("the mailbox exists already; nothing created")
        return 0
    domains = [d["domain"] for d in members(call("GET", "/domains")) if d.get("isActive", True)]
    if not domains:
        raise SystemExit("the service lists no domain")
    alphabet = string.ascii_lowercase + string.digits
    name = "".join(secrets.choice(string.ascii_lowercase) for _ in range(4))
    name += "".join(secrets.choice(alphabet) for _ in range(8))
    password = "".join(secrets.choice(alphabet + string.ascii_uppercase) for _ in range(24))
    address = f"{name}@{domains[0]}"
    made = call("POST", "/accounts", {"address": address, "password": password})
    ACCOUNT.parent.mkdir(parents=True, exist_ok=True)
    ACCOUNT.write_text(
        json.dumps(
            {
                "service": "mail.tm",
                "address": address,
                "password": password,
                "id": made.get("id"),
                "created": made.get("createdAt"),
            },
            indent=1,
        )
    )
    ACCOUNT.chmod(0o600)
    print(f"mailbox created on the domain {domains[0]}; details in {ACCOUNT.relative_to(ROOT)}")
    return 0


def line(message: dict[str, Any]) -> str:
    sender = message.get("from", {})
    size = message.get("size", "?")
    subject = scrub(str(message.get("subject", "")))
    return f"{message.get('createdAt')}  {sender.get('address')}  {subject!r}  {size} bytes"


def pull() -> int:
    account = json.loads(ACCOUNT.read_text())
    token = call("POST", "/token", {"address": account["address"], "password": account["password"]})
    bearer = token["token"]
    listed = [d["domain"] for d in members(call("GET", "/domains"))]
    domain = account["address"].split("@")[1]
    state = "still" if domain in listed else "NO LONGER"
    print(f"the mailbox's domain is {state} on the service's list")
    MAIL.mkdir(parents=True, exist_ok=True)
    new, held, page = 0, 0, 1
    while True:
        batch = members(call("GET", f"/messages?page={page}", token=bearer))
        if not batch:
            break
        held += len(batch)
        for item in batch:
            stem = f"{item['createdAt'][:19].replace(':', '')}-{item['id']}"
            if (MAIL / f"{stem}.json").exists():
                continue
            full = call("GET", f"/messages/{item['id']}", token=bearer)
            (MAIL / f"{stem}.json").write_text(json.dumps(full, indent=1))
            source = call("GET", f"/sources/{item['id']}", token=bearer)
            (MAIL / f"{stem}.eml").write_text(source.get("data", ""))
            new += 1
            print("new  " + line(full))
        page += 1
    kept = len(list(MAIL.glob("*.json")))
    print(f"{new} new message(s); {kept} saved in all")
    # One line a pull, so that "no mail by this hour" rests on a file and not on a terminal.
    with (MAIL / "pulls.log").open("a") as log:
        at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        log.write(
            f"{at} pull: the service holds {held} message(s), {new} new; {kept} saved in all; "
            f"the domain is {state} on the service's list\n"
        )
    return 0


def saved() -> int:
    for number, path in enumerate(sorted(MAIL.glob("*.json")), 1):
        print(f"{number:3}  " + line(json.loads(path.read_text())))
    return 0


def short_link(match: re.Match[str]) -> str:
    """A link cut to its host and first path part: what follows can be a token of the account."""
    rest = re.split(r"[?#&;]", match.group(0).split("://", 1)[1], maxsplit=1)[0]
    host, _, path = rest.partition("/")
    first = path.split("/", 1)[0]
    campaign = re.search(r"utm_campaign=([A-Za-z0-9_.-]{1,60})", match.group(0))
    tail = f" campaign {campaign.group(1)}" if campaign else ""
    return (f"<link {host}/{first[:24]}…{tail}>") if first else f"<link {host}{tail}>"


LINK = re.compile(r"https?://[^\s<>\"')\]]+")


def show(number: int, lines: int, as_html: bool = False) -> int:
    """One saved message as it may be printed: its headers' names, a few values, its text."""
    paths = sorted(MAIL.glob("*.json"))
    if not 1 <= number <= len(paths):
        raise SystemExit(f"there are {len(paths)} saved messages")
    path = paths[number - 1]
    message = json.loads(path.read_text())
    raw = path.with_suffix(".eml").read_text()
    head = raw.split("\n\n", 1)[0].replace("\r", "")
    unfolded = re.sub(r"\n[ \t]+", " ", head)
    headers: dict[str, str] = {}
    for row in unfolded.split("\n"):
        name, sep, value = row.partition(":")
        if sep:
            headers.setdefault(name.strip(), value.strip())
    print(line(message))
    print("header names:", ", ".join(headers))
    for name in (
        "Date",
        "From",
        "Reply-To",
        "Subject",
        "List-Unsubscribe",
        "List-Unsubscribe-Post",
    ):
        if name in headers:
            print(f"{name}: {LINK.sub(short_link, scrub(header_text(headers[name])))[:200]}")
    html = " ".join(message.get("html") or [])
    hosts: dict[str, int] = {}
    for link in re.findall(r'href="(https?://[^"]+)"', html):
        key = short_link(LINK.match(link)) if LINK.match(link) else link[:40]  # type: ignore[arg-type]
        hosts[key] = hosts.get(key, 0) + 1
    print("links in the HTML part:", "; ".join(f"{k} x{v}" for k, v in hosts.items()) or "none")
    print(f"images in the HTML part: {len(re.findall(r'<img ', html))}")
    if as_html:
        print("HTML part as text:")
        kept = [LINK.sub(short_link, scrub(row)) for row in html_text(html)]
    else:
        # The service's `text` field. For the reminder mails it equals the mail's own text/plain
        # part, whose header sits on the boundary line in the saved source, where a standard
        # MIME parser does not find it; the weekly mail has no text part and the field is empty.
        print("text part:")
        text = LINK.sub(short_link, scrub(str(message.get("text", ""))))
        kept = [row.rstrip() for row in text.splitlines() if row.strip()]
    for row in kept[:lines]:
        print("   " + row[:220])
    if len(kept) > lines:
        print(f"   … {len(kept) - lines} more lines")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=["create", "pull", "list", "show"])
    parser.add_argument(
        "number", nargs="?", type=int, help="for show: the message's number in list"
    )
    parser.add_argument("--lines", type=int, default=60, help="for show: lines of text to print")
    parser.add_argument(
        "--html", action="store_true", help="for show: the HTML part as text, not the text part"
    )
    args = parser.parse_args()
    if args.command == "show":
        return show(args.number or 1, args.lines, args.html)
    return {"create": create, "pull": pull, "list": saved}[args.command]()


if __name__ == "__main__":
    sys.exit(main())
