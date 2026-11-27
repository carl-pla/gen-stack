"""Mini-Vault nach dem 2brain-Schema. Tests laufen nie gegen den echten Vault."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path

import pytest

from brain.cli import main

NFD_PERSON = unicodedata.normalize("NFD", "Jörg Müller")

FILES = {
    "Home.md": "---\ntype: moc\n---\n\n# Home\n\n[[MOC Projekte]]\n",
    "99_Meta/MOCs/MOC Projekte.md": (
        "---\ntype: moc\nstatus: aktiv\n---\n\n- [[Projekt Alpha]] - erstes Projekt\n"
    ),
    "01_Projekte/Projekt Alpha.md": (
        "---\n"
        "type: projekt\n"
        "status: aktiv\n"
        "tags: [ki, business]\n"
        'up: "[[MOC Projekte]]"\n'
        'related: ["[[Konzept Beta]]", "[[Fehlt]]"]\n'
        "---\n\n"
        "Mit [[Jörg Müller]] besprochen. Visum beantragen.\n\n"
        "```\n[[Code Link]]\n```\n"
    ),
    "03_Wissen/Konzepte/Konzept Beta.md": (
        "---\n"
        "type: wissen\n"
        "status: aktiv\n"
        'up: "[[MOC Projekte]]"\n'
        "related:\n"
        '  - "[[Projekt Alpha]]"\n'
        "---\n\n"
        "Ein Konzept über Emergenz.\n"
    ),
    f"02_Bereiche/Netzwerk/Personen/{NFD_PERSON}.md": (
        '---\ntype: person\nstatus: aktiv\nup: "[[MOC Netzwerk]]"\n---\n\n'
        "Arbeitet an [[Projekt Alpha]]. Hilft beim Visum.\n"
    ),
    "Passwörter/Geheim.md": "Visum PIN 1234\n",
    "05_Journal/Notiz.md": "---\ntype: journal\n---\n\nJournal-Notiz\n",
    "04_Archiv/Notiz.md": "---\ntype: projekt\nstatus: archiviert\n---\n\nAlte Notiz\n",
    "00_Inbox/README.md": "# Inbox\n",
}


@pytest.fixture(autouse=True)
def policy_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Jeder Test bekommt eine eigene Policy (nie die echte des Users). Standard: einsortieren."""
    path = tmp_path / "config" / "policy.toml"
    path.parent.mkdir(parents=True)
    path.write_text('[schreiben]\nmodus = "einsortieren"\n', encoding="utf-8")
    monkeypatch.setenv("BRAIN_POLICY", str(path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv("GENSTACK_GRAPH_TOKEN", raising=False)
    return path


@pytest.fixture
def set_policy(policy_file: Path):
    """Policy für einen Test setzen, z. B. set_policy(MODE.format("aus"))."""

    def _set(toml: str) -> Path:
        policy_file.write_text(toml, encoding="utf-8")
        return policy_file

    return _set


@pytest.fixture
def vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "2brain"
    for name, content in FILES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    monkeypatch.setenv("BRAIN_PATH", str(root))
    return root


@pytest.fixture
def run(capsys: pytest.CaptureFixture[str]):
    """CLI aufrufen -> (exit_code, stdout, stderr)."""

    def _run(*argv: str) -> tuple[int, str, str]:
        code = main(list(argv))
        out, err = capsys.readouterr()
        return code, out, err

    return _run


@pytest.fixture
def run_json(run):
    def _run(*argv: str):
        code, out, err = run(*argv, "--json")
        return code, json.loads(out) if out else None, err

    return _run
