"""Nur `inbox add`, `move --apply` und `set --apply` dürfen schreiben."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src" / "brain"
# inbox.py, sort.py: Vault · setup.py: Vorlage, Policy, Settings
# m365/auth.py: nur der Ordner für den Token-Cache
# devops_export.py: nur neue Dateien unter [azdevops] export_ordner (Policy devops_export)
WRITERS = {"inbox.py", "sort.py", "setup.py", "auth.py", "devops_export.py"}
WRITE_METHODS = {
    "write_text",
    "write_bytes",
    "mkdir",
    "unlink",
    "rmdir",
    "rename",
    "touch",
    "symlink_to",
    "hardlink_to",
    "rmtree",
    "remove",
    "makedirs",
}


def snapshot(root: Path) -> dict[str, tuple[int, int]]:
    return {
        p.relative_to(root).as_posix(): (p.stat().st_mtime_ns, p.stat().st_size)
        for p in root.rglob("*")
    }


@pytest.mark.parametrize(
    "argv",
    [
        ["search", "visum"],
        ["search", "a", "--json"],
        ["read", "Projekt Alpha"],
        ["read", "Notiz"],
        ["related", "Projekt Alpha", "--json"],
        ["move", "Notiz", "03_Wissen/Konzepte"],
        ["set", "Notiz", "type=wissen"],
    ],
)
def test_read_commands_change_nothing(vault, run, argv):
    before = snapshot(vault)
    run(*argv)
    assert snapshot(vault) == before


def write_calls(source: str) -> list[str]:
    """Findet Schreibaufrufe: Pfad-/os-Methoden und open() mit Schreibmodus."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name in WRITE_METHODS:
            found.append(f"{name}:{node.lineno}")
        elif name == "open":
            mode_pos = 0 if isinstance(func, ast.Attribute) else 1
            mode = next((k.value for k in node.keywords if k.arg == "mode"), None)
            if mode is None and len(node.args) > mode_pos:
                mode = node.args[mode_pos]
            if isinstance(mode, ast.Constant) and any(c in str(mode.value) for c in "wax+"):
                found.append(f"open:{node.lineno}")
    return found


def test_detector_finds_writes():
    code = "p.write_text('x')\nopen(f, 'w')\np.open(mode='a')\np.open('r')\nopen(f)\n"
    assert write_calls(code) == ["write_text:1", "open:2", "open:3"]


def test_only_inbox_writes():
    offenders = {
        f.name: calls
        for f in SRC.rglob("*.py")
        if "templates" not in f.parts
        if f.name not in WRITERS and (calls := write_calls(f.read_text(encoding="utf-8")))
    }
    assert offenders == {}, f"Schreibzugriffe außerhalb von {WRITERS}: {offenders}"
