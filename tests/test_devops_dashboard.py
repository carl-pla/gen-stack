"""Dashboard ohne Netzwerk, Schlüsselbund oder echte Daten."""

from dataclasses import replace
from datetime import datetime
from io import BytesIO

import pytest

from brain import devops_dashboard as dashboard
from brain import policy as pol
from brain.quellen.azdevops import AzDevOps, editorial_status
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
    assert page.count("<details open>") == 2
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


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ("", "Nicht gesetzt"),
        ("DocuDone", "Nicht gesetzt"),
        ("x; DOKU-IM-REVIEW ; x", "Im Review"),
        ("doku-in-bearbeitung", "In Bearbeitung"),
        ("doku-in-uebersetzung", "In Übersetzung"),
        ("doku-im-review;doku-in-bearbeitung", "Widersprüchliche Tags"),
        ("doku-im-review;DOKU-IM-REVIEW", "Im Review"),
    ],
)
def test_editorial_tags_are_exact_and_independent(tags, expected):
    assert editorial_status(tags) == expected


def test_render_has_local_item_link_and_separate_status():
    page = dashboard.render(
        [("A", [{"id": 42, "titel": "Item", "status": "Resolved", "doku_status": "Im Review"}])],
        datetime(2026, 1, 1),
    )
    assert 'href="/item/42"' in page
    assert "Resolved" in page and "Im Review" in page


@pytest.mark.parametrize(
    ("status", "hidden"),
    [
        ("Done", True),
        (" CLOSED ", True),
        ("completed", True),
        ("Resolved", False),
        ("Active", False),
        ("DocuDone", False),
    ],
)
def test_hidden_states_are_exact(status, hidden):
    assert dashboard.is_hidden_state(status) is hidden


def test_refresh_hides_done_states_from_groups_counts_and_detail_access(monkeypatch):
    cfg = pol.Quelle(aktiv=True, url="https://example.test", projekt="Test",
                     abteilungen=(dashboard.DASHBOARD_DEPARTMENT,))  # fmt: skip
    policy = pol.Policy(azdevops=cfg)
    monkeypatch.setattr(pol, "load", lambda: policy)
    assigned = f"A ({dashboard.DASHBOARD_DEPARTMENT})"
    rows = [
        {"id": i, "zugewiesen": assigned, "titel": f"Item {i}", "status": status}
        for i, status in enumerate(("Done", "Closed", "Completed", "Resolved", "Active"), 1)
    ]

    class Client:
        def abteilungs_uebersicht(self, *_):
            return rows

    monkeypatch.setattr(dashboard.quellen, "client", lambda *args: Client())
    state = dashboard.Dashboard()
    state.refresh()
    assert state.item_ids == frozenset({4, 5})
    page = state.current_page()
    assert all(f'href="/item/{i}"' not in page for i in (1, 2, 3))
    assert all(f'href="/item/{i}"' in page for i in (4, 5))
    assert "Resolved: 1" in page and "Active: 1" in page
    assert "Done: 1" not in page and "Closed: 1" not in page
    with pytest.raises(BrainError, match="nicht in"):
        state.current_detail(1)


def detail_state(monkeypatch, changes=None):
    cfg = pol.Quelle(aktiv=True, url="https://example.test", projekt="Test",
                     abteilungen=(dashboard.DASHBOARD_DEPARTMENT,))  # fmt: skip
    policy = pol.Policy(azdevops=cfg)
    monkeypatch.setattr(pol, "load", lambda: policy)
    work_item = {
        "id": 42,
        "fields": {
            "System.TeamProject": "Test",
            "System.AssignedTo": {"displayName": f"A ({dashboard.DASHBOARD_DEPARTMENT})"},
            "System.WorkItemType": "Bug",
            "System.Title": "<script>unsafe</script>",
            "System.State": "Resolved",
            "System.Description": "<p>Ein Text</p>",
            "System.Tags": "doku-im-review",
        },
    }
    work_item["fields"].update(changes or {})
    client = AzDevOps(cfg, "fake")
    calls = []

    def get(*args):
        calls.append("item")
        return work_item

    monkeypatch.setattr(client.http, "get", get)
    monkeypatch.setattr(client, "additional_info",
                        lambda *args: [{"label": "<label>", "feld": "Custom.Test",
                                       "wert": "<unsafe>"}])  # fmt: skip
    monkeypatch.setattr(client, "_verlauf", lambda *args: ["<script>event</script>"])
    monkeypatch.setattr(dashboard.quellen, "client", lambda *args: client)
    state = dashboard.Dashboard()
    state.config, state.page, state.item_ids = cfg, "page", frozenset({42})
    return state, client, calls


def test_detail_scoped_and_escapes_all_source_data(monkeypatch):
    state, _, calls = detail_state(monkeypatch)
    with pytest.raises(BrainError):
        state.current_detail(43)
    assert calls == []
    page = state.current_detail(42)
    assert calls == ["item"]
    assert "Resolved" in page and "Im Review" in page and "Ein Text" in page
    assert "&lt;script&gt;" in page and "&lt;unsafe&gt;" in page
    assert "<script>" not in page
    assert "Additional Info" in page and "Custom.Test" in page
    assert all(name in page for name in ("Verortung", "Aktueller Stand", "To-dos", "Terminologie"))
    assert "Betroffene Topics" not in page and "Anforderungen" not in page


def test_detail_follows_markdown_template_and_keeps_sources_collapsed(monkeypatch):
    state, _, _ = detail_state(
        monkeypatch,
        {
            "Microsoft.VSTS.Common.AcceptanceCriteria": "<p>Kriterium</p>",
            "Microsoft.VSTS.TCM.ReproSteps": "<p>Reproduktionstext</p>",
        },
    )
    page = state.current_detail(42)
    heads = [t for _, t, _ in dashboard.devops_export.SECTIONS]
    positions = [page.index(f"<h2>{t}</h2>") for t in heads]
    assert positions == sorted(positions)
    sources = page.split('<details class="srcs">')[1]
    assert "Kriterium" in sources and "Reproduktionstext" in sources
    assert "&lt;script&gt;event&lt;/script&gt;" in sources and "Custom.Test" in sources
    assert "Kriterium" in page.split('<details class="srcs">')[0]  # vorbefüllt unter Grundlagen


@pytest.mark.parametrize("status", ["Done", "Closed", "Completed", None])
def test_detail_rejects_new_hidden_or_missing_status_before_further_requests(monkeypatch, status):
    state, client, calls = detail_state(monkeypatch, {"System.State": status})
    monkeypatch.setattr(client, "additional_info", lambda *args: pytest.fail("unexpected request"))
    with pytest.raises(BrainError):
        state.current_detail(42)
    assert calls == ["item"]


@pytest.mark.parametrize(
    "changes",
    [
        {"System.TeamProject": "Anderes"},
        {"System.AssignedTo": {"displayName": "A (TEAM ANDERS)"}},
        {"System.AssignedTo": None},
    ],
)
def test_detail_rejects_changed_project_or_assignee_before_additional_calls(monkeypatch, changes):
    state, client, calls = detail_state(monkeypatch, changes)
    monkeypatch.setattr(client, "additional_info", lambda *args: pytest.fail("unexpected request"))
    with pytest.raises(BrainError):
        state.current_detail(42)
    assert calls == ["item"]


def test_detail_policy_revocation_during_fetch_stops_further_requests(monkeypatch):
    state, client, _ = detail_state(monkeypatch)
    original_get = client.http.get

    def revoke(*args):
        result = original_get(*args)
        monkeypatch.setattr(pol, "load", lambda: pol.Policy())
        return result

    monkeypatch.setattr(client.http, "get", revoke)
    monkeypatch.setattr(client, "additional_info", lambda *args: pytest.fail("unexpected request"))
    with pytest.raises(BrainError):
        state.current_detail(42)


def test_detail_shows_source_errors_without_remote_content(monkeypatch):
    state, client, _ = detail_state(monkeypatch)

    def fail(*args):
        raise BrainError("PRIVATE_RESPONSE")

    monkeypatch.setattr(client, "additional_info", fail)
    monkeypatch.setattr(client, "_verlauf", fail)
    page = state.current_detail(42)
    assert "Abruf fehlgeschlagen" in page and "Abruf des Verlaufs fehlgeschlagen" in page
    assert "PRIVATE_RESPONSE" not in page


@pytest.mark.parametrize(
    ("path", "host", "code", "content"),
    [
        ("/", "127.0.0.1:8765", 200, "overview"),
        ("/item/42", "localhost:8765", 200, "detail 42"),
        ("/item/0", "localhost:8765", 404, ""),
        ("/item/42?extra=1", "localhost:8765", 404, ""),
        ("/item/42", "external.example", 400, ""),
    ],
)
def test_handler_routes_and_validates_host(path, host, code, content):
    class State:
        def current_page(self):
            return "overview"

        def current_detail(self, item_id):
            return f"detail {item_id}"

    handler_type = dashboard.make_handler(State(), 8765)
    handler = handler_type.__new__(handler_type)
    handler.path = path
    handler.headers = {"Host": host}
    handler.wfile = BytesIO()
    result = {}
    handler.send_error = lambda status: result.update(code=status)
    handler.send_response = lambda status: result.update(code=status)
    handler.send_header = lambda key, value: result.update({key: value})
    handler.end_headers = lambda: None
    handler.do_GET()
    assert result["code"] == code
    assert handler.wfile.getvalue().decode() == content
    if code == 200:
        assert result["Cache-Control"] == "no-store"
        assert "default-src 'none'" in result["Content-Security-Policy"]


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


# --- Anhänge und Export im Dashboard -----------------------------------------------------
EXPORT = "02_Bereiche/Business/Siemens/AzureDevOps_Items"


def export_state(monkeypatch, vault, with_export=True):
    state, client, _ = detail_state(monkeypatch)
    cfg = replace(state.config, export_ordner=EXPORT if with_export else "")
    policy = pol.Policy(vault=str(vault), azdevops=cfg)
    monkeypatch.setattr(pol, "load", lambda: policy)
    monkeypatch.setenv("BRAIN_PATH", str(vault))
    state.config = cfg
    client.attachment_calls = []

    def attachments(item_id, work_item=None):
        client.attachment_calls.append(item_id)
        return [{"name": "n.txt", "url": "https://example.test/_apis/wit/attachments/g",
                 "groesse": 4}]  # fmt: skip

    monkeypatch.setattr(client, "attachments", attachments)
    monkeypatch.setattr(client, "download_attachment", lambda att: b"Text")
    return state, client


def test_detail_offers_buttons_but_fetches_attachments_only_on_click(monkeypatch, vault):
    state, client = export_state(monkeypatch, vault)
    page = state.current_detail(42)
    assert client.attachment_calls == []
    assert 'formaction="/item/42/attachments"' in page and "Als Markdown exportieren" in page
    assert f'name="csrf" value="{state.csrf}"' in page
    assert "Anhänge wurden noch nicht geladen" in page
    assert not (vault / EXPORT).exists()


def test_detail_without_export_policy_has_no_forms(monkeypatch, vault):
    state, _ = export_state(monkeypatch, vault, with_export=False)
    page = state.current_detail(42)
    assert "<form" not in page and "export_ordner" in page


def test_attachments_action_saves_new_files_and_reports(monkeypatch, vault):
    state, client = export_state(monkeypatch, vault)
    page = state.attachments_action(42, {"stand": "Zwischenstand <b>"})
    assert client.attachment_calls == [42]
    assert "n.txt" in page and "gespeichert" in page and "Zwischenstand &lt;b&gt;" in page
    folders = list((vault / EXPORT / "Bug").iterdir())
    assert len(folders) == 1 and (folders[0] / "anhaenge" / "n.txt.md").read_text() == "Text"
    again = state.attachments_action(42, {})
    assert "vorhanden" in again


def test_export_action_writes_once_and_names_next_step(monkeypatch, vault):
    state, _ = export_state(monkeypatch, vault)
    state.attachments_action(42, {})
    page = state.export_action(42, {"verortung": "SIPS-1", "unbekannt": "x"})
    assert "Export gespeichert" in page and "Auswertung starten" in page
    assert 'value="/devops-topics"' in page and "Export 42.md" in page
    assert "/synapse:devops-topics" in page and 'data-copy="cmd-copilot"' in page
    assert 'data-copy="cmd-path"' in page
    assert f"<script>{dashboard.COPY_SCRIPT}</script>" in page
    export_file = next((vault / EXPORT).rglob("Export 42.md"))
    text = export_file.read_text(encoding="utf-8")
    assert "SIPS-1" in text and "n.txt: gespeichert" in text and "unbekannt" not in text
    refused = state.export_action(42, {"verortung": "neu"})
    assert "Export nicht möglich" in refused and "existiert bereits" in refused
    assert "SIPS-1" in export_file.read_text(encoding="utf-8")


def test_export_action_is_refused_without_policy_and_writes_nothing(monkeypatch, vault):
    state, client = export_state(monkeypatch, vault, with_export=False)
    with pytest.raises(BrainError, match="export_ordner"):
        state.export_action(42, {})
    with pytest.raises(BrainError, match="export_ordner"):
        state.attachments_action(42, {})
    assert client.attachment_calls == [] and not (vault / "02_Bereiche/Business").exists()


def post(
    handler_type,
    path,
    *,
    host="127.0.0.1:8765",
    origin="http://127.0.0.1:8765",
    ctype="application/x-www-form-urlencoded",
    body=b"csrf=tok&stand=x",
    length=None,
):
    handler = handler_type.__new__(handler_type)
    handler.path = path
    handler.headers = {
        "Host": host,
        "Origin": origin,
        "Content-Type": ctype,
        "Content-Length": str(len(body) if length is None else length),
    }
    handler.headers = {k: v for k, v in handler.headers.items() if v is not None}
    handler.rfile = BytesIO(body)
    handler.wfile = BytesIO()
    result = {}
    handler.send_error = lambda status: result.update(code=status)
    handler.send_response = lambda status: result.update(code=status)
    handler.send_header = lambda key, value: result.update({key: value})
    handler.end_headers = lambda: None
    handler.do_POST()
    return result, handler.wfile.getvalue().decode()


class PostState:
    csrf = "tok"

    def __init__(self):
        self.calls = []

    def attachments_action(self, item_id, form):
        self.calls.append(("attachments", item_id, form))
        return "attachments ok"

    def export_action(self, item_id, form):
        self.calls.append(("export", item_id, form))
        return "export ok"


def test_post_accepts_only_local_origin_with_valid_csrf_token():
    state = PostState()
    handler = dashboard.make_handler(state, 8765)
    result, content = post(handler, "/item/42/export")
    assert result["code"] == 200 and content == "export ok"
    assert state.calls == [("export", 42, {"stand": "x"})]
    assert "form-action 'self'" in result["Content-Security-Policy"]
    result, _ = post(handler, "/item/42/attachments", body=b"csrf=tok")
    assert result["code"] == 200 and state.calls[-1][0] == "attachments"


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"origin": "https://evil.example"}, 403),
        ({"origin": None}, 403),
        ({"origin": "http://127.0.0.1:9999"}, 403),
        ({"host": "evil.example"}, 400),
        ({"body": b"csrf=falsch&stand=x"}, 403),
        ({"body": b"stand=x"}, 403),
        ({"ctype": "text/plain"}, 415),
        ({"length": 10**7}, 413),
        ({"path": "/item/42/anderes"}, 404),
        ({"path": "/item/0/export"}, 404),
    ],
)
def test_post_rejects_foreign_or_malformed_requests_without_acting(kwargs, code):
    state = PostState()
    handler = dashboard.make_handler(state, 8765)
    path = kwargs.pop("path", "/item/42/export")
    result, _ = post(handler, path, **kwargs)
    assert result["code"] == code and state.calls == []


def test_post_hides_failure_details():
    class Failing(PostState):
        def export_action(self, item_id, form):
            raise BrainError("PRIVATER PFAD")

    result, content = post(dashboard.make_handler(Failing(), 8765), "/item/42/export")
    assert result["code"] == 503 and "PRIVATER" not in content


def test_copy_script_is_only_allowed_by_hash_and_hints_point_to_export(monkeypatch, vault):
    import base64
    import hashlib

    assert dashboard.COPY_SCRIPT_HASH.startswith("sha256-")
    assert f"script-src '{dashboard.COPY_SCRIPT_HASH}'" in dashboard.CSP
    script_rule = next(r for r in dashboard.CSP.split("; ") if r.startswith("script-src"))
    assert "unsafe" not in script_rule and "unsafe-eval" not in dashboard.CSP
    digest = base64.b64encode(hashlib.sha256(dashboard.COPY_SCRIPT.encode()).digest()).decode()
    assert f"sha256-{digest}" == dashboard.COPY_SCRIPT_HASH
    state, _ = export_state(monkeypatch, vault)
    page = state.current_detail(42)
    assert "<script>" not in page  # vor dem Export kein Skript auf der Seite
    assert "devops-topics" in page and "To-dos und offene Fragen" in page


def test_copy_texts_for_copilot_path_and_plugin_drop_quotes():
    texts = {cid: value for cid, _, value in dashboard.topics_commands('a b/"x".md')}
    assert texts["cmd-copilot"] == "/devops-topics"
    assert texts["cmd-path"] == "a b/x.md"
    assert texts["cmd-plugin"] == '/synapse:devops-topics "a b/x.md"'


# --- neue Oberfläche (/neu/, JSON unter /api/) -------------------------------------------


def test_api_overview_lists_items_with_original_status_and_safe_links():
    state = dashboard.Dashboard()
    state.config, state.page, state.updated = None, "page", datetime(2026, 1, 1, 8)
    state.groups = [
        (
            "A (Team)",
            [
                {
                    "id": 1,
                    "titel": "<b>Eins</b>",
                    "status": "Active",
                    "url": "https://x.test/1",
                    "doku_status": "Im Review",
                },
                {"id": 2, "titel": "Zwei", "status": "Wartet", "url": "javascript:alert(1)"},
                {"id": 0, "titel": "ungültig", "status": "Active", "url": ""},
            ],
        )
    ]
    state.current_page = lambda: "page"
    data = state.api_overview()
    assert data["csrf"] == state.csrf and data["updated"] == "01.01.2026 08:00"
    assert [i["id"] for i in data["items"]] == [1, 2]
    first, second = data["items"]
    assert first["title"] == "<b>Eins</b>" and first["statusClass"] == "active"
    assert first["doku"] == "Im Review" and first["assignee"] == "A (Team)"
    assert second["status"] == "Wartet" and second["statusClass"] == "other"
    assert second["url"] == "" and second["doku"] == "Nicht gesetzt"


def test_api_overview_needs_current_policy_and_page(monkeypatch):
    state, _, _ = detail_state(monkeypatch)
    state.page = None
    with pytest.raises(BrainError):
        state.api_overview()


def test_api_detail_is_scoped_and_returns_plain_data(monkeypatch):
    state, _, calls = detail_state(monkeypatch)
    with pytest.raises(BrainError):
        state.api_detail(43)
    assert calls == []
    data = state.api_detail(42)
    assert data["title"] == "<script>unsafe</script>"  # Daten, kein HTML
    assert data["status"] == "Resolved" and data["statusClass"] == "done"
    assert data["doku"] == "Im Review" and data["canExport"] is False and data["files"] is None
    assert [s["key"] for s in data["sections"]] == [
        k for k, _, _ in dashboard.devops_export.SECTIONS
    ]
    assert data["additional"] == [{"label": "<label>", "field": "Custom.Test", "value": "<unsafe>"}]
    assert data["history"] == "<script>event</script>" and data["commands"] == []
    assert any(o["text"] == "Ein Text" for o in data["originals"])


def test_api_actions_write_once_and_echo_sections(monkeypatch, vault):
    state, client = export_state(monkeypatch, vault)
    before = state.api_detail(42)
    assert before["canExport"] is True and client.attachment_calls == []
    assert before["target"].endswith("Export 42.md")
    data = state.api_attachments(42, {"stand": "Zwischenstand"})
    assert client.attachment_calls == [42] and data["files"][0]["name"] == "n.txt"
    assert next(s for s in data["sections"] if s["key"] == "stand")["value"] == "Zwischenstand"
    done = state.api_export(42, {"verortung": "SIPS-1"})
    assert "Export gespeichert" in done["notice"] and done["exportPath"].endswith("Export 42.md")
    assert [c["id"] for c in done["commands"]] == ["cmd-copilot", "cmd-path", "cmd-plugin"]
    again = state.api_export(42, {"verortung": "neu"})
    assert "Export nicht möglich" in again["notice"] and again["exportPath"] == ""
    assert "SIPS-1" in next((vault / EXPORT).rglob("Export 42.md")).read_text(encoding="utf-8")


def test_api_actions_refused_without_export_policy(monkeypatch, vault):
    state, client = export_state(monkeypatch, vault, with_export=False)
    assert state.api_detail(42)["canExport"] is False
    with pytest.raises(BrainError, match="export_ordner"):
        state.api_attachments(42, {})
    with pytest.raises(BrainError, match="export_ordner"):
        state.api_export(42, {})
    assert client.attachment_calls == [] and not (vault / "02_Bereiche/Business").exists()


class ApiState(PostState):
    def api_overview(self):
        return {"csrf": self.csrf, "items": []}

    def api_detail(self, item_id):
        if item_id == 13:
            raise BrainError("PRIVATER PFAD")
        return {"id": item_id}

    def api_attachments(self, item_id, sections):
        self.calls.append(("attachments", item_id, sections))
        return {"ok": "attachments"}

    def api_export(self, item_id, sections):
        self.calls.append(("export", item_id, sections))
        return {"ok": "export"}


def get(handler_type, path, host="127.0.0.1:8765"):
    handler = handler_type.__new__(handler_type)
    handler.path = path
    handler.headers = {"Host": host}
    handler.wfile = BytesIO()
    result = {}
    handler.send_error = lambda status: result.update(code=status)
    handler.send_response = lambda status: result.update(code=status)
    handler.send_header = lambda key, value: result.update({key: value})
    handler.end_headers = lambda: None
    handler.do_GET()
    return result, handler.wfile.getvalue()


def test_get_api_returns_json_and_hides_failure_details():
    handler = dashboard.make_handler(ApiState(), 8765)
    result, body = get(handler, "/api/items")
    assert result["code"] == 200 and result["Content-Type"].startswith("application/json")
    assert result["Cache-Control"] == "no-store" and b'"csrf": "tok"' in body
    assert get(handler, "/api/item/42")[1] == b'{"id": 42}'
    result, body = get(handler, "/api/item/13")
    assert result["code"] == 503 and b"PRIVATER" not in body
    for path in ("/api/item/0", "/api/other", "/api/items?x=1"):
        assert get(handler, path)[0]["code"] == 404
    assert get(handler, "/api/items", host="evil.example")[0]["code"] == 400


def test_neu_serves_bundle_with_strict_csp_and_nothing_else():
    handler = dashboard.make_handler(ApiState(), 8765)
    result, body = get(handler, "/neu/")
    assert result["code"] == 200 and b'<div id="root">' in body
    csp = result["Content-Security-Policy"]
    assert "default-src 'none'" in csp and "script-src 'self'" in csp
    assert "unsafe-eval" not in csp and "script-src 'self' 'unsafe" not in csp
    assert "connect-src 'self'" in csp and "frame-ancestors 'none'" in csp
    for path in ("/neu/assets/../index.html", "/neu/assets/", "/neu/x.js", "/neu/assets/%2e%2e"):
        assert get(handler, path)[0]["code"] == 404
    assert get(handler, "/neu/", host="evil.example")[0]["code"] == 400


def test_bundle_references_only_existing_files():
    import re

    from brain import devops_ui

    index, _ = devops_ui.asset("/neu/")
    refs = re.findall(rb'(?:src|href)="(/neu/assets/[^"]+)"', index)
    assert refs, "Bundle fehlt: im Ordner prototype/react-dashboard `npm run build` ausführen"
    assert all(devops_ui.asset(ref.decode()) is not None for ref in refs)


def test_asset_rejects_symlinks_unknown_types_and_other_roots(tmp_path):
    from brain import devops_ui

    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>")
    (tmp_path / "assets" / "a.js").write_text("1")
    (tmp_path / "assets" / "a.exe").write_text("1")
    (tmp_path / "outside.js").write_text("secret")
    (tmp_path / "assets" / "link.js").symlink_to(tmp_path / "outside.js")
    assert devops_ui.asset("/neu/", tmp_path) == (b"<html>", "text/html; charset=utf-8")
    assert devops_ui.asset("/neu/assets/a.js", tmp_path)[1].startswith("text/javascript")
    assert devops_ui.asset("/neu/assets/a.exe", tmp_path) is None
    assert devops_ui.asset("/neu/assets/link.js", tmp_path) is None
    assert devops_ui.asset("/neu/assets/fehlt.js", tmp_path) is None
    assert devops_ui.asset("/neu/../x", tmp_path) is None


def api_post(handler_type, path, body, **kwargs):
    import json

    headers = {"ctype": "application/json", "body": json.dumps(body).encode()}
    return post_json(handler_type, path, **{**headers, **kwargs})


def post_json(handler_type, path, *, ctype, body, token="tok", origin="http://127.0.0.1:8765",
              host="127.0.0.1:8765", length=None):  # fmt: skip
    handler = handler_type.__new__(handler_type)
    handler.path = path
    headers = {
        "Host": host, "Origin": origin, "Content-Type": ctype, "X-CSRF-Token": token,
        "Content-Length": str(len(body) if length is None else length),
    }  # fmt: skip
    handler.headers = {k: v for k, v in headers.items() if v is not None}
    handler.rfile = BytesIO(body)
    handler.wfile = BytesIO()
    result = {}
    handler.send_error = lambda status: result.update(code=status)
    handler.send_response = lambda status: result.update(code=status)
    handler.send_header = lambda key, value: result.update({key: value})
    handler.end_headers = lambda: None
    handler.do_POST()
    return result, handler.wfile.getvalue().decode()


def test_post_api_runs_actions_with_filtered_sections():
    state = ApiState()
    handler = dashboard.make_handler(state, 8765)
    body = {"sections": {"stand": "x", "verortung": 5, "fremd": "y", "todos": "t" * 30000}}
    result, content = api_post(handler, "/api/item/42/export", body)
    assert result["code"] == 200 and content == '{"ok": "export"}'
    action, item_id, sections = state.calls[-1]
    assert (action, item_id) == ("export", 42)
    keys = {key for key, _, _ in dashboard.devops_export.SECTIONS}
    assert set(sections) == keys - {"verortung"} and sections["stand"] == "x"
    assert "verortung" not in sections and len(sections["todos"]) == 20000
    result, _ = api_post(handler, "/api/item/42/attachments", {"sections": {}})
    assert result["code"] == 200 and state.calls[-1][0] == "attachments"


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"token": "falsch"}, 403),
        ({"token": ""}, 403),
        ({"origin": "https://evil.example"}, 403),
        ({"origin": None}, 403),
        ({"host": "evil.example"}, 400),
        ({"ctype": "application/x-www-form-urlencoded"}, 415),
        ({"ctype": "text/plain"}, 415),
        ({"length": 10**7}, 413),
        ({"body": b"kein json"}, 400),
        ({"body": b'{"sections": 5}'}, 400),
        ({"body": b'{"anders": {}}'}, 400),
    ],
)
def test_post_api_rejects_foreign_or_malformed_requests_without_acting(kwargs, code):
    state = ApiState()
    handler = dashboard.make_handler(state, 8765)
    args = {"ctype": "application/json", "body": b'{"sections": {}}', **kwargs}
    result, _ = post_json(handler, "/api/item/42/export", **args)
    assert result["code"] == code and state.calls == []


def test_post_api_rejects_bad_paths_and_hides_failures():
    state = ApiState()
    handler = dashboard.make_handler(state, 8765)
    for path in ("/api/item/0/export", "/api/item/42/anderes", "/api/items"):
        result, _ = api_post(handler, path, {"sections": {}})
        assert result["code"] == 404 and state.calls == []

    class Failing(ApiState):
        def api_export(self, item_id, sections):
            raise BrainError("PRIVATER PFAD")

    result, content = api_post(
        dashboard.make_handler(Failing(), 8765), "/api/item/42/export", {"sections": {}}
    )
    assert result["code"] == 503 and "PRIVATER" not in content
