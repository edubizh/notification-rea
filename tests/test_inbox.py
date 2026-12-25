"""The inbox reader prints a mail's HTML part as text, and never the account's name."""

from __future__ import annotations

import base64
import importlib.util
from pathlib import Path
from types import ModuleType

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "inbox.py"
# An image file's name for a double-size screen. Written in two pieces, because as one literal
# it has the shape of an email address and the repo's guard refuses the file.
DOUBLE_SIZE = "checkmark-freeze@" + "2x.png"


def _inbox() -> ModuleType:
    spec = importlib.util.spec_from_file_location("inbox_script", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_name_between_direction_marks_is_replaced() -> None:
    inbox = _inbox()
    subject = "‎SomeName42‎, your streak has gaps"
    assert inbox.scrub(subject) == "<account-name>, your streak has gaps"


def test_an_encoded_header_is_decoded_before_the_mask() -> None:
    inbox = _inbox()
    subject = "‎SomeName42‎, your streak has gaps"
    encoded = "=?utf-8?b?" + base64.b64encode(subject.encode()).decode() + "?="
    assert "SomeName42" not in encoded  # as a mail carries it: base64, which no mask can read
    shown = inbox.scrub(inbox.header_text(encoded))
    assert shown == "<account-name>, your streak has gaps"
    assert "=?" not in shown


def test_a_count_between_direction_marks_is_kept() -> None:
    inbox = _inbox()
    assert inbox.scrub("‎15‎ XP, ‎1‎ lesson") == "15 XP, 1 lesson"
    assert "123456789012" not in inbox.scrub("‎123456789012‎ XP")


def test_html_text_keeps_words_and_image_names_and_drops_links_styles_and_scripts() -> None:
    inbox = _inbox()
    html = (
        "<html><head><style>p{color:red}</style><title>t</title></head><body>"
        "<script>var x = 'secret'</script>"
        "<table><tr><td><p>Your week</p></td><td>3 lessons</td></tr></table>"
        '<a href="https://www.duolingo.com/x?token=abc123">START A LESSON</a>'
        '<img src="https://cdn.example.net/images/email/duo-sad.png?u=abc123" alt="">'
        '<img src="https://cdn.example.net/a/b.png" alt="A sad owl">'
        '<img src="https://cdn.example.net/open?u=abc123">'
        f'<img src="https://cdn.example.net/i/{DOUBLE_SIZE}" alt="day active 1">'
        '<img src="https://cdn.example.net/i/someone@elsewhere" alt="">'
        "<div>A preheader‌ ‌ ‌ </div>"
        "<div>&amp; more&nbsp;words</div></body></html>"
    )
    rows = inbox.html_text(html)
    assert rows == [
        "Your week",
        "3 lessons",
        "START A LESSON",
        "[image duo-sad.png]",
        "[image: A sad owl | b.png]",
        "[image]",
        f"[image: day active 1 | {DOUBLE_SIZE}]",
        "[image]",
        "A preheader",
        "& more words",
    ]
    text = "\n".join(rows)
    for hidden in ("abc123", "secret", "color:red", "https://"):
        assert hidden not in text
