"""Tokens nie sichtbar, doctor findet fehlende Einrichtung."""

from __future__ import annotations

import pytest

from brain import doctor, secrets
from brain import policy as pol
from brain.vault import BrainError


class FakeKeyring:
    def __init__(self):
        self.store: dict[tuple[str, str], str] = {}

    def get_password(self, service, name):
        return self.store.get((service, name))

    def set_password(self, service, name, value):
        self.store[(service, name)] = value

    def delete_password(self, service, name):
        del self.store[(service, name)]


@pytest.fixture
def kr(monkeypatch):
    fake = FakeKeyring()
    monkeypatch.setattr(secrets, "_keyring", lambda: fake)
    monkeypatch.delenv("BRAIN_GITLAB_TOKEN", raising=False)
    return fake


def test_set_get_where_delete(kr):
    assert secrets.get("gitlab") is None and secrets.where("gitlab") is None
    secrets.set_("gitlab", "  geheim  ")
    assert secrets.get("gitlab") == "geheim"
    assert secrets.where("gitlab") == "schlüsselbund"
    assert secrets.delete("gitlab") and secrets.get("gitlab") is None


def test_env_wins(kr, monkeypatch):
    secrets.set_("gitlab", "aus-keyring")
    monkeypatch.setenv("BRAIN_GITLAB_TOKEN", "aus-env")
    assert secrets.get("gitlab") == "aus-env" and secrets.where("gitlab") == "env"


def test_require_names_the_command(kr):
    with pytest.raises(BrainError, match="brain secret set gitlab"):
        secrets.require("gitlab")


def test_invalid_name_and_empty_value(kr):
    with pytest.raises(BrainError):
        secrets.get("../x")
    with pytest.raises(BrainError):
        secrets.set_("gitlab", "   ")


def test_without_keyring(monkeypatch):
    monkeypatch.setattr(secrets, "_keyring", lambda: None)
    monkeypatch.delenv("BRAIN_GITLAB_TOKEN", raising=False)
    assert secrets.get("gitlab") is None
    with pytest.raises(BrainError, match="BRAIN_GITLAB_TOKEN"):
        secrets.set_("gitlab", "x")


def test_secret_status_never_prints_value(kr, capsys):
    from brain import cli

    secrets.set_("gitlab", "supergeheim")
    assert cli.main(["secret", "status", "gitlab"]) == 0
    out = capsys.readouterr().out
    assert "gitlab" in out and "supergeheim" not in out


def test_doctor_without_policy_fails():
    checks = doctor.run(pol.Policy())
    assert any(c.status == doctor.FEHLER and "policy.toml" in c.text for c in checks)


def test_doctor_reports_missing_mcp_json(tmp_path):
    (tmp_path / "AGENTS.md").write_text("x", encoding="utf-8")
    (tmp_path / "00_Inbox").mkdir()
    policy = pol.from_dict({"vault": str(tmp_path)}, quelle=tmp_path / "policy.toml")
    checks = doctor.run(policy)
    bad = [c for c in checks if c.status == doctor.FEHLER]
    assert any("mcp.json" in c.text and c.hinweis == "brain policy apply" for c in bad)
    (tmp_path / ".vscode").mkdir()
    (tmp_path / ".vscode" / "mcp.json").write_text('{"servers": {"brain": {}}}', encoding="utf-8")
    assert any(c.status == doctor.OK and "mcp.json" in c.text for c in doctor.run(policy))


def test_doctor_m365_needs_ids(tmp_path):
    policy = pol.from_dict({"m365": {"aktiv": True}}, quelle=tmp_path / "p.toml")
    assert any("Tenant" in c.text for c in doctor.check_m365(policy))
