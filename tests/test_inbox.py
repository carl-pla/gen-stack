import io
from datetime import datetime

import pytest

from brain import inbox

NOW = datetime(2026, 11, 26, 9, 5)


def test_add_from_argument(vault, run):
    code, out, _ = run("inbox", "add", "Idee: Kaffee-Abo testen")
    assert code == 0
    rel = out.strip()
    assert rel.startswith("00_Inbox/")
    assert rel.endswith(" Idee Kaffee-Abo testen.md")
    text = (vault / rel).read_text(encoding="utf-8")
    assert text.startswith("---\ncreated: ")
    assert "source: brain-cli\n---\n\nIdee: Kaffee-Abo testen\n" in text


def test_add_from_stdin_with_title(vault, run, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("Zeile 1\nZeile 2\n"))
    code, out, _ = run("inbox", "add", "--title", "Mail von Prof")
    assert code == 0
    assert out.strip().endswith(" Mail von Prof.md")
    assert "Zeile 1\nZeile 2\n" in (vault / out.strip()).read_text(encoding="utf-8")


def test_empty_text_rejected(vault, run, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("  \n"))
    code, _, err = run("inbox", "add")
    assert code == 2
    assert "Leere Notiz" in err
    assert sorted(p.name for p in (vault / "00_Inbox").iterdir()) == ["README.md"]


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ('A & B: "was?" #tag!', "A und B was tag"),
        ("[[Link]] / Pfad\\x", "Link Pfad x"),
        ("###", "Notiz"),
        ("x" * 100, "x" * 60),
    ],
)
def test_clean_title(raw, clean):
    assert inbox.clean_title(raw) == clean


def test_collision_gets_suffix_and_never_overwrites(vault):
    first = inbox.add(vault, "eins", title="Gleich", now=NOW)
    second = inbox.add(vault, "zwei", title="Gleich", now=NOW)
    third = inbox.add(vault, "drei", title="Gleich", now=NOW)
    assert first.name == "2026-11-26 0905 Gleich.md"
    assert second.name == "2026-11-26 0905 Gleich 2.md"
    assert third.name == "2026-11-26 0905 Gleich 3.md"
    assert "eins" in first.read_text(encoding="utf-8")
    assert "zwei" in second.read_text(encoding="utf-8")


def test_created_date_in_frontmatter(vault):
    path = inbox.add(vault, "# Überschrift\nText", now=NOW)
    assert path.name == "2026-11-26 0905 Überschrift.md"
    assert path.read_text(encoding="utf-8").startswith("---\ncreated: 2026-11-26\n")
