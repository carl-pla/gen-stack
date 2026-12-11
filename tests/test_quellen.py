"""Wissensquellen: Policy, Clients (Fake-HTTP, kein Netz), MCP-Gating, doctor."""

from __future__ import annotations

import json
import tomllib

import pytest

from brain import doctor, mcp_server, quellen, secrets, setup
from brain import policy as pol
from brain.quellen.azdevops import AzDevOps, wiql_str
from brain.quellen.fluidtopics import FluidTopics
from brain.quellen.gitlab import GitLab
from brain.vault import BrainError


class Fake:
    """Transport: (method, url-Teilstring) -> Antwort. Merkt sich alle Aufrufe."""

    def __init__(self, routes: dict[tuple[str, str], object], status: int = 200):
        self.routes, self.status, self.calls = routes, status, []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, json.loads(body) if body else None))
        for (m, part), resp in self.routes.items():
            if m == method and part in url:
                raw = resp if isinstance(resp, bytes) else json.dumps(resp).encode()
                return self.status, {}, raw
        return 404, {}, b"{}"


GL = pol.Quelle(aktiv=True, url="https://git.example", gruppen=("team",))
ADO = pol.Quelle(aktiv=True, url="https://tfs.example/tfs", collection="TIA", projekt="TIA Portal")
FT = pol.Quelle(aktiv=True, url="https://docs.example", sprache="de-DE")


# --- Policy -------------------------------------------------------------------------------
def test_policy_roundtrip_and_validation(tmp_path):
    p = pol.from_dict({"gitlab": {"aktiv": True, "url": "https://git.example/", "gruppen": ["a"]},
                       "azdevops": {"url": "https://tfs.example", "projekt": "P",
                                    "personen": ["Muster, Erika", "Max Mustermann"]}})  # fmt: skip
    assert p.gitlab.url == "https://git.example" and p.allows("quelle_gitlab")
    assert not p.allows("quelle_azdevops")  # nicht aktiv
    again = pol.from_dict(tomllib.loads(setup.dump_toml(p)))
    assert again.gitlab == p.gitlab and again.azdevops == p.azdevops
    assert again.azdevops.personen == ("Muster, Erika", "Max Mustermann")
    with pytest.raises(BrainError, match="https"):
        pol.from_dict({"gitlab": {"url": "http://unsicher"}})
    with pytest.raises(BrainError, match="doppelte Namen"):
        pol.from_dict({"azdevops": {"personen": ["Name", "name"]}})


def test_claude_rights_follow_quellen():
    p = pol.from_dict({"vault": "C:/v", "gitlab": {"aktiv": True, "url": "https://g"}})
    perms = pol.claude_settings(p)["permissions"]
    assert "Bash(brain gitlab:*)" in perms["allow"]
    assert "Bash(brain devops:*)" in perms["deny"] and "Bash(brain ft:*)" in perms["deny"]
    assert "Bash(brain secret set:*)" in perms["deny"]  # Tokens tippt nur der User
    assert "✅ GitLab lesen" in pol.rights_markdown(p)


def test_policy_init_flags(tmp_path, monkeypatch, capsys):
    from brain import cli

    monkeypatch.setenv("BRAIN_POLICY", str(tmp_path / "policy.toml"))
    assert cli.main(["policy", "init", "--vault", str(tmp_path), "--quelle-an", "azdevops",
                     "--devops-url", "https://tfs.example/tfs/", "--devops-collection", "TIA",
                     "--devops-projekt", "TIA Portal"]) == 0  # fmt: skip
    p = pol.load()
    assert p.allows("quelle_azdevops") and p.azdevops.url == "https://tfs.example/tfs"
    assert p.azdevops.projekt == "TIA Portal"
    assert cli.main(["policy", "init", "--edit", "--devops-person", "Muster, Erika",
                     "--devops-person", "Max Mustermann"]) == 0  # fmt: skip
    assert pol.load().azdevops.personen == ("Muster, Erika", "Max Mustermann")
    assert cli.main(["policy", "init", "--edit", "--add-devops-person", "Muster, Erika",
                     "--add-devops-person", "Beispiel, Alex (ORG 1)"]) == 0  # fmt: skip
    assert pol.load().azdevops.personen == (
        "Muster, Erika",
        "Max Mustermann",
        "Beispiel, Alex (ORG 1)",
    )
    assert cli.main(["policy", "init", "--edit", "--clear-devops-personen"]) == 0
    assert pol.load().azdevops.personen == ()


# --- GitLab -------------------------------------------------------------------------------
def test_gitlab_groups_and_default_branch():
    fake = Fake({
        ("GET", "/groups/team/projects"): [{"path_with_namespace": "team/a", "id": 1}],
        ("GET", "/repository/files/docs%2Freadme.md/raw"): b"# Hallo",
        ("GET", "/projects/team%2Fa"): {"default_branch": "develop"},
    })  # fmt: skip
    gl = GitLab(GL, token="t0k", transport=fake)
    assert gl.projekte()[0]["pfad"] == "team/a"
    assert gl.datei("team/a", "docs/readme.md") == "# Hallo"
    assert "ref=develop" in fake.calls[-1][1]
    assert all(c[2]["PRIVATE-TOKEN"] == "t0k" for c in fake.calls)


def test_gitlab_denied_message_has_no_token():
    gl = GitLab(GL, token="supergeheim", transport=Fake({("GET", "/user"): {}}, status=401))
    with pytest.raises(BrainError) as e:
        gl.ich()
    assert "supergeheim" not in str(e.value) and "brain secret set" in str(e.value)


def test_gitlab_project_lookup_resolves_search_result_id():
    fake = Fake(
        {
            ("GET", "/projects/42"): {
                "id": 42,
                "path_with_namespace": "team/docs",
                "web_url": "https://git.example/team/docs",
                "default_branch": "main",
            }
        }
    )
    project = GitLab(GL, token="t", transport=fake).projekt("42")
    assert project == {
        "id": 42,
        "pfad": "team/docs",
        "url": "https://git.example/team/docs",
        "default_branch": "main",
    }


# --- Azure DevOps -------------------------------------------------------------------------
def test_wiql_escaping():
    assert wiql_str("O'Brien") == "'O''Brien'"


def test_additional_info_reads_only_populated_fields_of_correct_tab():
    fake = Fake(
        {
            ("GET", "/workitems/42?"): {
                "id": 42,
                "fields": {
                    "System.WorkItemType": "Bug",
                    "Custom.Test": "<p>Ein Wert</p>",
                    "Custom.Empty": "",
                    "Custom.Other": "Nicht im Tab",
                },
            },
            ("GET", "/workitemtypes/Bug?"): {
                "xmlForm": '<Form><Tab Label="Additional Info">'
                '<Control FieldName="Custom.Test"/><Control FieldName="Custom.Test"/>'
                '<Control FieldName="Custom.Empty"/></Tab>'
                '<Tab Label="Other"><Control FieldName="Custom.Other"/></Tab></Form>',
                "fields": [{"referenceName": "Custom.Test", "name": "Testfeld"}],
            },
        }
    )
    ado = AzDevOps(ADO, token="pat", transport=fake)
    assert ado.additional_info(42) == [
        {"feld": "Custom.Test", "label": "Testfeld", "wert": "Ein Wert"}
    ]
    assert len(fake.calls) == 2 and all(call[0] == "GET" for call in fake.calls)


@pytest.mark.parametrize(
    "xml",
    [
        "",
        "<!DOCTYPE Form [<!ENTITY x 'unsafe'>]><Form/>",
        "<Form>",
        '<Form><Tab Label="Andere"/></Form>',
        '<Form><Tab Label="Additional Info"/><Tab Label="Additional Info"/></Form>',
        "x" * 2_000_001,
    ],
)
def test_additional_info_rejects_bad_or_unsafe_forms(xml):
    fake = Fake({("GET", "/workitemtypes/Bug?"): {"xmlForm": xml}})
    ado = AzDevOps(ADO, token="pat", transport=fake)
    with pytest.raises(BrainError, match="Additional Info"):
        ado.additional_info(42, {"fields": {"System.WorkItemType": "Bug"}})


def test_additional_info_cli_and_mcp_use_current_policy(monkeypatch, capsys):
    from brain import cli, cli_quellen

    class Client:
        def additional_info(self, item_id):
            return [{"feld": "Custom.Test", "wert": str(item_id)}]

    monkeypatch.setattr(cli_quellen, "_c", lambda name: Client())
    assert cli.main(["devops", "additional-info", "42"]) == 0
    assert '"wert": "42"' in capsys.readouterr().out
    policy = pol.Policy(azdevops=ADO)
    tool = mcp_server.quellen_tools(policy)["devops_additional_info"]
    monkeypatch.setattr(pol, "load", lambda: pol.Policy())
    with pytest.raises(BrainError):
        tool(42)
    monkeypatch.setattr(pol, "load", lambda: policy)
    monkeypatch.setattr(quellen, "client", lambda name, current: Client())
    assert tool(42)[0]["wert"] == "42"


def test_devops_meine_uses_me_and_keeps_order():
    fake = Fake({
        ("POST", "/_apis/wit/wiql"): {"workItems": [{"id": 7}, {"id": 3}]},
        ("GET", "/_apis/wit/workitems?"): {"value": [
            {"id": 3, "fields": {"System.Title": "B", "System.AssignedTo": {"displayName": "X"}}},
            {"id": 7, "fields": {"System.Title": "A", "System.WorkItemType": "Bug"}}]},
    })  # fmt: skip
    ado = AzDevOps(ADO, token="pat", transport=fake)
    items = ado.meine(typen=["Bug"])
    assert [i["id"] for i in items] == [7, 3]
    assert items[1]["zugewiesen"] == "X"
    assert items[0]["url"] == "https://tfs.example/tfs/TIA/TIA%20Portal/_workitems/edit/7"
    query = fake.calls[0][3]["query"]
    assert "@Me" in query and "'TIA Portal'" in query and "'Bug'" in query and "NOT IN" in query
    assert fake.calls[0][2]["Authorization"].startswith("Basic ")


def test_devops_other_profile_requires_allowlist_and_is_case_insensitive():
    fake = Fake({("POST", "/_apis/wit/wiql"): {"workItems": []}})
    ado = AzDevOps(ADO, token="pat", transport=fake)
    with pytest.raises(BrainError, match="nicht lokal freigegeben"):
        ado.meine(person="Muster, Erika")
    assert fake.calls == []

    cfg = pol.Quelle(
        aktiv=True,
        url="https://tfs.example/tfs",
        collection="TIA",
        projekt="TIA Portal",
        personen=("Muster, Erika",),
    )
    ado = AzDevOps(cfg, token="pat", transport=fake)
    ado.meine(
        person=" muster, erika ",
        offen=False,
        limit=500,
        typen=["Bug", "Task", "Feature"],
        status=["Active", "Resolved"],
    )
    query = fake.calls[0][3]["query"]
    assert "'Muster, Erika'" in query
    assert "[System.State] IN ('Active', 'Resolved')" in query
    assert "'Feature'" in query
    assert "%24top=100" in fake.calls[0][1]


def test_devops_personen_suchen_deduplicates_filters_and_caps():
    fake = Fake(
        {
            ("GET", "/_apis/projects/TIA%20Portal/teams?"): {"value": [{"id": "t1"}, {"id": "t2"}]},
            ("GET", "/teams/t1/members"): {
                "value": [
                    {"identity": {"displayName": "Muster, Erika (ORG A)"}},
                    {"identity": {"displayName": "Beispiel, Alex (ORG B)"}},
                ]
            },
            ("GET", "/teams/t2/members"): {
                "value": [
                    {"identity": {"displayName": "muster, erika (org a)"}},
                    {"identity": {"displayName": "Zeta, Kim (ORG A)"}},
                ]
            },
        }
    )
    ado = AzDevOps(ADO, token="pat", transport=fake)
    all_people = ado.personen_suchen()
    assert [p["name"] for p in all_people] == [
        "Beispiel, Alex (ORG B)",
        "Muster, Erika (ORG A)",
        "Zeta, Kim (ORG A)",
    ]
    assert all_people[1]["org"] == "ORG A"
    filtered = ado.personen_suchen("ORG A", limit=1)
    assert filtered == [{"name": "Muster, Erika (ORG A)", "org": "ORG A"}]


def test_devops_person_is_escaped():
    fake = Fake({("POST", "/_apis/wit/wiql"): {"workItems": []}})
    cfg = pol.Quelle(
        aktiv=True,
        url="https://tfs.example/tfs",
        collection="TIA",
        projekt="TIA Portal",
        personen=("O'Brien, Anna",),
    )
    AzDevOps(cfg, token="pat", transport=fake).meine(person="O'Brien, Anna", offen=False)
    query = fake.calls[0][3]["query"]
    assert "'O''Brien, Anna'" in query and "@Me" not in query and "NOT IN" not in query


def test_devops_item_markdown():
    fake = Fake({
        ("GET", "/workitems/5/updates"): {"value": [
            {"revisedBy": {"displayName": "Anna"}, "fields": {
                "System.State": {"oldValue": "New", "newValue": "Active"},
                "System.History": {"newValue": "<p>Bitte prüfen</p>"}}}]},
        ("GET", "/workitems/5?"): {"id": 5, "fields": {
            "System.Title": "Absturz", "System.WorkItemType": "Bug", "System.State": "Active",
            "Microsoft.VSTS.TCM.ReproSteps": "<ol><li>Öffnen</li></ol>"}},
    })  # fmt: skip
    text = AzDevOps(ADO, token="pat", transport=fake).item(5)
    assert text.startswith("# Bug 5: Absturz")
    assert "## Reproduktion" in text and "Öffnen" in text
    assert "Status New → Active" in text and "„Bitte prüfen“" in text


def test_devops_needs_project():
    with pytest.raises(BrainError, match="projekt"):
        AzDevOps(pol.Quelle(aktiv=True, url="https://x"), token="pat")


# --- Fluid Topics -------------------------------------------------------------------------
def test_ft_search_and_content():
    fake = Fake({
        ("POST", "/api/khub/clustered-search"): {"results": [{"entries": [{"topic": {
            "title": "PLC-Variablen", "mapTitle": "Handbuch", "breadcrumb": ["A", "B"],
            "mapId": "m1", "contentId": "c1", "readerUrl": "https://docs.example/r/x"}}]}]},
        ("GET", "/maps/m1/topics/c1/content"): b"<div><p>Variablen deklarieren</p></div>",
    })  # fmt: skip
    ft = FluidTopics(FT, token=None, transport=fake)
    hits = ft.suche("PLC")
    assert hits[0]["pfad"] == "A > B" and hits[0]["content_id"] == "c1"
    assert fake.calls[0][3]["contentLocale"] == "de-DE"
    assert "Authorization" not in fake.calls[0][2]  # ohne Key: keine Auth
    assert ft.inhalt("m1", "c1") == "Variablen deklarieren"


# --- MCP, Client-Fabrik, doctor ------------------------------------------------------------
def test_mcp_tools_only_for_enabled_sources():
    base = {"schreiben": {"modus": "aus"}}
    assert not any(n.startswith(("gitlab_", "devops_", "ft_")) for n in mcp_server.tools(
        pol.from_dict(base)))  # fmt: skip
    t = mcp_server.tools(
        pol.from_dict({**base, "fluidtopics": {"aktiv": True, "url": "https://d"}})
    )
    assert {"ft_suche", "ft_inhalt"} <= set(t)
    assert not any(n.startswith(("gitlab_", "devops_")) for n in t)


def test_mcp_devops_profiles_are_local_and_policy_checked(set_policy):
    config = '[azdevops]\naktiv = true\nurl = "https://tfs.example"\npersonen = ["Muster, Erika"]\n'
    set_policy(config)
    p = pol.load()
    tools = mcp_server.tools(p)
    assert "devops_personen" in tools
    assert tools["devops_profile"]() == ["Muster, Erika"]
    set_policy('[azdevops]\naktiv = false\nurl = "https://tfs.example"\n')
    with pytest.raises(BrainError, match="Gesperrt"):
        tools["devops_profile"]()


def test_inbox_add_source_deduplicates_and_works_with_sort(vault, set_policy):
    from brain import inbox, sort

    set_policy('[schreiben]\nmodus = "einsortieren"\n')
    p = pol.load()
    tools = mcp_server.tools(p)
    first = tools["inbox_add_quelle"](
        quelle="azdevops",
        quelle_id="12345",
        url="https://tfs.example/item/12345",
        kategorie="Bug",
        text="# Bug 12345\n\nDetails",
        title="Bug 12345 Test",
    )
    assert first["duplicate"] is False
    second = tools["inbox_add_quelle"](
        quelle="azdevops",
        quelle_id="12345",
        url="https://tfs.example/item/12345",
        kategorie="Bug",
        text="# Bug 12345\n\nGeändert",
        title="Bug 12345 Test",
    )
    assert second == {"path": first["path"], "duplicate": True}
    # Kompatibel mit brain set (source: brain-cli bleibt erhalten)
    note_name = first["path"].removeprefix("00_Inbox/").removesuffix(".md")
    _, lines = sort.set_fields(vault, note_name, {"type": "wissen"}, apply=False)
    assert lines == ["type: wissen"]
    assert "azdevops:12345" in inbox.known_source_ids(vault)


def test_setup_slidev_and_dashboard_templates(tmp_path):
    from brain import setup

    slidev_dir = tmp_path / "deck"
    created, skipped = setup.setup_slidev(slidev_dir, titel="Demo-Vortrag")
    assert set(created) == {"README.md", "package.json", "slides.md"}
    assert skipped == []
    assert "Demo-Vortrag" in (slidev_dir / "slides.md").read_text(encoding="utf-8")
    # Nie überschreiben
    created2, skipped2 = setup.setup_slidev(slidev_dir, titel="Neu")
    assert created2 == [] and set(skipped2) == {"README.md", "package.json", "slides.md"}

    vault_dir = tmp_path / "vault"
    v_created, _ = setup.setup_vault(vault_dir, "Alex")
    assert "99_Meta/Dashboards/Dashboard Quellen.md" in v_created
    assert ".github/prompts/quellen-import.prompt.md" in v_created


def test_mcp_source_tool_checks_policy_at_call_time(set_policy):
    t = mcp_server.tools(pol.from_dict({"fluidtopics": {"aktiv": True, "url": "https://d"}}))
    set_policy('[fluidtopics]\naktiv = false\nurl = "https://d"\n')
    with pytest.raises(BrainError, match="Gesperrt"):
        t["ft_suche"]("x")


def test_client_requires_token(monkeypatch):
    monkeypatch.setattr(secrets, "_keyring", lambda: None)
    monkeypatch.delenv("BRAIN_GITLAB_TOKEN", raising=False)
    p = pol.from_dict({"gitlab": {"aktiv": True, "url": "https://g"}})
    with pytest.raises(BrainError, match="brain secret set gitlab"):
        quellen.client("gitlab", p)


def test_doctor_flags_missing_token(monkeypatch):
    monkeypatch.setattr(secrets, "_keyring", lambda: None)
    monkeypatch.delenv("BRAIN_AZDEVOPS_TOKEN", raising=False)
    p = pol.from_dict({"azdevops": {"aktiv": True, "url": "https://t", "projekt": "P"}})
    checks = doctor.check_quellen(p, online=False)
    assert checks[0].status == doctor.FEHLER and "brain secret set azdevops" in checks[0].hinweis
    monkeypatch.setenv("BRAIN_AZDEVOPS_TOKEN", "x")
    assert doctor.check_quellen(p, online=False)[0].status == doctor.INFO
