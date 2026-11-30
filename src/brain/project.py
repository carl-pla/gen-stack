"""Software-Projekte mit der gen-stack-Baseline aufsetzen (init), anpassen (adopt), prüfen (doctor).

Schreibt nicht selbst: Vorlagen über `setup.render_template` (nur neue Dateien), Rollen über
`roles.apply`. Stack-Erkennung und Gate-Vorschlag sind deterministisch (ADR 04). Das Urteil, was ein
bestehendes Repo wirklich braucht, trifft der Skill `projekt adopt` mit dem Explorer.
"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from brain import roles, setup
from brain.vault import BrainError

STACKS: dict[str, list[str]] = {
    "python": ["uv run ruff check", "uv run pytest -q"],
    "node": ["npm run lint --if-present", "npm test --if-present"],
    "rust": ["cargo clippy --all-targets -- -D warnings", "cargo test"],
    "go": ["go vet ./...", "go test ./..."],
    "andere": [],
}
MARKERS = (  # Reihenfolge = Priorität bei Mischprojekten
    ("Cargo.toml", "rust"),
    ("go.mod", "go"),
    ("pyproject.toml", "python"),
    ("requirements.txt", "python"),
    ("package.json", "node"),
)
UI_HINTS = ("react", "vue", "svelte", "next", "@angular/core", "solid-js", "astro")
UI_ONLY = frozenset({"DESIGN.md"})


@dataclass
class Plan:
    target: Path
    stack: str
    gate: list[str]
    ui: bool
    created: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def detect_stack(target: Path) -> str:
    for marker, stack in MARKERS:
        if (target / marker).exists():
            return stack
    return "andere"


def detect_ui(target: Path) -> bool:
    pkg = target / "package.json"
    if not pkg.exists():
        return False
    try:
        data = json.loads(pkg.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
    return any(d in deps for d in UI_HINTS)


def _values(
    target: Path, stack: str, gate: list[str], today: dt.date, copilot: bool
) -> dict[str, str]:
    liste = "\n".join(f"- `{c}`" for c in gate) or "- (noch keins, in `.gen-stack.json` eintragen)"
    return {
        "{{PROJEKT}}": target.name,
        "{{DATUM}}": today.isoformat(),
        "{{STACK}}": stack,
        "{{GATE_JSON}}": json.dumps(gate, ensure_ascii=False),
        "{{GATE_LISTE}}": liste,
        "{{COPILOT}}": "true" if copilot else "false",
    }


def _role_files() -> dict[str, Path]:
    src = roles.builtin_dir()
    return {
        f"{roles.ROLES_DIR.as_posix()}/{r.name}.md": src / f"{r.name}.md"
        for r in roles.builtin("projekt")
    }


def scaffold(
    target: Path,
    *,
    stack: str | None = None,
    ui: bool | None = None,
    gate: list[str] | None = None,
    copilot: bool = True,
    apply: bool = True,
    today: dt.date | None = None,
) -> Plan:
    """Baseline nach `target` legen (nur fehlende Dateien). `apply=False`: Trockenlauf.

    `gate`: eigene Gate-Befehle statt der Stack-Standards. `copilot=False`: keine `.github/agents/`.
    """
    target = target.expanduser().resolve()
    if target.exists() and not target.is_dir():
        raise BrainError(f"{target} ist kein Ordner", 2)
    stack = stack or detect_stack(target)
    if stack not in STACKS:
        raise BrainError(f"Unbekannter Stack '{stack}'. Möglich: {', '.join(STACKS)}", 2)
    ui = detect_ui(target) if ui is None else ui
    gate = list(gate) if gate else STACKS[stack]
    plan = Plan(target, stack, gate, ui)
    plan.created, plan.skipped = setup.render_template(
        "project",
        target,
        _values(target, stack, gate, today or dt.date.today(), copilot),
        skip=set() if ui else UI_ONLY,
        extra=_role_files(),
        apply=apply,
    )
    if apply:
        roles.apply(target)
    return plan


# --- doctor ----------------------------------------------------------------------
def _git_hooks_path(target: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "config", "core.hooksPath"],
            cwd=target,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return proc.stdout.strip() or None


def doctor(target: Path) -> list[tuple[bool, str]]:
    """Baseline prüfen. -> [(ok, Meldung)]"""
    target = target.expanduser().resolve()
    checks: list[tuple[bool, str]] = []
    marker = target / ".gen-stack.json"
    config: dict = {}
    if marker.exists():
        try:
            config = json.loads(marker.read_text(encoding="utf-8"))
        except ValueError:
            checks.append((False, ".gen-stack.json ist kein gültiges JSON"))
    is_project = config.get("kind") == "project"
    checks.append((is_project, ".gen-stack.json mit kind=project"))
    if not is_project:
        return checks
    for rel in ("AGENTS.md", "CLAUDE.md", "STATE.md", ".agents/gate.py", ".claude/settings.json"):
        checks.append(((target / rel).exists(), rel))
    checks.append((bool(config.get("gate")), "Gate-Befehle in .gen-stack.json"))
    try:
        project_roles = roles.load_dir(target / roles.ROLES_DIR)
        stale = roles.drift(roles.targets(target, project_roles))
        checks.append((bool(project_roles), f"{len(project_roles)} Rollen in .agents/roles/"))
        checks.append((not stale, "erzeugte Agents aktuell" if not stale else
                       f"{len(stale)} erzeugte Agents veraltet → brain roles apply"))  # fmt: skip
    except BrainError as e:
        checks.append((False, str(e)))
    settings = target / ".claude" / "settings.json"
    if settings.exists():
        text = settings.read_text(encoding="utf-8")
        checks.append(("gate.py" in text, "Gate-Hook in .claude/settings.json"))
        checks.append(('"Bash(git push:*)"' in text, "git push braucht Freigabe (ask)"))
    if (target / ".git").exists():
        hooks = _git_hooks_path(target)
        checks.append((hooks == ".githooks",
                       "Git-Hooks aktiv" if hooks == ".githooks" else
                       "Git-Hooks aus → git config core.hooksPath .githooks"))  # fmt: skip
    if detect_ui(target):
        checks.append(((target / "DESIGN.md").exists(), "DESIGN.md (UI-Projekt)"))
    return checks
