# nrea-guard: allow-content  (fixtures intentionally contain fake secrets)
from __future__ import annotations

from pathlib import Path

from nrea.guard import check_content, check_files, check_path

FAKE_JWT = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.c2lnbmF0dXJlc2lnbmF0dXJl"


def rules(violations: list) -> set[str]:  # type: ignore[type-arg]
    return {v.rule for v in violations}


def test_forbidden_paths() -> None:
    assert "forbidden-type" in rules(check_path("evidence/duolingo.apk", 10))
    assert "forbidden-type" in rules(check_path("findings/web/session.har", 10))
    assert "forbidden-dir" in rules(check_path("workspace/jadx/Foo.java", 10))
    assert "forbidden-dir" in rules(check_path("findings/android/decompiled/A.java", 10))
    assert "too-large" in rules(check_path("findings/big.md", 600_000))
    assert check_path("workspace/README.md", 10) == []
    assert check_path("findings/android/channels.md", 1000) == []


def test_secret_and_personal_data() -> None:
    assert "secret" in rules(check_content("a.md", f"token: {FAKE_JWT}"))
    assert "secret" in rules(check_content("a.md", "key AIza" + "A" * 35))
    assert "personal-data" in rules(check_content("a.md", "contact me: someone@gmail.com"))
    assert check_content("a.md", "use user@example.com or noreply@duolingo.com") == []
    assert check_content("a.md", f"nrea-guard: allow-content\n{FAKE_JWT}") == []


def test_bulk_code_in_findings() -> None:
    big = "```java\n" + "int x;\n" * 41 + "```\n"
    assert "bulk-code" in rules(check_content("findings/android/x.md", big))
    assert check_content("findings/android/x.md", "```java\n" + "int x;\n" * 10 + "```\n") == []
    assert check_content("src/nrea/x.py", big) == []


def test_check_files_on_disk(tmp_path: Path) -> None:
    (tmp_path / "ok.md").write_text("fine")
    (tmp_path / "bin.bin").write_bytes(b"\xff\xfe\x00\x81")
    found = check_files(tmp_path, ["ok.md", "bin.bin", "deleted.md"])
    assert rules(found) == {"binary"}
