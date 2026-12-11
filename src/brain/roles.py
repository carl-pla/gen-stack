"""Rollen: tool-neutrale Quelle (`.agents/roles/*.md`) -> Claude Code und Copilot (ADR 02).

Schreibt nicht selbst, sondern über `setup.write_generated` (nur Dateien mit Generiert-Hinweis).

Format einer Rolle: Frontmatter mit name, description, model, tools (kommagetrennt), scope, kontext
(projekt | plugin) und optional skills; darunter der Prompt.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from brain import setup
from brain.vault import BrainError, parse_frontmatter, split_frontmatter

ROLES_DIR = Path(".agents") / "roles"
CLAUDE_DIR = Path(".claude") / "agents"
COPILOT_DIR = Path(".github") / "agents"
MARK = "generiert von brain roles apply"
REQUIRED = ("name", "description", "model", "tools", "scope")
KONTEXTE = ("projekt", "plugin")


@dataclass(frozen=True)
class Role:
    name: str
    description: str
    model: str
    tools: tuple[str, ...]
    scope: str
    kontext: str
    skills: tuple[str, ...]
    body: str
    quelle: str


def _csv(value: str) -> tuple[str, ...]:
    return tuple(v.strip() for v in value.replace("\n", ",").split(",") if v.strip())


def parse(text: str, quelle: str) -> Role:
    data = parse_frontmatter(text)
    missing = [k for k in REQUIRED if not data.get(k)]
    if missing:
        raise BrainError(f"{quelle}: Pflichtfelder fehlen: {', '.join(missing)}", 2)
    kontext = data.get("kontext", "projekt")
    if kontext not in KONTEXTE:
        raise BrainError(f"{quelle}: kontext muss {' | '.join(KONTEXTE)} sein", 2)
    if Path(quelle).stem != data["name"]:
        raise BrainError(f"{quelle}: Dateiname muss {data['name']}.md heißen", 2)
    _, body = split_frontmatter(text)
    return Role(
        name=data["name"],
        description=data["description"],
        model=data["model"],
        tools=_csv(data["tools"]),
        scope=data["scope"],
        kontext=kontext,
        skills=_csv(data.get("skills", "")),
        body=body.strip("\n"),
        quelle=quelle,
    )


def builtin_dir() -> Path:
    return Path(str(resources.files("brain").joinpath("roles")))


def builtin(kontext: str | None = None) -> list[Role]:
    """Mitgelieferte Rollen aus dem Paket (optional nur ein Kontext)."""
    roles = [
        parse(p.read_text(encoding="utf-8"), f"src/brain/roles/{p.name}")
        for p in sorted(builtin_dir().glob("*.md"))
    ]
    return [r for r in roles if kontext is None or r.kontext == kontext]


def load_dir(directory: Path) -> list[Role]:
    if not directory.is_dir():
        raise BrainError(f"{directory} fehlt", 1)
    return [
        parse(p.read_text(encoding="utf-8"), f"{ROLES_DIR.as_posix()}/{p.name}")
        for p in sorted(directory.glob("*.md"))
    ]


def _header(role: Role) -> str:
    return f"<!-- {MARK} aus {role.quelle}: dort bearbeiten, nicht hier -->"


def render_claude(role: Role) -> str:
    lines = [
        "---",
        f"name: {role.name}",
        f"description: {role.description}",
        f"tools: {', '.join(role.tools)}",
        f"model: {role.model}",
    ]
    if role.skills:
        lines += ["skills:", *[f"  - {s}" for s in role.skills]]
    lines += ["---", _header(role), "", role.body, "", "## Scope", role.scope, ""]
    return "\n".join(lines)


def render_copilot(role: Role) -> str:
    """Copilot-Custom-Agent. Tool-Namen unterscheiden sich, deshalb nur als Text."""
    return "\n".join(
        [
            "---",
            f"description: {role.description}",
            "---",
            _header(role),
            "",
            role.body,
            "",
            "## Scope",
            role.scope,
            "",
            f"Erlaubte Werkzeuge (Claude-Namen): {', '.join(role.tools)}",
            "",
        ]
    )


def copilot_enabled(project: Path) -> bool:
    """Copilot-Agents erzeugen? `.synapse.json` -> "copilot_agents", Standard: ja."""
    for name in (".synapse.json", ".gen-stack.json"):  # zweiter Name: alter Produktname
        try:
            data = json.loads((project / name).read_text(encoding="utf-8"))
            break
        except (OSError, ValueError):
            continue
    else:
        return True
    return bool(data.get("copilot_agents", True))


def targets(project: Path, roles: list[Role], *, copilot: bool | None = None) -> dict[Path, str]:
    copilot = copilot_enabled(project) if copilot is None else copilot
    out: dict[Path, str] = {}
    for role in roles:
        out[project / CLAUDE_DIR / f"{role.name}.md"] = render_claude(role)
        if copilot:
            out[project / COPILOT_DIR / f"{role.name}.agent.md"] = render_copilot(role)
    return out


def drift(files: dict[Path, str]) -> list[Path]:
    """Erzeugte Dateien, die fehlen oder nicht zur Quelle passen."""
    return [
        p for p, text in files.items()
        if not p.exists() or p.read_text(encoding="utf-8") != text
    ]  # fmt: skip


def apply(project: Path) -> tuple[list[Path], list[Path]]:
    """Rollen des Projekts rendern. -> (geschrieben, übersprungen weil von Hand angelegt)."""
    project = project.expanduser().resolve()
    files = targets(project, load_dir(project / ROLES_DIR))
    written, foreign = [], []
    for path, text in files.items():
        if path.exists() and MARK not in path.read_text(encoding="utf-8"):
            foreign.append(path)
        elif setup.write_generated(path, text):
            written.append(path)
    return written, foreign
