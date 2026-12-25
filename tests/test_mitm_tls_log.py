"""The proxy's host log: which tunnels the proxy opens, and the summary by host."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def _log() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mitm_tls_log", SCRIPTS / "mitm-tls-log.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _default_allow() -> str:
    """The allow list that scripts/mitm.sh gives mitmproxy when MITM_ALLOW is not set."""
    text = (SCRIPTS / "mitm.sh").read_text(encoding="utf-8")
    match = re.search(r'^allow="\$\{MITM_ALLOW:-(.+)\}"$', text, re.MULTILINE)
    assert match
    return match.group(1)


def test_the_default_allow_list_opens_duolingo_hosts_and_no_other() -> None:
    log, allow = _log(), [_default_allow()]
    for host in (
        "duolingo.com",
        "android-api-cf.duolingo.com",
        "zombie.duolingo.com",
        "www.duolingo.cn",
        "static.duolingo-cdn.com",
    ):
        assert log.read_by_proxy(host, 443, allow, []), host
    for host in (
        "www.googleapis.com",
        "mtalk.google.com",
        "firebaseinstallations.googleapis.com",
        "notduolingo.com",
        "duolingo.com.example.org",
        "d2h7jmc5kw17oy.cloudfront.net",
    ):
        assert not log.read_by_proxy(host, 443, allow, []), host
    assert not log.read_by_proxy("duolingo.com", 80, allow, [])


def test_a_pattern_that_ends_at_the_host_name_opens_nothing() -> None:
    # mitmproxy matches its lists against host:port. The script's first pattern ended at the
    # host name, so it would have passed every connection through and read nothing.
    log = _log()
    assert not log.read_by_proxy("www.duolingo.com", 443, [r"(^|\.)duolingo\.com$"], [])


def test_without_a_list_everything_is_opened_and_an_ignore_list_wins() -> None:
    log = _log()
    assert log.read_by_proxy("example.org", 443, [], [])
    assert not log.read_by_proxy("example.org", 443, [r"example"], [r"example\.org:443$"])


def test_the_summary_counts_tunnels_and_handshakes_by_host() -> None:
    rows = _log().summarize(
        [
            {"event": "connect", "host": "a.example", "port": 443, "read": True},
            {"event": "connect", "host": "a.example", "port": 443, "read": True},
            {"event": "client-ok", "sni": "a.example"},
            {"event": "client-failed", "sni": "a.example", "error": "certificate unknown"},
            {"event": "connect", "host": "b.example", "port": 443, "read": False},
        ]
    )
    assert rows == [
        "a.example\ttunnels=2\tread=yes\tclient-ok=1\tclient-failed=1\tserver-failed=0",
        "b.example\ttunnels=1\tread=no\tclient-ok=0\tclient-failed=0\tserver-failed=0",
    ]
