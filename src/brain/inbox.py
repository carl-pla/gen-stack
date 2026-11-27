"""Einzige Stelle der CLI, die in den Vault schreibt. Legt nur neue Dateien an."""

from __future__ import annotations

import itertools
import re
from datetime import datetime
from pathlib import Path

from brain import policy
from brain.vault import BrainError, nfc

INBOX_DIR = "00_Inbox"
TITLE_MAX = 60

# Vault-Regel: keine & / : " ? ! # im Dateinamen, dazu Zeichen, die Wikilinks brechen
FORBIDDEN_RE = re.compile(r"[/:\"?!#\\|\[\]<>*^]")


def clean_title(title: str) -> str:
    title = nfc(title).replace("&", " und ")
    title = FORBIDDEN_RE.sub(" ", title)
    title = " ".join(title.split()).strip(" .-")
    return title[:TITLE_MAX].rstrip(" .-") or "Notiz"


def add(root: Path, text: str, title: str | None = None, now: datetime | None = None) -> Path:
    policy.load().require("inbox")
    body = nfc(text).strip()
    if not body:
        raise BrainError("Leere Notiz: Text als Argument oder über stdin übergeben", code=2)
    now = now or datetime.now()
    first_line = next(line for line in body.splitlines() if line.strip())
    base = f"{now:%Y-%m-%d %H%M} {clean_title(title or first_line.lstrip('# '))}"
    content = f"---\ncreated: {now:%Y-%m-%d}\nsource: brain-cli\n---\n\n{body}\n"

    inbox = root / INBOX_DIR
    inbox.mkdir(exist_ok=True)
    for n in itertools.count(1):
        path = inbox / (f"{base}.md" if n == 1 else f"{base} {n}.md")
        try:
            with path.open("x", encoding="utf-8") as f:  # "x": nie überschreiben
                f.write(content)
        except FileExistsError:
            continue
        return path
    raise AssertionError("unreachable")
