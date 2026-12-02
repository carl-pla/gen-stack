"""Erzeugte Dateien aus ihren Quellen aktualisieren.

- Plugin-Agents `agents/*.md` aus `src/brain/roles/` (kontext: plugin)
- Skills aus `src/brain/skills/`: `skills/` (Claude-Plugin) und `.github/skills/`
  (Copilot im gen-stack-Repo)

Aufruf im Repo-Root: uv run python scripts/sync_agents.py
`tests/test_roles.py` und `tests/test_skills.py` prüfen den Gleichstand.
"""

from __future__ import annotations

from pathlib import Path

from brain import roles, setup, skillgen

REPO = Path(__file__).resolve().parent.parent
AGENTS = REPO / "agents"


def expected() -> dict[Path, str]:
    return {AGENTS / f"{r.name}.md": roles.render_claude(r) for r in roles.builtin("plugin")}


def main() -> int:
    for path, text in {**expected(), **skillgen.targets(REPO)}.items():
        if setup.write_generated(path, text):
            print(f"aktualisiert: {path.relative_to(REPO).as_posix()}")
    stale = {p.name for p in AGENTS.glob("*.md")} - {p.name for p in expected()}
    for name in sorted(stale):
        print(f"Warnung: agents/{name} hat keine Quelle in src/brain/roles/")
    for path in skillgen.stale(REPO):
        path.unlink()
        print(f"entfernt (keine Quelle mehr): {path.relative_to(REPO).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
