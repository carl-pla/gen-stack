"""Skills: eine Quelle, zwei Clients. Nur per Slash-Befehl, nur Konstrukte, die beide kennen."""

from __future__ import annotations

from pathlib import Path

import pytest

from brain import skillgen
from brain.vault import BrainError, parse_frontmatter

REPO = Path(__file__).resolve().parent.parent
SOURCES = skillgen.builtin()


def test_generated_files_match_sources():
    stale = [
        p.relative_to(REPO).as_posix()
        for p, text in skillgen.targets(REPO).items()
        if not p.exists() or p.read_text(encoding="utf-8") != text
    ]
    assert not stale, f"veraltet, bitte scripts/sync_agents.py ausführen: {stale}"
    assert not skillgen.stale(REPO)


@pytest.mark.parametrize("path", sorted(skillgen.targets(REPO)), ids=lambda p: p.parent.name)
def test_generated_skill_is_user_invoked_only(path):
    text = path.read_text(encoding="utf-8")
    data = parse_frontmatter(text)
    assert data.get("name") == path.parent.name
    assert data.get("disable-model-invocation") == "true", (
        "sonst lädt jede Sitzung die Beschreibung"
    )
    assert "ziele" not in data and "{{" not in text


def test_setup_intro_hilfe_exist_for_copilot():
    names = {s.name for s in SOURCES if "repo" in s.ziele}
    assert {"setup", "intro", "hilfe"} <= names


def test_setup_requires_preview_and_confirmation_for_existing_vault():
    skill = next(s for s in SOURCES if s.name == "setup")
    assert "brain setup vault" in skill.text and "--dry-run" in skill.text
    assert "Bestehende Struktur beibehalten" in skill.text
    assert "vor dem tatsächlichen Anlegen ausdrücklich" in skill.text
    assert "nicht automatisch unterstützt" in skill.text


def test_uebersicht_skill_is_available_and_marks_shared_brain_as_proposed():
    skill = next(s for s in SOURCES if s.name == "uebersicht")
    assert set(skill.ziele) == {"plugin", "repo"}
    assert "docs/uebersicht.html" in skill.text
    assert "Architekturvorschlag" in skill.text
    assert "Vermittlungsdienst" in skill.text and "nicht implementiert" in skill.text
    assert "/gen-stack:uebersicht" in skillgen.render(skill, "plugin")


def test_hilfe_explains_planned_exchange_is_not_available():
    skill = next(s for s in SOURCES if s.name == "hilfe")
    assert "IM-4-Wissenspool" in skill.text and "nicht verfügbar" in skill.text
    assert "sendet aber kein Wissen" in skill.text
    assert "/gen-stack:uebersicht" in skillgen.render(skill, "plugin")


def test_update_skill_is_available_for_both_clients():
    skill = next(s for s in SOURCES if s.name == "update")
    assert set(skill.ziele) == {"plugin", "repo"}
    assert "/gen-stack:setup" in skillgen.render(skill, "plugin")
    assert "/setup" in skillgen.render(skill, "repo")
    assert "git pull --ff-only" in skill.text
    assert "ausdrückliche Bestätigung" in skill.text


def test_quellen_import_guides_personal_setup_safely():
    skill = next(s for s in SOURCES if s.name == "quellen-import")
    assert set(skill.ziele) == {"plugin", "repo"}
    for source in ("gitlab", "azdevops", "fluidtopics"):
        assert f"brain secret set {source}" in skill.text
    assert "brain policy init --edit" in skill.text
    assert "gesondert bestätigen" in skill.text
    assert "beweisen keine gleiche Identität" in skill.text
    assert "stabiler Work-Item-IDs" in skill.text
    assert "/gen-stack:setup" in skillgen.render(skill, "plugin")
    assert "/setup" in skillgen.render(skill, "repo")


def test_devops_dashboard_skill_is_available_and_local():
    skill = next(s for s in SOURCES if s.name == "devops-dashboard")
    assert set(skill.ziele) == {"plugin", "repo"}
    assert "brain devops dashboard" in skill.text
    assert "brain secret status azdevops" in skill.text
    assert "127.0.0.1" in skill.text
    assert "HTTP 503" in skill.text
    assert "keine Policy ungefragt ändern" in skill.text
    assert "/gen-stack:update" in skillgen.render(skill, "plugin")
    assert "/update" in skillgen.render(skill, "repo")


def test_feedback_skill_targets_both_clients_and_protects_private_data():
    skill = next(s for s in SOURCES if s.name == "feedback")
    assert set(skill.ziele) == {"plugin", "repo"}
    assert "ausdrücklich bestätigen" in skill.text
    assert "separaten Branch" in skill.text
    assert "Merge Request" in skill.text
    assert "glab" in skill.text
    assert "niemals automatisch mergen oder force-pushen" in skill.text.lower()
    assert "/gen-stack:feedback" in skillgen.render(skill, "plugin")
    assert "/feedback" in skillgen.render(skill, "repo")


def test_commands_rendered_per_client():
    setup = next(s for s in SOURCES if s.name == "setup")
    assert "/gen-stack:intro" in skillgen.render(setup, "plugin")
    copilot = skillgen.render(setup, "repo")
    assert "/intro" in copilot and "/gen-stack:" not in copilot


@pytest.mark.parametrize(
    "extra",
    ["Modus: $ARGUMENTS", "allowed-tools: Bash", "Stand: !`git status`"],
)
def test_client_specific_constructs_rejected(extra):
    text = f"---\nname: x\ndescription: d\ndisable-model-invocation: true\n---\n{extra}\n"
    with pytest.raises(BrainError):
        skillgen.parse(text, "src/brain/skills/x/SKILL.md")


def test_model_invocation_required():
    text = "---\nname: x\ndescription: d\n---\nText\n"
    with pytest.raises(BrainError, match="disable-model-invocation"):
        skillgen.parse(text, "src/brain/skills/x/SKILL.md")


def test_devops_topics_skill_confirms_terms_and_never_touches_export():
    skill = next(s for s in SOURCES if s.name == "devops-topics")
    assert skill.ziele == ("plugin", "repo")
    assert "Bearbeitung und" in skill.text and "Bestätigung" in skill.text
    assert "brain ft suche" in skill.text and "brain inbox add" in skill.text
    assert "mögliche Treffer" in skill.text and "unverändert" in skill.text
    assert "brain devops export" not in skill.text
