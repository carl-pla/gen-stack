"""Dashboard ohne Netzwerk, Schlüsselbund oder echte Daten."""

from dataclasses import replace
from datetime import datetime

import pytest

from brain import devops_dashboard as dashboard
from brain import policy as pol
from brain.quellen.azdevops import AzDevOps
from brain.vault import BrainError


def test_render_groups_escapes_values_and_preserves_status():
    page = dashboard.render(
        [
            (
                "<Profil>",
                [
                    {
                        "titel": '<script>alert("x")</script>',
                        "status": "In Progress",
                        "url": "https://example.test/work?id=1&x=2",
                    },
                    {"titel": "Zwei", "status": "In Progress", "url": "javascript:alert(1)"},
                    {"titel": "Drei", "status": "Wartet", "url": ""},
                ],
            ),
            ("Andere", []),
        ],
        datetime(2026, 1, 1, 8),
    )
    assert page.count("<details>") == 2
    assert "&lt;Profil&gt;" in page and "&lt;script&gt;" in page
    assert "<script>" not in page and 'href="javascript:' not in page
    assert "id=1&amp;x=2" in page
    assert "In Progress: 2" in page and "Wartet: 1" in page
    assert "Keine Work Items gefunden." in page
    assert "%" not in page


@pytest.mark.parametrize(
    ("status", "expected"),
    [("Done", "done"), ("Active", "active"), ("Blocked", "blocked"), ("Custom", "other")],
)
def test_status_colors_do_not_replace_labels(status, expected):
    assert dashboard.status_class(status) == expected


def test_dashboard_requires_source_and_im4_department(monkeypatch):
    monkeypatch.setattr(pol, "load", lambda: pol.Policy())
    with pytest.raises(BrainError, match="Policy"):
        dashboard.load_groups()
    policy = pol.Policy(azdevops=pol.Quelle(aktiv=True, url="https://example.test"))
    monkeypatch.setattr(pol, "load", lambda: policy)
    with pytest.raises(BrainError, match="Abteilungen"):
        dashboard.load_groups()


def test_dashboard_department_filter_queries_only_selected_department(monkeypatch):
    cfg = pol.Quelle(
        aktiv=True,
        url="https://example.test",
        personen=("Person (TEAM A)",),
        abteilungen=("TEAM A", dashboard.DASHBOARD_DEPARTMENT),
    )
    policy = pol.Policy(azdevops=cfg)
    monkeypatch.setattr(pol, "load", lambda: policy)
    calls = []

    class Client:
        def profil_uebersicht(self, person):
            pytest.fail("profile outside the selected department must not be queried")

        def abteilungs_uebersicht(self, department, current):
            calls.append((department, current))
            return [
                {
                    "id": 1,
                    "status": "Active",
                    "zugewiesen": f"Person ({dashboard.DASHBOARD_DEPARTMENT})",
                }
            ]

    monkeypatch.setattr(dashboard.quellen, "client", lambda name, policy: Client())
    _, groups = dashboard.load_groups()
    assert calls == [(dashboard.DASHBOARD_DEPARTMENT, policy)]
    assert [name for name, _ in groups] == [f"Person ({dashboard.DASHBOARD_DEPARTMENT})"]
    assert f"Abteilung: {dashboard.DASHBOARD_DEPARTMENT}" in dashboard.render(
        groups, datetime(2026, 1, 1)
    )


def test_dashboard_rejects_unapproved_department_before_network(monkeypatch):
    cfg = pol.Quelle(aktiv=True, url="https://example.test", abteilungen=("TEAM B",))
    monkeypatch.setattr(pol, "load", lambda: pol.Policy(azdevops=cfg))
    monkeypatch.setattr(dashboard.quellen, "client", lambda *args: pytest.fail("network"))
    with pytest.raises(BrainError, match="nicht lokal freigegeben"):
        dashboard.load_groups()


def test_dashboard_rejects_out_of_scope_result(monkeypatch):
    cfg = pol.Quelle(
        aktiv=True, url="https://example.test", abteilungen=(dashboard.DASHBOARD_DEPARTMENT,)
    )
    monkeypatch.setattr(pol, "load", lambda: pol.Policy(azdevops=cfg))

    class Client:
        def abteilungs_uebersicht(self, *args):
            return [{"id": 1, "zugewiesen": "Person (TEAM A)"}]

    monkeypatch.setattr(dashboard.quellen, "client", lambda *args: Client())
    with pytest.raises(BrainError, match="außerhalb"):
        dashboard.load_groups()


def test_policy_revocation_hides_cached_page(monkeypatch):
    cfg = pol.Quelle(
        aktiv=True, url="https://example.test", abteilungen=(dashboard.DASHBOARD_DEPARTMENT,)
    )
    state = dashboard.Dashboard()
    state.config, state.page = cfg, "secret"
    monkeypatch.setattr(pol, "load", lambda: pol.Policy(azdevops=cfg))
    assert state.current_page() == "secret"
    monkeypatch.setattr(pol, "load", lambda: pol.Policy())
    with pytest.raises(BrainError):
        state.current_page()
    other = replace(cfg, abteilungen=("TEAM A",))
    monkeypatch.setattr(pol, "load", lambda: pol.Policy(azdevops=other))
    with pytest.raises(BrainError):
        state.current_page()


def test_profile_query_denies_unapproved_before_transport():
    cfg = pol.Quelle(aktiv=True, url="https://example.test", projekt="Test", personen=("A",))
    client = AzDevOps(cfg, "fake", transport=lambda *args: pytest.fail("unexpected network"))
    with pytest.raises(BrainError, match="nicht lokal freigegeben"):
        client.profil_uebersicht("B")


def test_next_daily_refresh_at_eight():
    assert dashboard.next_refresh(datetime(2026, 1, 1, 7, 59)) == datetime(2026, 1, 1, 8)
    assert dashboard.next_refresh(datetime(2026, 1, 1, 8)) == datetime(2026, 1, 2, 8)


class FakeClockEvent:
    def __init__(self, times):
        self.times = iter(times)
        self.now = next(self.times)
        self.stopped = False
        self.waits = []

    def clock(self):
        return self.now

    def is_set(self):
        return self.stopped

    def wait(self, seconds):
        self.waits.append(seconds)
        self.now = next(self.times, None)
        self.stopped = self.now is None
        return self.stopped


def test_refresh_loop_preserves_due_across_waits_and_resume(monkeypatch):
    event = FakeClockEvent(
        [
            datetime(2026, 1, 1, 7, 58),
            datetime(2026, 1, 1, 7, 59),
            datetime(2026, 1, 3, 10),
            datetime(2026, 1, 4, 8),
        ]
    )
    state = dashboard.Dashboard()
    calls = []
    monkeypatch.setattr(state, "refresh", lambda: calls.append(event.clock()))
    state.refresh_loop(event, event.clock)
    assert calls == [datetime(2026, 1, 3, 10), datetime(2026, 1, 4, 8)]
    assert all(0 < seconds <= 60 for seconds in event.waits)


def test_refresh_loop_stop_cancels_pending_run(monkeypatch):
    event = FakeClockEvent([datetime(2026, 1, 1, 7)])
    state = dashboard.Dashboard()
    monkeypatch.setattr(state, "refresh", lambda: pytest.fail("stopped before due"))
    state.refresh_loop(event, event.clock)
    assert event.stopped


@pytest.mark.parametrize("error_type", [BrainError, OSError])
def test_refresh_loop_logs_sanitized_expected_error(monkeypatch, capsys, error_type):
    event = FakeClockEvent(
        [
            datetime(2026, 1, 1, 7, 59),
            datetime(2026, 1, 1, 8),
        ]
    )
    state = dashboard.Dashboard()

    def fail():
        raise error_type("PRIVATE_TOKEN RESPONSE_CONTENT")

    monkeypatch.setattr(state, "refresh", fail)
    state.refresh_loop(event, event.clock)
    err = capsys.readouterr().err
    assert "Aktualisierung fehlgeschlagen" in err
    assert "PRIVATE_TOKEN" not in err and "RESPONSE_CONTENT" not in err


def test_refresh_loop_does_not_swallow_programming_errors(monkeypatch):
    event = FakeClockEvent(
        [
            datetime(2026, 1, 1, 7, 59),
            datetime(2026, 1, 1, 8),
        ]
    )
    state = dashboard.Dashboard()

    def fail():
        raise RuntimeError("programming error")

    monkeypatch.setattr(state, "refresh", fail)
    with pytest.raises(RuntimeError, match="programming error"):
        state.refresh_loop(event, event.clock)


def profile_client(monkeypatch, query, batch):
    cfg = pol.Quelle(aktiv=True, url="https://example.test", projekt="Test", personen=("A",))
    client = AzDevOps(cfg, "fake")
    monkeypatch.setattr(client.http, "post", lambda *args: query)
    monkeypatch.setattr(client.http, "get", lambda *args: batch)
    return client


def valid_item(item_id=1):
    return {
        "id": item_id,
        "fields": {
            "System.Title": "Test",
            "System.State": "Active",
            "System.AssignedTo": {"displayName": "A"},
        },
    }


@pytest.mark.parametrize(
    "ids",
    [[1, 1], [0], [-1], [True], ["1"]],
)
def test_profile_query_rejects_duplicate_or_invalid_ids(monkeypatch, ids):
    client = profile_client(
        monkeypatch, {"workItems": [{"id": item_id} for item_id in ids]}, {"value": []}
    )
    with pytest.raises(BrainError, match="Abruf fehlgeschlagen"):
        client.profil_uebersicht("A")


@pytest.mark.parametrize(
    "batch",
    [
        {},
        {"value": []},
        {"value": [valid_item(), valid_item()]},
        {"value": [valid_item(2)]},
        {"value": [valid_item(True)]},
        {"value": [valid_item(-1)]},
        {"value": [{"id": 1}]},
        {"value": [{"id": 1, "fields": {"System.Title": "Test"}}]},
        {"value": [{"id": 1, "fields": {"System.State": "Active"}}]},
        {"value": [{"id": 1, "fields": {"System.Title": " ", "System.State": "Active"}}]},
    ],
)
def test_profile_rejects_missing_or_invalid_batch(monkeypatch, batch):
    client = profile_client(monkeypatch, {"workItems": [{"id": 1}]}, batch)
    with pytest.raises(BrainError, match="Abruf fehlgeschlagen"):
        client.profil_uebersicht("A")


def test_profile_accepts_empty_query_without_batch(monkeypatch):
    client = profile_client(monkeypatch, {"workItems": []}, {})
    monkeypatch.setattr(client.http, "get", lambda *args: pytest.fail("unnecessary batch"))
    assert client.profil_uebersicht("A") == []


def test_profile_preserves_order_and_requires_exact_assignee(monkeypatch):
    client = profile_client(
        monkeypatch,
        {"workItems": [{"id": 2}, {"id": 1}]},
        {"value": [valid_item(1), valid_item(2)]},
    )
    assert [item["id"] for item in client.profil_uebersicht("A")] == [2, 1]
    changed = valid_item()
    changed["fields"]["System.AssignedTo"]["displayName"] = "Other"
    monkeypatch.setattr(client.http, "get", lambda *args: {"value": [changed, valid_item(2)]})
    with pytest.raises(BrainError):
        client.profil_uebersicht("A")


@pytest.mark.parametrize("operation", ["post", "get"])
def test_profile_sanitizes_remote_error_at_start(monkeypatch, capsys, operation):
    from brain import cli

    client = profile_client(monkeypatch, {"workItems": [{"id": 1}]}, {"value": [valid_item()]})
    client.cfg = replace(client.cfg, abteilungen=(dashboard.DASHBOARD_DEPARTMENT,))

    def fail(*args):
        raise BrainError("HTTP 500: PRIVATE_TOKEN RESPONSE_CONTENT")

    monkeypatch.setattr(client.http, operation, fail)
    cfg = client.cfg
    monkeypatch.setattr(pol, "load", lambda: pol.Policy(azdevops=cfg))
    monkeypatch.setattr(dashboard.quellen, "client", lambda name, policy: client)
    assert cli.main(["devops", "dashboard"]) == 1
    err = capsys.readouterr().err
    assert "Abruf fehlgeschlagen" in err
    assert "PRIVATE_TOKEN" not in err and "RESPONSE_CONTENT" not in err
