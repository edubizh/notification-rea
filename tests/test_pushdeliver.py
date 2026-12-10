"""Our own push payloads for the offline emulator (ADR 0005, Q-046): the script that hands one over.

No device is used. The generated script is run by the local `sh` with stand-ins for the device's
`cmd` and `am`, which log what they were given.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from nrea import pushdeliver
from nrea.cli import main

NASTY = {
    "type": "practice",
    "title": 'NREA test: it\'s "quoted" & $HOME `id` \\ end',
    "body": "NREA test body with emoji \U0001f525 and a 'single' quote",
    "$target": "@UID@",
    "timer": '{"expiration":{"hour":0,"minute":0},"text":"Do a lesson!"}',
    "notification_id": "@UID@_9460",
}

CMD_STUB = '#!/bin/sh\necho "$*" >>"$STUB_LOG.cmd"\necho "${STUB_AIRPLANE:-enabled}"\n'
AM_STUB = '#!/bin/sh\nfor a in "$@"; do printf \'%s\\0\' "$a"; done >>"$STUB_LOG.am"\n'


def script_for(payload: dict[str, str], **kw: object) -> str:
    args = {"sender": "123456", "message_id": "0:1796539501000001%nrea", "sent_ms": 1796539501000}
    return pushdeliver.device_script(payload, **{**args, **kw})  # type: ignore[arg-type]


def run_script(tmp_path: Path, text: str, **env: str) -> tuple[int, list[str], str]:
    """Run the device script here; returns its exit code, the words `am` got, and stderr."""
    for name, body in (("cmd", CMD_STUB), ("am", AM_STUB)):
        tool = tmp_path / name
        tool.write_text(body)
        tool.chmod(0o755)
    script = tmp_path / "deliver.sh"
    script.write_text(text)
    log = tmp_path / "log"
    done = subprocess.run(
        ["sh", str(script)],
        env={"PATH": f"{tmp_path}:{os.environ['PATH']}", "STUB_LOG": str(log), **env},
        capture_output=True,
        text=True,
        check=False,
    )
    am = Path(f"{log}.am")
    words = am.read_text().split("\0")[:-1] if am.exists() else []
    return done.returncode, words, done.stderr


def extras(words: list[str]) -> dict[str, tuple[str, str]]:
    """The extras of one `am broadcast` call as {key: (flag, value)}."""
    out: dict[str, tuple[str, str]] = {}
    i = 0
    while i < len(words):
        if words[i] in ("--es", "--el", "--ei"):
            out[words[i + 1]] = (words[i], words[i + 2])
            i += 3
        else:
            i += 1
    return out


def test_every_value_reaches_am_exactly_as_written(tmp_path: Path) -> None:
    code, words, err = run_script(tmp_path, script_for(NASTY, uid="u-1"))
    assert code == 0, err
    got = extras(words)
    for key, value in NASTY.items():
        assert got[key] == ("--es", value.replace("@UID@", "u-1")), key


def test_the_broadcast_goes_to_the_apps_own_firebase_receiver(tmp_path: Path) -> None:
    _, words, _ = run_script(tmp_path, script_for({"type": "practice"}))
    assert words[0] == "broadcast"
    assert words[words.index("-a") + 1] == "com.google.android.c2dm.intent.RECEIVE"
    assert words[words.index("-n") + 1] == pushdeliver.RECEIVER
    assert pushdeliver.RECEIVER.startswith("com.duolingo/")


def test_it_carries_the_extras_of_a_real_delivery_with_their_types(tmp_path: Path) -> None:
    _, words, _ = run_script(tmp_path, script_for({"type": "practice"}))
    got = extras(words)
    assert got["from"] == ("--es", "123456")
    assert got["google.c.sender.id"] == ("--es", "123456")
    assert got["google.message_id"] == ("--es", "0:1796539501000001%nrea")
    assert got["google.sent_time"] == ("--el", "1796539501000")
    assert got["google.ttl"] == ("--ei", str(pushdeliver.TTL))
    assert got["google.delivered_priority"] == ("--es", "normal")
    assert got["google.original_priority"] == ("--es", "normal")
    assert got["type"] == ("--es", "practice")


def test_the_script_itself_refuses_a_device_that_is_not_in_airplane_mode(tmp_path: Path) -> None:
    code, words, err = run_script(
        tmp_path, script_for({"type": "practice"}), STUB_AIRPLANE="disabled"
    )
    assert code == 3
    assert "REFUSED" in err
    assert words == []


def test_a_payload_without_a_type_is_allowed_and_one_with_transport_keys_is_not() -> None:
    assert "--es 'title'" in script_for({"title": "NREA test"})
    for key in ("google.message_id", "gcm.n.title", "from", "message_type", "collapse_key"):
        with pytest.raises(pushdeliver.PayloadError, match="transport"):
            script_for({"type": "practice", key: "x"})


def test_a_placeholder_left_in_a_spec_is_refused() -> None:
    # 2026-12-09: ten variants of the sweeps carried a spec's placeholder as a literal value, so
    # the phone was handed the words and those variants tested nothing.
    for value in ("<omit the key>", "<same value as the previous delivery of this spec>"):
        with pytest.raises(pushdeliver.PayloadError, match="placeholder"):
            pushdeliver.as_strings({"type": "practice", "title": value})
    assert pushdeliver.as_strings({"title": "<b>3</b> days"})["title"] == "<b>3</b> days"


def test_a_user_placeholder_needs_the_user(tmp_path: Path) -> None:
    with pytest.raises(pushdeliver.PayloadError, match="@UID@"):
        script_for({"type": "practice", "$target": "@UID@"})


def test_values_are_strings_as_firebase_sends_them() -> None:
    got = pushdeliver.as_strings(
        {"type": "practice", "notification_id": 9460, "streak_frozen": True, "timer": {"a": [1, 2]}}
    )
    assert got == {
        "type": "practice",
        "notification_id": "9460",
        "streak_frozen": "true",
        "timer": '{"a":[1,2]}',
    }
    with pytest.raises(pushdeliver.PayloadError, match="title"):
        pushdeliver.as_strings({"title": None})
    with pytest.raises(pushdeliver.PayloadError, match="line break"):
        pushdeliver.as_strings({"body": "two\nlines"})


SPEC = """\
- type: practice
  payload:
    type: practice
    title: NREA test practice
    notification_id: 9460
    resend_driver: backend
  variants:
    - change: {resend_driver: client}
      expect: the phone schedules its own one-hour copy
    - change: {resend_driver: null}
      expect: the same, with the key absent
- type: follow back
  payload: {type: follow back, title: NREA test follow back}
"""


def test_a_payload_is_taken_from_a_spec_by_kind_and_variant(tmp_path: Path) -> None:
    spec = tmp_path / "g1.checked.yaml"
    spec.write_text(SPEC)
    assert pushdeliver.load(spec, "practice")["resend_driver"] == "backend"
    assert pushdeliver.load(spec, "practice", 1)["resend_driver"] == "client"
    assert "resend_driver" not in pushdeliver.load(spec, "practice", 2)
    assert pushdeliver.load(spec, "follow back")["title"] == "NREA test follow back"
    with pytest.raises(pushdeliver.PayloadError, match="streak_saver"):
        pushdeliver.load(spec, "streak_saver")
    with pytest.raises(pushdeliver.PayloadError, match="variant 3"):
        pushdeliver.load(spec, "practice", 3)
    with pytest.raises(pushdeliver.PayloadError, match="kind"):
        pushdeliver.load(spec)


def test_a_variant_gets_its_own_notification_id_unless_it_sets_one(tmp_path: Path) -> None:
    # the phone shows nothing for a push that repeats the last id (EV-0068), so a variant that
    # kept the main payload's id would test that rule and nothing else
    spec = tmp_path / "g1.checked.yaml"
    spec.write_text(SPEC + "  variants:\n    - change: {notification_id: '9461'}\n")
    assert pushdeliver.load(spec, "practice")["notification_id"] == "9460"
    assert pushdeliver.load(spec, "practice", 1)["notification_id"] == "94601"
    assert pushdeliver.load(spec, "practice", 2)["notification_id"] == "94602"
    assert "notification_id" not in pushdeliver.load(spec, "follow back")
    assert pushdeliver.load(spec, "follow back", 1)["notification_id"] == "9461"


def test_the_kinds_of_a_spec_are_listed_in_its_order_with_their_variants(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = tmp_path / "g1.checked.yaml"
    spec.write_text(SPEC)
    assert pushdeliver.kinds(spec) == [("practice", 2), ("follow back", 0)]
    assert main(["push-kinds", str(spec)]) == 0
    assert capsys.readouterr().out == "practice\t2\nfollow back\t0\n"
    spec.write_text(SPEC + SPEC)
    with pytest.raises(pushdeliver.PayloadError, match="twice"):
        pushdeliver.kinds(spec)


def test_a_single_payload_file_needs_no_kind(tmp_path: Path) -> None:
    one = tmp_path / "one.json"
    one.write_text(json.dumps({"type": "streak_saver", "title": "NREA test"}))
    assert pushdeliver.load(one) == {"type": "streak_saver", "title": "NREA test"}


def test_the_command_prints_the_script_and_keeps_the_user_out_of_its_messages(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = tmp_path / "g1.checked.yaml"
    spec.write_text(
        SPEC.replace(
            "title: NREA test practice", 'title: NREA test practice\n    "$target": "@UID@"'
        )
    )
    uid = tmp_path / "uid"
    uid.write_text("u-secret\n")
    common = ["push-script", str(spec), "--type", "practice", "--sender", "123456"]
    common += ["--message-id", "0:1%nrea", "--sent-ms", "1796539501000"]
    assert main(common) == 2
    assert "@UID@" in capsys.readouterr().err
    assert main([*common, "--uid-file", str(uid)]) == 0
    out = capsys.readouterr()
    assert "--es '$target' 'u-secret'" in out.out
    assert "u-secret" not in out.err
