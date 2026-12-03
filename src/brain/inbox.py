"""Einzige Stelle der CLI, die in den Vault schreibt. Legt nur neue Dateien an."""

from __future__ import annotations

import itertools
import json
import re
from datetime import datetime
from pathlib import Path

from brain import policy, vault
from brain.vault import BrainError, nfc

INBOX_DIR = "00_Inbox"
TITLE_MAX = 60

# Vault-Regel: keine & / : " ? ! # im Dateinamen, dazu Zeichen, die Wikilinks brechen
FORBIDDEN_RE = re.compile(r"[/:\"?!#\\|\[\]<>*^]")
SOURCE_MARKER_RE = re.compile(r"<!-- quelle:(.+?) -->")
ALLOWED_SOURCES = ("azdevops", "gitlab", "fluidtopics")


def clean_title(title: str) -> str:
    title = nfc(title).replace("&", " und ")
    title = FORBIDDEN_RE.sub(" ", title)
    title = " ".join(title.split()).strip(" .-")
    return title[:TITLE_MAX].rstrip(" .-") or "Notiz"


def _write_exclusive(root: Path, title: str, content: str, now: datetime) -> Path:
    base = f"{now:%Y-%m-%d %H%M} {clean_title(title)}"
    inbox_dir = root / INBOX_DIR
    inbox_dir.mkdir(exist_ok=True)
    for n in itertools.count(1):
        path = inbox_dir / (f"{base}.md" if n == 1 else f"{base} {n}.md")
        try:
            with path.open("x", encoding="utf-8") as f:  # "x": nie überschreiben
                f.write(content)
        except FileExistsError:
            continue
        return path
    raise AssertionError("unreachable")


def known_source_ids(root: Path) -> dict[str, str]:
    """Bereits importierte Quellen-IDs in 00_Inbox/ (inkl. Unterordner) -> relativer Pfad."""
    found: dict[str, str] = {}
    folder = root / INBOX_DIR
    if not folder.is_dir():
        return found
    for path in sorted(folder.rglob("*.md")):
        try:
            text = vault.read_text(root, path)
        except BrainError:
            continue
        for ref in SOURCE_MARKER_RE.findall(text):
            found.setdefault(ref.strip(), vault.rel(root, path))
    return found


def add(root: Path, text: str, title: str | None = None, now: datetime | None = None) -> Path:
    policy.load().require("inbox")
    body = nfc(text).strip()
    if not body:
        raise BrainError("Leere Notiz: Text als Argument oder über stdin übergeben", code=2)
    now = now or datetime.now()
    first_line = next(line for line in body.splitlines() if line.strip())
    content = f"---\ncreated: {now:%Y-%m-%d}\nsource: brain-cli\n---\n\n{body}\n"
    return _write_exclusive(root, title or first_line.lstrip("# "), content, now)


def add_source(
    root: Path,
    *,
    quelle: str,
    quelle_id: str,
    url: str,
    kategorie: str,
    text: str,
    title: str | None = None,
    now: datetime | None = None,
) -> tuple[Path, bool]:
    """Importiert ein einzelnes Quellenobjekt mit Metadaten und Dublettenprüfung in 00_Inbox/.

    Gibt `(pfad, duplicate)` zurück. Bei bekannter `quelle:quelle_id` wird nichts neu geschrieben.
    """
    policy.load().require("inbox")
    src = quelle.strip().lower()
    if src not in ALLOWED_SOURCES:
        raise BrainError(
            f"Unbekannte Quelle '{quelle}' (erlaubt: {', '.join(ALLOWED_SOURCES)})", code=2
        )
    ext_id = quelle_id.strip()
    if not ext_id:
        raise BrainError("quelle_id fehlt", code=2)
    body = nfc(text).strip()
    if not body:
        raise BrainError("Leerer Inhalt: Text übergeben", code=2)
    ref = f"{src}:{ext_id}"
    known = known_source_ids(root)
    if ref in known:
        return root / known[ref], True

    now = now or datetime.now()
    first_line = next(line for line in body.splitlines() if line.strip())
    q = lambda v: json.dumps(str(v).strip(), ensure_ascii=False)  # noqa: E731
    fm = [
        "---",
        f"created: {now:%Y-%m-%d}",
        "source: brain-cli",
        f"source_system: {src}",
        f"source_id: {q(ref)}",
        f"source_url: {q(url)}",
        f"source_category: {q(kategorie or 'element')}",
        "---",
    ]
    content = "\n".join(fm) + f"\n\n{body}\n\n<!-- quelle:{ref} -->\n"
    path = _write_exclusive(root, title or first_line.lstrip("# "), content, now)
    return path, False
