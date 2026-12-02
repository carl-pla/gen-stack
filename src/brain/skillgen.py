"""Skills: eine Quelle (`src/brain/skills/<name>/SKILL.md`) für Claude Code und GitHub Copilot.

- `plugin`: `skills/<name>/SKILL.md` im Plugin (Claude Code), Befehle heißen `/gen-stack:<name>`.
- `repo`: `.github/skills/<name>/SKILL.md` im gen-stack-Repo. Wer das Repo in VS Code öffnet, hat in
  Copilot `/setup`, `/intro` und `/hilfe`, ganz ohne Claude Code.

Nur Frontmatter-Felder, die beide Clients kennen (name, description, argument-hint,
disable-model-invocation), dazu `ziele` (wird beim Erzeugen entfernt). Platzhalter im Text:
`{{CMD}}` (Befehlspräfix) und `{{ROOT}}` (wo das gen-stack-Verzeichnis liegt).
Erzeugt wird von `scripts/sync_agents.py`, `tests/test_skills.py` prüft den Gleichstand.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from brain.vault import BrainError, parse_frontmatter

ZIELE = ("plugin", "repo")
MARK = "generiert aus src/brain/skills/"
MAX_DESCRIPTION = 1024  # Grenze in VS Code
CMD = {"plugin": "/gen-stack:", "repo": "/"}
ROOT = {
    "plugin": "das Plugin-Root (zwei Ebenen über dem Ordner dieser SKILL.md)",
    "repo": "der geöffnete Workspace, also dein gen-stack-Klon (mit `pyproject.toml`)",
}
DIRS = {"plugin": Path("skills"), "repo": Path(".github") / "skills"}
# Konstrukte, die nur ein Client kennt (ADR 16 im software-plugin)
VERBOTEN = (("$ARGUMENTS", "Claude-Platzhalter"), ("allowed-tools", "Claude-Feld"),
            ("!`", "vorberechneter Befehl"))  # fmt: skip


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    ziele: tuple[str, ...]
    text: str
    quelle: str


def _split(text: str) -> tuple[list[str], str]:
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", text.replace("\r\n", "\n"), re.S)
    if not match:
        raise BrainError("Frontmatter fehlt", 2)
    return match.group(1).splitlines(), match.group(2)


def parse(text: str, quelle: str) -> Skill:
    data = parse_frontmatter(text)
    for key in ("name", "description"):
        if not data.get(key):
            raise BrainError(f"{quelle}: Pflichtfeld {key} fehlt", 2)
    if Path(quelle).parent.name != data["name"]:
        raise BrainError(f"{quelle}: Ordnername muss {data['name']} heißen", 2)
    if str(data.get("disable-model-invocation")).lower() != "true":
        raise BrainError(f"{quelle}: disable-model-invocation: true fehlt (keine Grundlast)", 2)
    ziele = tuple(z.strip() for z in str(data.get("ziele", "plugin")).split(",") if z.strip())
    if not ziele or set(ziele) - set(ZIELE):
        raise BrainError(f"{quelle}: ziele muss aus {', '.join(ZIELE)} bestehen", 2)
    if len(data["description"]) > MAX_DESCRIPTION:
        raise BrainError(f"{quelle}: description länger als {MAX_DESCRIPTION} Zeichen", 2)
    for needle, why in VERBOTEN:
        if needle in text:
            raise BrainError(f"{quelle}: {needle!r} ({why}) geht nicht in Copilot", 2)
    return Skill(data["name"], data["description"], ziele, text, quelle)


def source_dir() -> Path:
    return Path(str(resources.files("brain").joinpath("skills")))


def builtin() -> list[Skill]:
    return [
        parse(p.read_text(encoding="utf-8"), f"src/brain/skills/{p.parent.name}/SKILL.md")
        for p in sorted(source_dir().glob("*/SKILL.md"))
    ]


def render(skill: Skill, ziel: str) -> str:
    """Quelle -> SKILL.md: `ziele` raus, Platzhalter ersetzt, Generiert-Hinweis oben."""
    lines, body = _split(skill.text)
    lines = [ln for ln in lines if not ln.startswith("ziele:")]
    header = f"<!-- {MARK}{skill.name}/SKILL.md: dort bearbeiten, nicht hier -->"
    text = "\n".join(["---", *lines, "---", header, "", body.lstrip("\n")])
    return text.replace("{{CMD}}", CMD[ziel]).replace("{{ROOT}}", ROOT[ziel])


def targets(repo: Path) -> dict[Path, str]:
    """Alle erzeugten Dateien im gen-stack-Repo: Pfad -> Inhalt."""
    return {
        repo / DIRS[ziel] / s.name / "SKILL.md": render(s, ziel)
        for s in builtin()
        for ziel in s.ziele
    }


def stale(repo: Path) -> list[Path]:
    """Erzeugte SKILL.md ohne Quelle (z. B. nach Umbenennen)."""
    expected = set(targets(repo))
    return sorted(
        p
        for d in DIRS.values()
        for p in (repo / d).glob("*/SKILL.md")
        if p not in expected and MARK in p.read_text(encoding="utf-8")
    )
