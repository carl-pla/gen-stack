"""Plugin-Agents (`agents/*.md`) aus `src/brain/roles/` (kontext: plugin) erzeugen.

Aufruf im Repo-Root: uv run python scripts/sync_agents.py
`tests/test_roles.py` prüft, dass `agents/` zur Quelle passt.
"""

from __future__ import annotations

from pathlib import Path

from brain import roles, setup

AGENTS = Path(__file__).resolve().parent.parent / "agents"


def expected() -> dict[Path, str]:
    return {AGENTS / f"{r.name}.md": roles.render_claude(r) for r in roles.builtin("plugin")}


def main() -> int:
    for path, text in expected().items():
        if setup.write_generated(path, text):
            print(f"aktualisiert: {path.name}")
    stale = {p.name for p in AGENTS.glob("*.md")} - {p.name for p in expected()}
    for name in sorted(stale):
        print(f"Warnung: agents/{name} hat keine Quelle in src/brain/roles/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
