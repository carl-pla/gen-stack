"""Skills kosten nur Kontext, wenn man sie aufruft: alle nur per Slash-Befehl."""

from __future__ import annotations

from pathlib import Path

import pytest

from brain.vault import parse_frontmatter

SKILLS = sorted((Path(__file__).resolve().parent.parent / "skills").glob("*/SKILL.md"))


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.parent.name)
def test_skill_is_user_invoked_only(skill):
    data = parse_frontmatter(skill.read_text(encoding="utf-8"))
    assert data.get("name") == skill.parent.name
    assert data.get("disable-model-invocation") == "true", (
        "sonst lädt jede Sitzung die Beschreibung"
    )
