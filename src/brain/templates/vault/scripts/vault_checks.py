#!/usr/bin/env python3
"""Deterministische Hard Checks für einen 2brain-Vault.

Ordner für Personen/Organisationen kommen aus `.synapse.json` im Vault-Root.

Nur Standardbibliothek, keine LLM-Logik: gleicher Input -> gleiches Ergebnis.

Aufruf:
  python scripts/vault_checks.py --all            # ganzen Vault prüfen (Bericht, Exit 1 bei Fehlern)
  python scripts/vault_checks.py --file <pfad>    # eine Datei prüfen
  python scripts/vault_checks.py --hook           # als Claude-Code-Hook (JSON auf stdin, Exit 2 bei Fehlern)

Checks:
  1. Wikilinks: jeder [[Link]] zeigt auf eine existierende Datei
  2. Frontmatter: type/status/up für jede Notiz, Zusatzregeln je nach `type`
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent

# Ordner, die nicht geprüft werden (Rohdaten, Vorlagen, Tooling)
SKIP_DIRS = {".claude", ".git", ".github", ".vscode", ".obsidian", ".trash", "Templates", "scripts",
             "00_Inbox", "archiv", "Passwörter"}

# Code-Blöcke und Inline-Code enthalten Beispiel-Links -> vor der Link-Suche entfernen
CODE_RE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)
LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")

# Allgemeine Regeln für jede Notiz mit Frontmatter (siehe CLAUDE.md)
TYPES = {"projekt", "bereich", "wissen", "idee", "person", "organisation", "gespraech",
         "buch", "paper", "vortrag", "journal", "moc", "dashboard"}
STATUS = {"idee", "aktiv", "pausiert", "erledigt", "archiviert"}
NO_UP = {"Home.md"}  # Wurzel des Graphen braucht kein `up`
SKIP_FILES = {"AGENTS.md", "CLAUDE.md", "README.md"}  # Doku, keine Notizen

# Vault-Konfiguration (vom Setup angelegt)
def load_config() -> dict:
    for name in (".synapse.json", ".gen-stack.json"):  # zweiter Name: alter Produktname
        try:
            return json.loads((VAULT / name).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
    return {}


CONFIG = load_config()

# Zusatzregeln je `type`: Pflichtfelder, erlaubte Werte (nur geprüft, wenn gesetzt), Ordner (inkl. Unterordner)
RULES: dict[str, dict] = {
    "person": {
        "required": ["type", "status", "up"],
        "enums": {
            "kontakt_status": {"nicht kontaktiert", "angefragt", "in Kontakt", "keine Antwort"},
            "beziehung": {"stark", "mittel", "schwach", "keine"},
        },
        "folder": CONFIG.get("personen_ordner", "02_Bereiche/Netzwerk/Personen"),
    },
    "organisation": {"required": ["type", "name", "up"], "enums": {},
                     "folder": CONFIG.get("organisationen_ordner", "02_Bereiche/Netzwerk/Organisationen")},
}

UTF8 = {"encoding": "utf-8"}


def vault_files() -> list[Path]:
    return sorted(
        p for p in VAULT.rglob("*")
        if p.is_file() and not any(part in SKIP_DIRS for part in p.relative_to(VAULT).parts)
    )


def build_index(files: list[Path]) -> tuple[set[str], set[str]]:
    """Gibt (Namen, relative Pfade) zurück, jeweils lowercase. .md-Dateien auch ohne Endung."""
    names: set[str] = set()
    paths: set[str] = set()
    for p in files:
        rel = p.relative_to(VAULT).as_posix().lower()
        names.add(p.name.lower())
        paths.add(rel)
        if p.suffix == ".md":
            names.add(p.stem.lower())
            paths.add(rel[:-3])
    return names, paths


def parse_target(raw: str) -> str:
    """'[[ziel#abschnitt|alias]]' -> 'ziel'. Behandelt auch '\\|' aus Markdown-Tabellen."""
    target = raw.split("|", 1)[0].rstrip("\\")
    return target.split("#", 1)[0].strip()


def check_links(path: Path, names: set[str], paths: set[str]) -> list[str]:
    errors = []
    text = CODE_RE.sub("", path.read_text(**UTF8))
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in LINK_RE.finditer(line):
            target = parse_target(m.group(1))
            if not target:
                continue
            key = target.lower()
            ok = key in paths if "/" in key else key in names
            if not ok:
                errors.append(f"{rel(path)}:{lineno}: Wikilink [[{target}]] zeigt auf keine Datei")
    return errors


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Minimaler Parser für 'key: value'-Zeilen. Kein YAML-Paket nötig."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    data = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "\t", "-")):
            key, _, value = line.partition(":")
            data[key.strip()] = value.strip().strip('"')
    return data


def check_frontmatter(path: Path) -> list[str]:
    fm = parse_frontmatter(path.read_text(**UTF8))
    folder = path.relative_to(VAULT).parent.as_posix()
    expected = next((t for t, r in RULES.items()
                     if folder == r["folder"] or folder.startswith(r["folder"] + "/")), None)
    if fm is None:
        return [f"{rel(path)}: Frontmatter fehlt" + (f" (type: {expected})" if expected else "")]
    typ = fm.get("type", "")
    errors = []
    if typ not in TYPES:
        errors.append(f"{rel(path)}: type='{typ}' ungültig, erlaubt: {', '.join(sorted(TYPES))}")
    if fm.get("status") and fm["status"] not in STATUS:
        errors.append(f"{rel(path)}: status='{fm['status']}' ungültig, erlaubt: {', '.join(sorted(STATUS))}")
    if typ != "moc" and path.name not in NO_UP and not fm.get("up"):
        errors.append(f"{rel(path)}: Pflichtfeld 'up' fehlt (übergeordnete Notiz / MOC)")
    if expected and typ != expected:
        errors.append(f"{rel(path)}: type ist '{typ}', erwartet '{expected}'")
    rules = RULES.get(typ)
    if not rules:
        return errors
    for field in rules["required"]:
        if not fm.get(field):
            errors.append(f"{rel(path)}: Pflichtfeld '{field}' fehlt oder ist leer")
    for field, allowed in rules["enums"].items():
        value = fm.get(field)
        if value and value not in allowed:
            errors.append(f"{rel(path)}: {field}='{value}' ungültig, erlaubt: {', '.join(sorted(allowed))}")
    return errors


def rel(path: Path) -> str:
    return path.relative_to(VAULT).as_posix()


def check_file(path: Path, names: set[str], paths: set[str]) -> list[str]:
    if path.suffix != ".md" or not path.exists():
        return []
    try:
        path.relative_to(VAULT)
    except ValueError:
        return []  # Datei außerhalb des Vaults
    if any(part in SKIP_DIRS for part in path.relative_to(VAULT).parts) or path.name in SKIP_FILES:
        return []
    return check_links(path, names, paths) + check_frontmatter(path)


def run_hook() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        print(f"vault_checks: Hook-Input ist kein gültiges JSON ({e})", file=sys.stderr)
        return 1  # nicht blockierend
    tool_input = payload.get("tool_input", {})
    file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not file_path:
        return 0
    names, paths = build_index(vault_files())
    errors = check_file(Path(file_path).resolve(), names, paths)
    if errors:
        print("vault_checks: Hard Check fehlgeschlagen. Bitte korrigieren:", file=sys.stderr)
        print("\n".join(errors), file=sys.stderr)
        return 2  # Exit 2 = Fehlermeldung geht zurück an Claude
    return 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8") # type: ignore
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true")
    group.add_argument("--file")
    group.add_argument("--hook", action="store_true")
    args = ap.parse_args()

    if args.hook:
        return run_hook()

    files = vault_files()
    names, paths = build_index(files)
    targets = [Path(args.file).resolve()] if args.file else files
    errors = [e for p in targets for e in check_file(p, names, paths)]
    checked = sum(1 for p in targets if p.suffix == ".md")
    if errors:
        print("\n".join(errors))
        print(f"\n✗ {len(errors)} Fehler in {checked} Dateien")
        return 1
    print(f"✓ {checked} Dateien geprüft, keine Fehler")
    return 0


if __name__ == "__main__":
    sys.exit(main())
