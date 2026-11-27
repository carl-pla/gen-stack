"""Lesender Zugriff auf den 2brain-Vault. Dieses Modul schreibt nie.

Gesperrte Ordner aus der Policy (`brain.policy`) werden weder gelistet noch gelesen.
"""

from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

ENV_VAR = "BRAIN_PATH"

# Nie lesen oder ausgeben (Tooling, Papierkorb, Secrets)
SKIP_DIRS = {".git", ".obsidian", ".claude", ".trash", "Passwörter"}

# Code-Blöcke und Inline-Code enthalten Beispiel-Links (wie scripts/vault_checks.py im Vault)
CODE_RE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)
LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")

SNIPPET_LEN = 160


class BrainError(Exception):
    """Fehler mit Exit-Code für die CLI."""

    def __init__(self, message: str, code: int = 1) -> None:
        super().__init__(message)
        self.code = code


def nfc(text: str) -> str:
    """macOS speichert Umlaute teils als NFD. Vergleiche immer in NFC."""
    return unicodedata.normalize("NFC", text)


def _policy():
    from brain import policy  # spät importiert: policy importiert dieses Modul

    return policy.load()


def vault_root() -> Path:
    """Vault-Pfad aus $BRAIN_PATH, sonst aus `vault` in der Policy."""
    raw = os.environ.get(ENV_VAR) or _policy().vault
    if not raw:
        raise BrainError(
            f"{ENV_VAR} ist nicht gesetzt (Pfad zum 2brain-Vault). Einrichten: brain policy init",
            code=2,
        )
    root = Path(raw).expanduser()
    if not root.is_dir():
        raise BrainError(f"{ENV_VAR}={raw} ist kein Verzeichnis", code=2)
    return root.resolve()


def _skipped(parts: tuple[str, ...]) -> bool:
    return any(nfc(part) in SKIP_DIRS for part in parts)


def notes(root: Path) -> list[Path]:
    """Alle .md-Dateien des Vaults außer SKIP_DIRS und Policy-Sperren, sortiert."""
    pol = _policy()
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        dirnames[:] = sorted(
            d for d in dirnames if nfc(d) not in SKIP_DIRS and not pol.blocked(rel(root, here / d))
        )
        found.extend(here / f for f in filenames if f.endswith(".md"))
    return sorted(found, key=lambda p: rel(root, p))


def rel(root: Path, path: Path) -> str:
    return nfc(path.relative_to(root).as_posix())


def read_text(root: Path, path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        # z. B. Cloud-Sync-Platzhalter (OneDrive, Nextcloud): "Operation timed out"
        raise BrainError(f"{rel(root, path)}: nicht lesbar ({e})") from e


def split_frontmatter(text: str) -> tuple[str, str]:
    """'---\\n…\\n---' am Anfang abtrennen -> (frontmatter, body)."""
    if not text.startswith("---\n"):
        return "", text
    end = text.find("\n---", 4)
    if end == -1:
        return "", text
    body_start = text.find("\n", end + 4)
    body = "" if body_start == -1 else text[body_start + 1 :]
    return text[4:end], body


def parse_frontmatter(text: str) -> dict[str, str]:
    """Minimaler Parser: 'key: value'; eingerückte '- x'-Zeilen hängen am vorigen Key."""
    raw, _ = split_frontmatter(text)
    data: dict[str, str] = {}
    key = None
    for line in raw.splitlines():
        stripped = line.strip()
        if line.startswith((" ", "\t", "-")):
            if key and stripped.startswith("-"):
                item = stripped[1:].strip()
                data[key] = f"{data[key]}\n{item}" if data[key] else item
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            data[key] = value.strip().strip('"')
    return data


def parse_target(raw: str) -> str:
    """'[[ziel#abschnitt|alias]]' -> 'ziel'. Behandelt auch '\\|' aus Markdown-Tabellen."""
    target = raw.split("|", 1)[0].rstrip("\\")
    return nfc(target.split("#", 1)[0].strip())


def wikilinks(text: str) -> list[str]:
    """Link-Ziele in Reihenfolge, ohne Duplikate, Code ausgenommen."""
    seen: dict[str, None] = {}
    for m in LINK_RE.finditer(CODE_RE.sub("", text)):
        target = parse_target(m.group(1))
        if target:
            seen.setdefault(target, None)
    return list(seen)


@dataclass
class Index:
    """Auflösung wie Obsidian: über Dateinamen (ohne .md) oder relativen Pfad, case-insensitiv."""

    root: Path
    files: list[Path]

    def __post_init__(self) -> None:
        self.by_name: dict[str, list[Path]] = {}
        self.by_path: dict[str, Path] = {}
        for p in self.files:
            r = rel(self.root, p).lower()
            self.by_name.setdefault(nfc(p.stem).lower(), []).append(p)
            self.by_path[r] = p
            self.by_path[r.removesuffix(".md")] = p

    def lookup(self, target: str) -> list[Path]:
        key = nfc(target).lower().strip("/")
        if "/" in key:
            hit = self.by_path.get(key)
            return [hit] if hit else []
        return self.by_name.get(key.removesuffix(".md"), [])


def build_index(root: Path) -> Index:
    return Index(root, notes(root))


def resolve(index: Index, name: str) -> Path:
    """Genau eine Notiz zu `name`, sonst BrainError."""
    if Path(name).is_absolute() or ".." in Path(name).parts:
        raise BrainError(f"'{name}': nur Namen oder Pfade innerhalb des Vaults erlaubt", code=2)
    if _skipped(Path(name).parts) or _policy().blocked(Path(name).as_posix()):
        raise BrainError(f"'{name}': Ordner ist gesperrt", code=2)
    hits = index.lookup(name)
    if not hits:
        raise BrainError(f"'{name}': keine Notiz gefunden")
    if len(hits) > 1:
        candidates = "\n".join(f"  {rel(index.root, p)}" for p in hits)
        raise BrainError(f"'{name}' ist mehrdeutig, bitte Pfad angeben:\n{candidates}")
    return hits[0]


def read_note(root: Path, name: str) -> dict:
    index = build_index(root)
    path = resolve(index, name)
    text = read_text(root, path)
    return {"path": rel(root, path), "frontmatter": parse_frontmatter(text), "content": text}


def search(
    root: Path,
    query: str,
    *,
    type_: str | None = None,
    folder: str | None = None,
    limit: int | None = None,
) -> tuple[list[dict], list[str]]:
    """Treffer (erst Dateinamen, dann Inhalt) und Warnungen für nicht lesbare Dateien."""
    needle = nfc(query).lower()
    prefix = nfc(folder).lower().strip("/") + "/" if folder else None
    name_hits: list[dict] = []
    line_hits: list[dict] = []
    warnings: list[str] = []
    for path in notes(root):
        r = rel(root, path)
        if prefix and not r.lower().startswith(prefix):
            continue
        try:
            text = nfc(read_text(root, path))
        except BrainError as e:
            warnings.append(str(e))
            continue
        if type_ and parse_frontmatter(text).get("type") != type_:
            continue
        if needle in nfc(path.stem).lower():
            name_hits.append({"path": r, "line": 0, "text": nfc(path.stem)})
        for lineno, line in enumerate(text.splitlines(), 1):
            if needle in line.lower():
                line_hits.append({"path": r, "line": lineno, "text": line.strip()[:SNIPPET_LEN]})
    hits = name_hits + line_hits
    return (hits[:limit] if limit else hits), warnings


def related(root: Path, name: str) -> dict:
    """Beziehungen einer Notiz: up, related, Inline-Links im Text und Backlinks."""
    index = build_index(root)
    path = resolve(index, name)
    text = read_text(root, path)
    fm = parse_frontmatter(text)
    _, body = split_frontmatter(text)

    def entries(targets: list[str]) -> list[dict]:
        out = []
        for t in targets:
            hits = index.lookup(t)
            out.append({"target": t, "path": rel(root, hits[0]) if len(hits) == 1 else None})
        return out

    backlinks = []
    for other in index.files:
        if other == path:
            continue
        try:
            other_text = read_text(root, other)
        except BrainError:
            continue
        if any(path in index.lookup(t) for t in wikilinks(other_text)):
            backlinks.append(rel(root, other))

    return {
        "path": rel(root, path),
        "up": entries(wikilinks(fm.get("up", ""))),
        "related": entries(wikilinks(fm.get("related", ""))),
        "links": entries(wikilinks(body)),
        "backlinks": backlinks,
    }
