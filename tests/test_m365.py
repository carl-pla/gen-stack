"""M365 gegen einen Fake-Graph: kein Netz, kein MSAL."""

from __future__ import annotations

import datetime as dt
import json

import pytest

from brain import policy as pol
from brain.m365 import graph as g
from brain.m365 import mail, pull, render, teams
from brain.vault import BrainError

M365_ON = '[schreiben]\nmodus = "inbox"\n[m365]\naktiv = true\n'


def iso(days_ago: float) -> str:
    t = dt.datetime.now(dt.UTC) - dt.timedelta(days=days_ago)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeGraph:
    """Antworten nach URL-Präfix. Werte: dict (200) oder (status, headers, dict)."""

    def __init__(self, routes: dict[str, object]) -> None:
        self.routes = routes
        self.seen: list[str] = []

    def __call__(self, url: str, headers: dict[str, str]):
        assert headers["Authorization"] == "Bearer test-token"
        self.seen.append(url)
        path = url.removeprefix(g.BASE + "/")
        for prefix in sorted(self.routes, key=len, reverse=True):
            if path.startswith(prefix):
                answer = self.routes[prefix]
                if callable(answer):
                    answer = answer()
                status, hdrs, body = answer if isinstance(answer, tuple) else (200, {}, answer)
                return status, hdrs, json.dumps(body).encode()
        return 404, {}, json.dumps({"error": {"code": "NotFound", "message": path}}).encode()


def client(routes: dict[str, object]) -> g.Graph:
    return g.Graph(token=lambda: "test-token", transport=FakeGraph(routes), sleep=lambda s: None)


MSG = {
    "id": "m1",
    "subject": "Projekt Alpha: Termin",
    "from": {"emailAddress": {"name": "Anna Beispiel", "address": "anna@example.com"}},
    "toRecipients": [{"emailAddress": {"name": "Ich", "address": "ich@example.com"}}],
    "receivedDateTime": iso(1),
    "bodyPreview": "Hallo, kurzer Termin",
    "body": {
        "contentType": "html",
        "content": "<html><style>p{}</style><p>Hallo,</p><p>Agenda: "
        '<a href="https://eur01.safelinks.protection.outlook.com/?url=https%3A%2F%2Fexample.com'
        '%2Fdoc%3Futm_source%3Dmail%26id%3D7&data=x">Doku</a></p>'
        "<p>Mail an bob@example.com</p></html>",
    },
}


def test_paging_follows_next_link():
    graph = client({
        "me/messages": {"value": [{"id": "1"}], "@odata.nextLink": f"{g.BASE}/page2"},
        "page2": {"value": [{"id": "2"}, {"id": "3"}]},
    })  # fmt: skip
    assert [m["id"] for m in graph.paged("me/messages")] == ["1", "2", "3"]
    assert [m["id"] for m in graph.paged("me/messages", limit=2)] == ["1", "2"]


def test_retry_on_429():
    answers = iter([(429, {"Retry-After": "1"}, {}), {"value": []}])
    graph = client({"me/messages": lambda: next(answers)})
    slept: list[float] = []
    graph.sleep = slept.append
    assert list(graph.paged("me/messages")) == []
    assert slept == [1.0]


def test_errors_have_hints():
    graph = client({"me": (403, {}, {"error": {"code": "Forbidden", "message": "nope"}})})
    with pytest.raises(BrainError, match="Admin-Consent"):
        graph.get("me")


def test_foreign_next_link_rejected():
    graph = client({"me/messages": {"value": [], "@odata.nextLink": "https://evil.example/x"}})
    with pytest.raises(BrainError, match="außerhalb"):
        list(graph.paged("me/messages"))


def test_render_mail_cleans_html_links_and_addresses():
    text = render.mail_markdown(MSG)
    assert "# Projekt Alpha: Termin" in text
    assert "Von: Anna Beispiel" in text
    assert "https://example.com/doc?id=7" in text  # Safelink aufgelöst, utm entfernt
    assert "safelinks" not in text and "utm_source" not in text
    assert "@example.com" not in text  # keine Adressen
    assert "p{}" not in text
    assert "<!-- m365:m1 -->" in text


def test_mail_list_filters_by_date_and_sender():
    old = {**MSG, "id": "m0", "receivedDateTime": iso(40)}
    other = {**MSG, "id": "m2", "from": {"emailAddress": {"name": "Bob", "address": "b@x.de"}}}
    graph = client({"me/messages": {"value": [MSG, other, old]}})
    assert [m["id"] for m in mail.list_messages(graph, days=7)] == ["m1", "m2"]
    assert [m["id"] for m in mail.list_messages(graph, days=7, sender="anna")] == ["m1"]
    url = graph.transport.seen[0]
    assert "%24filter=receivedDateTime%20ge" in url


def test_teams_messages_chronological_and_cut_by_date():
    graph = client({"me/chats/c1/messages": {"value": [
        {"id": "3", "createdDateTime": iso(0.1), "body": {"content": "neu"}},
        {"id": "2", "createdDateTime": iso(1), "body": {"content": "mittel"}},
        {"id": "1", "createdDateTime": iso(30), "body": {"content": "alt"}},
    ]}})  # fmt: skip
    assert [m["id"] for m in teams.chat_messages(graph, "c1", days=7)] == ["2", "3"]


def test_pull_mail_writes_via_inbox_and_dedupes(vault, set_policy):
    set_policy(M365_ON)
    graph = client({"me/messages/m1": MSG, "me/messages": {"value": [MSG]}})
    policy = pol.load()
    first = pull.pull_mails(vault, graph, policy, days=7)
    assert len(first) == 1 and first[0].startswith("00_Inbox/")
    content = (vault / first[0]).read_text(encoding="utf-8")
    assert "source: brain-cli" in content and "Anna Beispiel" in content
    assert pull.pull_mails(vault, graph, policy, days=7) == []  # schon abgeholt


def test_pull_blocked_when_inbox_write_forbidden(vault, set_policy):
    set_policy('[schreiben]\nmodus = "aus"\n[m365]\naktiv = true\n')
    with pytest.raises(BrainError, match="Gesperrt"):
        pull.pull_mails(vault, client({}), pol.load(), days=7)


def test_pull_chat(vault, set_policy):
    set_policy(M365_ON)
    graph = client({
        "me/chats/c1/messages": {"value": [
            {"id": "9", "createdDateTime": iso(0.5), "messageType": "message",
             "from": {"user": {"displayName": "Anna Beispiel"}},
             "body": {"contentType": "html", "content": "<p>Passt <b>morgen</b>?</p>"}},
        ]},
        "me/chats/c1": {"topic": "Projekt Alpha", "members": []},
    })  # fmt: skip
    path = pull.pull_chat(vault, graph, pol.load(), "c1", days=7)
    text = (vault / path).read_text(encoding="utf-8")
    assert "# Projekt Alpha" in text and "**Anna Beispiel**" in text and "Passt morgen?" in text
    assert pull.pull_chat(vault, graph, pol.load(), "c1", days=7) is None


def test_cli_mail_list_with_env_token(vault, run, set_policy, monkeypatch):
    set_policy(M365_ON)
    monkeypatch.setenv("GENSTACK_GRAPH_TOKEN", "test-token")
    monkeypatch.setattr(g, "urllib_transport", None)  # Sicherheitsnetz: nie echtes Netz
    fake = FakeGraph({"me/messages": {"value": [MSG]}})
    monkeypatch.setattr(g.Graph, "__init__", _patched_init(fake))
    code, out, err = run("m365", "mail", "list", "--since", "7d")
    assert code == 0, err
    assert "Projekt Alpha" in out and "Anna Beispiel" in out


def _patched_init(fake):
    def init(self, token, transport=None, sleep=None, base=g.BASE, calls=None):
        self.token, self.transport, self.sleep, self.base, self.calls = (
            token, fake, (lambda s: None), base, [])  # fmt: skip

    return init


@pytest.mark.parametrize(
    ("toml", "argv"),
    [
        ("[m365]\naktiv = false\n", ["m365", "mail", "list"]),
        ('[m365]\naktiv = true\nmail = "aus"\n', ["m365", "mail", "list"]),
        ('[m365]\naktiv = true\nteams = "aus"\n', ["m365", "teams", "chats"]),
        ('[schreiben]\nmodus = "aus"\n[m365]\naktiv = true\n', ["m365", "mail", "pull"]),
    ],
)
def test_cli_m365_blocked_by_policy(vault, run, set_policy, toml, argv):
    set_policy(toml)
    code, _, err = run(*argv)
    assert code == 2 and "Gesperrt durch Policy" in err


def test_login_without_app_registration_explains(run, set_policy):
    set_policy("[m365]\naktiv = true\n")
    code, _, err = run("m365", "login")
    assert code == 2 and "m365-app-registrierung" in err
