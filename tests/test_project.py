"""brain project init|adopt|doctor und das Gate-Skript der Projekt-Vorlage."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from brain import project, roles


def gate(root: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(root / ".agents" / "gate.py"), *args],
        input=stdin, capture_output=True, text=True, encoding="utf-8", cwd=root,
    )  # fmt: skip


def set_gate(root: Path, commands: list[str]) -> None:
    marker = root / ".gen-stack.json"
    data = json.loads(marker.read_text(encoding="utf-8"))
    data["gate"] = commands
    marker.write_text(json.dumps(data), encoding="utf-8")


def test_init_creates_baseline(tmp_path, run):
    target = tmp_path / "neu"
    code, out, _ = run("project", "init", str(target), "--stack", "python")
    assert code == 0 and "Stack: python" in out
    for rel in ("AGENTS.md", "CLAUDE.md", "STATE.md", ".gen-stack.json", ".agents/gate.py",
                ".claude/settings.json", ".githooks/pre-commit", ".agents/.gitignore",
                "docs/features/README.md", "docs/topologie.md", ".agents/roles/explorer.md",
                ".claude/agents/reviewer.md", ".github/agents/planner.agent.md"):  # fmt: skip
        assert (target / rel).exists(), rel
    assert not (target / "DESIGN.md").exists()
    marker = json.loads((target / ".gen-stack.json").read_text(encoding="utf-8"))
    assert marker["kind"] == "project" and marker["gate"] == project.STACKS["python"]
    agents = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert "{{" not in agents and "`uv run pytest -q`" in agents
    assert (target / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md"
    settings = json.loads((target / ".claude/settings.json").read_text(encoding="utf-8"))
    assert "Bash(git push:*)" in settings["permissions"]["ask"]
    assert "Read(./.env)" in settings["permissions"]["deny"]


def test_init_ui_adds_design(tmp_path):
    plan = project.scaffold(tmp_path / "web", stack="node", ui=True)
    assert "DESIGN.md" in plan.created and (tmp_path / "web" / "DESIGN.md").exists()


def test_adopt_is_dry_run_and_never_overwrites(tmp_path, run):
    repo = tmp_path / "alt"
    repo.mkdir()
    (repo / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text("meine Regeln", encoding="utf-8")

    code, out, _ = run("project", "adopt", str(repo))
    assert code == 0 and "Trockenlauf" in out and "Stack: python" in out
    assert not (repo / "STATE.md").exists()

    plan = project.scaffold(repo, apply=True)
    assert "AGENTS.md" in plan.skipped
    assert (repo / "AGENTS.md").read_text(encoding="utf-8") == "meine Regeln"
    assert (repo / "STATE.md").exists()


@pytest.mark.parametrize(
    ("files", "stack", "ui"),
    [
        ({"Cargo.toml": ""}, "rust", False),
        ({"go.mod": ""}, "go", False),
        ({"package.json": '{"dependencies": {"react": "19"}}'}, "node", True),
        ({"pyproject.toml": "", "package.json": "{}"}, "python", False),
        ({}, "andere", False),
    ],
)
def test_detection(tmp_path, files, stack, ui):
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    assert project.detect_stack(tmp_path) == stack
    assert project.detect_ui(tmp_path) is ui


def test_doctor(tmp_path, run):
    assert run("project", "doctor", str(tmp_path))[0] == 1
    project.scaffold(tmp_path, stack="python")
    code, out, _ = run("project", "doctor", str(tmp_path))
    assert code == 0, out
    assert "✓ erzeugte Agents aktuell" in out

    (tmp_path / ".agents/roles/explorer.md").write_text(
        (tmp_path / ".agents/roles/explorer.md").read_text(encoding="utf-8") + "\nNeu.\n",
        encoding="utf-8",
    )
    code, out, _ = run("project", "doctor", str(tmp_path))
    assert code == 1 and "brain roles apply" in out
    assert run("roles", "apply", str(tmp_path))[0] == 0
    assert run("project", "doctor", str(tmp_path))[0] == 0


def test_roles_list(tmp_path, run):
    project.scaffold(tmp_path, stack="andere")
    code, out, _ = run("roles", "list", str(tmp_path), "--json")
    assert code == 0
    assert {r["name"] for r in json.loads(out)} == {r.name for r in roles.builtin("projekt")}


# --- Gate-Skript -------------------------------------------------------------------
OK = f'"{sys.executable}" -c "print(1)"'
FAIL = f'"{sys.executable}" -c "import sys; print(\'kaputt\'); sys.exit(3)"'


def test_gate_all_green_and_red(tmp_path):
    project.scaffold(tmp_path, stack="andere")
    set_gate(tmp_path, [OK])
    assert gate(tmp_path, "--all").returncode == 0
    set_gate(tmp_path, [OK, FAIL])
    result = gate(tmp_path, "--all")
    assert result.returncode == 1 and "kaputt" in result.stderr and "Versuch 1/3" in result.stderr


def test_gate_escalates_after_max_attempts(tmp_path):
    project.scaffold(tmp_path, stack="andere")
    set_gate(tmp_path, [FAIL])
    for _ in range(2):
        gate(tmp_path, "--all")
    assert "an den Menschen eskalieren" in gate(tmp_path, "--all").stderr
    set_gate(tmp_path, [OK])
    assert gate(tmp_path, "--all").returncode == 0
    state = json.loads((tmp_path / ".agents/gate-state.json").read_text(encoding="utf-8"))
    assert state == {"fehlversuche": 0}


def test_gate_hook_only_on_commit_and_merge(tmp_path):
    project.scaffold(tmp_path, stack="andere")
    set_gate(tmp_path, [FAIL])
    status = '{"tool_input": {"command": "git status"}}'
    assert gate(tmp_path, "--hook", stdin=status).returncode == 0
    result = gate(tmp_path, "--hook", stdin='{"tool_input": {"command": "git commit -m x"}}')
    assert result.returncode == 2 and "blockiert `git commit`" in result.stderr
    assert gate(tmp_path, "--hook", stdin="kein json").returncode == 0


def test_gate_blocks_merge_without_verify(tmp_path):
    project.scaffold(tmp_path, stack="andere")
    set_gate(tmp_path, [OK])
    task = tmp_path / ".agents/evidence/bug-42"
    task.mkdir(parents=True)
    (task / "repro.md").write_text("rot", encoding="utf-8")
    merge = '{"tool_input": {"command": "git merge --no-ff feature"}}'
    result = gate(tmp_path, "--hook", stdin=merge)
    assert result.returncode == 2 and "bug-42" in result.stderr
    (task / "verify.md").write_text("grün", encoding="utf-8")
    assert gate(tmp_path, "--hook", stdin=merge).returncode == 0


def test_custom_gate_and_no_copilot(tmp_path, run):
    target = tmp_path / "paket"
    code, _, _ = run(
        "project",
        "init",
        str(target),
        "--stack",
        "python",
        "--no-copilot",
        "--gate",
        "python -m compileall -q src",
        "--gate",
        "python -c pass",
    )
    assert code == 0
    marker = json.loads((target / ".gen-stack.json").read_text(encoding="utf-8"))
    assert marker["gate"] == ["python -m compileall -q src", "python -c pass"]
    assert marker["copilot_agents"] is False
    assert not (target / ".github").exists()
    assert (target / ".claude/agents/explorer.md").exists()
    assert not (
        target / "scripts"
    ).exists()  # Gate liegt in .agents/, nicht im Paket-Ordner scripts/
    assert run("project", "doctor", str(target))[0] == 0
