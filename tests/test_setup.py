"""Einrichtung: Vault aus der Vorlage, Policy schreiben, Rechte anwenden."""

from __future__ import annotations

import json
import subprocess
import sys
import tomllib

from brain import policy as pol
from brain import setup


def test_setup_vault_creates_template(tmp_path, run):
    target = tmp_path / "mein-vault"
    code, _out, _ = run("setup", "vault", str(target), "--name", "Alex")
    assert code == 0
    for rel in ("AGENTS.md", "CLAUDE.md", ".synapse.json", ".gitignore", "Home.md",
                ".github/copilot-instructions.md", ".vscode/settings.json",
                "scripts/vault_checks.py", "02_Bereiche/Netzwerk/Personen/.gitkeep"):  # fmt: skip
        assert (target / rel).exists(), rel
    agents = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert "Alex" in agents and "{{" not in agents
    assert (target / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md"


def test_setup_vault_never_overwrites(tmp_path):
    target = tmp_path / "v"
    target.mkdir()
    (target / "Home.md").write_text("meins", encoding="utf-8")
    created, skipped = setup.setup_vault(target, "Alex")
    assert "Home.md" in skipped and "Home.md" not in created
    assert (target / "Home.md").read_text(encoding="utf-8") == "meins"


def test_setup_vault_dry_run_does_not_create_target(tmp_path, run):
    target = tmp_path / "v"
    code, out, err = run("setup", "vault", str(target), "--dry-run", "--json")
    assert code == 0, err
    data = json.loads(out)
    assert data["trockenlauf"] is True
    assert "Home.md" in data["wuerde_anlegen"]
    assert data["uebersprungen"] == []
    assert not target.exists()


def test_setup_vault_dry_run_shows_existing_without_writing(tmp_path, run):
    target = tmp_path / "v"
    target.mkdir()
    (target / "Home.md").write_text("meins", encoding="utf-8")
    code, out, err = run("setup", "vault", str(target), "--dry-run")
    assert code == 0, err
    assert "Trockenlauf" in out and "Home.md" in out and "AGENTS.md" in out
    assert sorted(p.name for p in target.iterdir()) == ["Home.md"]
    assert (target / "Home.md").read_text(encoding="utf-8") == "meins"


def test_setup_vault_preview_matches_subsequent_creation(tmp_path, run):
    target = tmp_path / "v"
    target.mkdir()
    (target / "Home.md").write_text("meins", encoding="utf-8")
    code, out, err = run("setup", "vault", str(target), "--dry-run", "--json")
    assert code == 0, err
    preview = json.loads(out)
    code, out, err = run("setup", "vault", str(target), "--json")
    assert code == 0, err
    actual = json.loads(out)
    assert preview["wuerde_anlegen"] == actual["angelegt"]
    assert preview["uebersprungen"] == actual["uebersprungen"]
    assert "Home.md" in actual["uebersprungen"]
    assert (target / "Home.md").read_text(encoding="utf-8") == "meins"


def test_setup_vault_dry_run_rejects_file_target(tmp_path, run):
    target = tmp_path / "not-a-directory"
    target.write_text("unchanged", encoding="utf-8")
    code, _, err = run("setup", "vault", str(target), "--dry-run")
    assert code == 2 and "kein Ordner" in err
    assert target.read_text(encoding="utf-8") == "unchanged"


def test_fresh_vault_passes_vault_checks(tmp_path):
    target = tmp_path / "v"
    setup.setup_vault(target, "Alex")
    result = subprocess.run(
        [sys.executable, str(target / "scripts" / "vault_checks.py"), "--all"],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )  # fmt: skip
    assert result.returncode == 0, result.stdout + result.stderr


def test_policy_init_show_apply(tmp_path, run, policy_file):
    policy_file.unlink()
    target = tmp_path / "v"
    setup.setup_vault(target, "Alex")
    code, _, err = run("policy", "init", "--vault", str(target), "--modus", "aus",
                       "--gesperrt", "02_Bereiche/Privat", "--no-web")  # fmt: skip
    assert code == 0, err
    data = tomllib.loads(policy_file.read_text(encoding="utf-8"))
    assert data["schreiben"]["modus"] == "aus"
    assert data["lesen"]["gesperrt"] == ["Passwörter", "02_Bereiche/Privat"]

    # zweites init ohne --force verweigert
    assert run("policy", "init", "--vault", str(target))[0] == 1

    code, out, _ = run("policy", "show")
    assert "Schreibmodus: **aus**" in out

    assert run("policy", "apply")[0] == 0
    settings = json.loads((target / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
    assert "Bash(brain inbox add:*)" in settings["permissions"]["deny"]
    assert settings["env"]["BRAIN_PATH"]
    mcp = json.loads((target / ".vscode" / "mcp.json").read_text(encoding="utf-8"))
    assert mcp["servers"]["brain"]["args"] == ["mcp"]
    agents = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert setup.MARKER_START in agents and "Schreibmodus: **aus**" in agents

    # Policy ändern (--edit) und erneut anwenden: Abschnitt ersetzt, nicht verdoppelt
    assert run("policy", "init", "--edit", "--modus", "einsortieren")[0] == 0
    assert run("policy", "apply")[0] == 0
    agents = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert agents.count(setup.MARKER_START) == 1
    assert "Schreibmodus: **einsortieren**" in agents
    settings = json.loads((target / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
    assert "Bash(brain move:*)" in settings["permissions"]["ask"]
    assert "Bash(brain move:*)" not in settings["permissions"]["deny"]


def test_apply_keeps_foreign_rules(tmp_path, policy_file):
    target = tmp_path / "v"
    setup.setup_vault(target, "Alex")
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({
        "env": {"FIRMA": "1"},
        "permissions": {"deny": ["WebFetch", "Bash(rm:*)"], "allow": ["Bash(brain move:*)"]},
        "hooks": {"PreToolUse": []},
    }), encoding="utf-8")  # fmt: skip
    policy = pol.from_dict(
        {"vault": str(target), "schreiben": {"modus": "aus"}}, quelle=policy_file
    )
    setup.apply(policy, settings_file=settings_file)
    merged = json.loads(settings_file.read_text(encoding="utf-8"))
    assert merged["env"]["FIRMA"] == "1" and "hooks" in merged
    assert "Bash(rm:*)" in merged["permissions"]["deny"]
    assert "Bash(brain move:*)" not in merged["permissions"]["allow"]  # alte verwaltete Regel weg
    assert merged["permissions"]["deny"].count("WebFetch") == 1
    assert list(tmp_path.glob("settings.json.*.bak"))


def test_dump_toml_roundtrip():
    p = pol.from_dict({"vault": 'C:\\x "y"', "lesen": {"gesperrt": ["A", "Ä/B"]},
                       "m365": {"aktiv": True, "client_id": "abc"}})  # fmt: skip
    again = pol.from_dict(tomllib.loads(setup.dump_toml(p)))
    assert pol.to_dict(again) == pol.to_dict(p)


def test_legacy_rights_marker_is_replaced():
    old = "x\n<!-- gen-stack:rechte:start -->\nalt\n<!-- gen-stack:rechte:ende -->\ny\n"
    new = setup._replace_block(old, "neu")
    assert "gen-stack" not in new and "neu" in new and "alt" not in new
    assert new.startswith("x\n") and new.rstrip().endswith("y")


def test_legacy_config_dir_is_read_until_new_exists(tmp_path, monkeypatch):
    from brain import policy

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr(policy.sys, "platform", "linux")
    assert policy.config_dir() == tmp_path / "synapse"
    (tmp_path / "gen-stack").mkdir()
    assert policy.config_dir() == tmp_path / "gen-stack"
    (tmp_path / "synapse").mkdir()
    assert policy.config_dir() == tmp_path / "synapse"
