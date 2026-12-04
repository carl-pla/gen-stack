"""Expliziter Abteilungsscope: ausschließlich synthetische Antworten, kein Netz."""

import tomllib
from dataclasses import replace

import pytest

from brain import cli, devops_dashboard, mcp_server, setup
from brain import policy as pol
from brain.quellen.azdevops import AzDevOps, matches_department
from brain.vault import BrainError


def configured(**changes):
    source = pol.Quelle(
        aktiv=True, url="https://example.test", projekt="Test", abteilungen=("UNIT-A",)
    )
    return pol.Policy(vault="C:/fixture", azdevops=replace(source, **changes))


def item(item_id=1, name="Example (UNIT-A)"):
    return {
        "id": item_id,
        "fields": {
            "System.Title": "Test",
            "System.State": "Active",
            "System.AssignedTo": {"displayName": name},
        },
    }


def client_with(monkeypatch, policy, rows):
    client = AzDevOps(policy.azdevops, "fake")
    calls = []

    def post(path, body, params):
        calls.append((body["query"], params))
        return {"workItems": [{"id": row["id"]} for row in rows]}

    monkeypatch.setattr(client.http, "post", post)
    monkeypatch.setattr(client.http, "get", lambda *args: {"value": rows})
    return client, calls


def test_department_policy_defaults_roundtrip_and_rights():
    assert not pol.Policy().allows("quelle_azdevops_abteilungen")
    policy = configured()
    assert policy.allows("quelle_azdevops_abteilungen")
    again = pol.from_dict(tomllib.loads(setup.dump_toml(policy)))
    assert again.azdevops == policy.azdevops
    rule = "Bash(brain devops abteilungen:*)"
    assert rule in pol.claude_settings(policy)["permissions"]["allow"]
    closed = replace(policy, azdevops=replace(policy.azdevops, abteilungen=()))
    assert rule in pol.claude_settings(closed)["permissions"]["deny"]
    assert not closed.allows("quelle_azdevops_abteilungen")
    disabled = replace(policy, azdevops=replace(policy.azdevops, aktiv=False))
    assert not disabled.allows("quelle_azdevops_abteilungen")


@pytest.mark.parametrize("values", [[""], [" "], ["(UNIT-A)"], ["UNIT-A", " unit-a "], [1]])
def test_department_policy_rejects_bad_allowlists(values):
    with pytest.raises(BrainError):
        pol.from_dict({"azdevops": {"abteilungen": values}})


def test_department_setup_flags_replace_append_clear(tmp_path, monkeypatch):
    monkeypatch.setenv("BRAIN_POLICY", str(tmp_path / "policy.toml"))
    assert (
        cli.main(["policy", "init", "--vault", str(tmp_path), "--devops-abteilung", "UNIT-A"]) == 0
    )
    assert pol.load().azdevops.abteilungen == ("UNIT-A",)
    assert (
        cli.main(
            [
                "policy",
                "init",
                "--edit",
                "--add-devops-abteilung",
                "unit-a",
                "--add-devops-abteilung",
                "UNIT-B",
            ]
        )
        == 0
    )
    assert pol.load().azdevops.abteilungen == ("UNIT-A", "UNIT-B")
    assert cli.main(["policy", "init", "--edit", "--devops-abteilung", "UNIT-C"]) == 0
    assert pol.load().azdevops.abteilungen == ("UNIT-C",)
    assert cli.main(["policy", "init", "--edit", "--clear-devops-abteilungen"]) == 0
    assert pol.load().azdevops.abteilungen == ()


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Example (UNIT-A)", True),
        ("Example (Area UNIT-A)", False),
        ("Example ( unit-a ) ", True),
        ("Example (Area   unit-a)", False),
        ("Example (UNIT-A2)", False),
        ("Example (OTHERUNIT-A)", False),
        ("Example (UNIT-A) Extra", False),
        ("Example (UNIT-A) (UNIT-B)", False),
        ("Example UNIT-A", False),
    ],
)
def test_exact_normalized_complete_last_parenthesis(name, expected):
    assert matches_department(name, "UNIT-A") == expected


def test_department_query_escaping_local_filter_and_minimal_fields(monkeypatch):
    policy = configured(abteilungen=("UNIT'Q",))
    client, calls = client_with(
        monkeypatch,
        policy,
        [item(1, "Example (UNIT'Q)"), item(2, "Other (UNIT'Q) Extra")],
    )
    fields = []

    def get(path, params):
        fields.append(params["fields"])
        return {"value": [item(1, "Example (UNIT'Q)"), item(2, "Other (UNIT'Q) Extra")]}

    monkeypatch.setattr(client.http, "get", get)
    rows = client.abteilungs_uebersicht("unit'q", policy)
    assert [row["id"] for row in rows] == [1]
    assert "CONTAINS '(UNIT''Q)'" in calls[0][0]
    assert "[System.TeamProject] = 'Test'" in calls[0][0]
    assert calls[0][1]["$top"] == 20000
    assert fields == ["System.Id,System.Title,System.State,System.AssignedTo,System.Tags"]
    assert set(rows[0]) == {"id", "titel", "status", "doku_status", "zugewiesen", "url"}
    assert rows[0]["doku_status"] == "Nicht gesetzt"


def test_department_access_denied_before_api(monkeypatch):
    policy = configured()
    client, calls = client_with(monkeypatch, policy, [])
    for candidate in (
        replace(policy, azdevops=replace(policy.azdevops, abteilungen=())),
        replace(policy, azdevops=replace(policy.azdevops, aktiv=False)),
    ):
        with pytest.raises(BrainError):
            client.abteilungs_uebersicht("UNIT-A", candidate)
    with pytest.raises(BrainError):
        client.abteilungs_uebersicht("UNIT-B", policy)
    assert calls == []


@pytest.mark.parametrize("rows", [[], [item()], [item(), item()]])
def test_department_shared_batch_validation(monkeypatch, rows):
    policy = configured()
    client, _ = client_with(monkeypatch, policy, [item()])
    monkeypatch.setattr(client.http, "get", lambda *args: {"value": rows})
    if len(rows) == 1:
        assert len(client.abteilungs_uebersicht("UNIT-A", policy)) == 1
    else:
        with pytest.raises(BrainError):
            client.abteilungs_uebersicht("UNIT-A", policy)


def test_department_empty_query_is_legitimate(monkeypatch):
    policy = configured()
    client, _ = client_with(monkeypatch, policy, [])
    monkeypatch.setattr(client.http, "get", lambda *args: pytest.fail("unnecessary batch"))
    assert client.abteilungs_uebersicht("UNIT-A", policy) == []


def test_twenty_thousand_ids_never_report_success(monkeypatch):
    policy = configured()
    client, _ = client_with(monkeypatch, policy, [])
    monkeypatch.setattr(
        client.http,
        "post",
        lambda *args: {"workItems": [{"id": value} for value in range(1, 20001)]},
    )
    monkeypatch.setattr(client.http, "get", lambda *args: pytest.fail("limit before batch"))
    with pytest.raises(BrainError, match="unvollständig"):
        client.abteilungs_uebersicht("UNIT-A", policy)


def test_dashboard_groups_actual_names_and_rechecks_policy(monkeypatch):
    dept = devops_dashboard.DASHBOARD_DEPARTMENT
    policy = configured(personen=("Example (UNIT-A)",), abteilungen=(dept, "UNIT-A"))
    client, _ = client_with(
        monkeypatch, policy, [item(1, f"Example ({dept})"), item(2, f"Other ({dept})")]
    )
    monkeypatch.setattr(client, "profil_uebersicht", lambda name: pytest.fail("profile queried"))
    monkeypatch.setattr(pol, "load", lambda: policy)
    monkeypatch.setattr(devops_dashboard.quellen, "client", lambda *args: client)
    _, groups = devops_dashboard.load_groups()
    assert [name for name, _ in groups] == [f"Example ({dept})", f"Other ({dept})"]
    assert sum(len(rows) for _, rows in groups) == 2
    state = devops_dashboard.Dashboard()
    state.config, state.page = policy.azdevops, "cached"
    revoked = replace(policy, azdevops=replace(policy.azdevops, abteilungen=()))
    monkeypatch.setattr(pol, "load", lambda: revoked)
    with pytest.raises(BrainError):
        state.current_page()


def test_department_mcp_rechecks_revoked_policy(monkeypatch):
    policy = configured()
    tools = mcp_server.tools(policy)
    monkeypatch.setattr(pol, "load", lambda: policy)
    assert tools["devops_abteilungen"]() == ["UNIT-A"]
    monkeypatch.setattr(pol, "load", lambda: pol.Policy())
    with pytest.raises(BrainError):
        tools["devops_abteilungen"]()
    assert "devops_abteilungen" not in mcp_server.tools(pol.Policy())


def test_department_complete_batches_keep_query_order(monkeypatch):
    policy = configured()
    rows = [item(value) for value in range(1, 202)]
    client, _ = client_with(monkeypatch, policy, rows)
    sizes = []

    def get(path, params):
        ids = [int(value) for value in params["ids"].split(",")]
        sizes.append(len(ids))
        return {"value": [item(value) for value in reversed(ids)]}

    monkeypatch.setattr(client.http, "get", get)
    result = client.abteilungs_uebersicht("UNIT-A", policy)
    assert sizes == [200, 1]
    assert [row["id"] for row in result] == list(range(1, 202))


def test_dashboard_revocation_before_query_prevents_api(monkeypatch):
    policy = configured(abteilungen=(devops_dashboard.DASHBOARD_DEPARTMENT,))
    versions = iter([policy, pol.Policy()])
    monkeypatch.setattr(pol, "load", lambda: next(versions))

    class Client:
        def abteilungs_uebersicht(self, *args):
            pytest.fail("revoked before API")

    monkeypatch.setattr(devops_dashboard.quellen, "client", lambda *args: Client())
    with pytest.raises(BrainError):
        devops_dashboard.load_groups()


def test_dashboard_conflicting_duplicate_is_not_silently_overwritten(monkeypatch):
    dept = devops_dashboard.DASHBOARD_DEPARTMENT
    policy = configured(abteilungen=(dept,))
    monkeypatch.setattr(pol, "load", lambda: policy)

    class Client:
        def abteilungs_uebersicht(self, *args):
            return [
                {"id": 1, "titel": "Before", "zugewiesen": f"Example ({dept})"},
                {"id": 1, "titel": "After", "zugewiesen": f"Example ({dept})"},
            ]

    monkeypatch.setattr(devops_dashboard.quellen, "client", lambda *args: Client())
    with pytest.raises(BrainError, match="während des Abrufs geändert"):
        devops_dashboard.load_groups()
