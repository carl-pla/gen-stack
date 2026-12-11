"""Export von Azure-DevOps-Items und Anhängen: Policy, Sicherheit, Format. Kein Netz."""

import io
import zipfile
from dataclasses import replace
from datetime import datetime

import pytest

from brain import devops_dashboard as dashboard
from brain import devops_export as export
from brain import policy as pol
from brain.quellen.azdevops import AzDevOps
from brain.vault import BrainError

DEPT = dashboard.DASHBOARD_DEPARTMENT
EXPORT_DIR = "02_Bereiche/Business/Siemens/AzureDevOps_Items"
BASE = "https://example.test"
ATT = f"{BASE}/_apis/wit/attachments/"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 8


def make_policy(vault, **changes):
    cfg = pol.Quelle(
        aktiv=True,
        url=BASE,
        projekt="Test",
        abteilungen=(DEPT,),
        export_ordner=EXPORT_DIR,
    )
    return pol.Policy(vault=str(vault), azdevops=replace(cfg, **changes))


def work_item(item_id=42, typ="Bug", title="Ein Titel"):
    return {
        "id": item_id,
        "fields": {
            "System.TeamProject": "Test",
            "System.AssignedTo": {"displayName": f"A ({DEPT})"},
            "System.WorkItemType": typ,
            "System.Title": title,
            "System.State": "Active",
            "System.Description": "<p>Beschreibung</p>",
            "System.Tags": "doku-im-review",
        },
    }


class FakeClient:
    def __init__(self, files=None):
        self.files = files or {}
        self.downloads = []

    def web_url(self, item_id):
        return f"{BASE}/Test/_workitems/edit/{item_id}"

    def download_attachment(self, att):
        self.downloads.append(att["name"])
        data = self.files[att["name"]]
        if isinstance(data, BrainError):
            raise data
        return data


def att(name):
    return {"name": name, "url": f"{ATT}{name}", "groesse": 1}


def zip_bytes(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return buf.getvalue()


def item_folder(vault, typ="Bug", item_id=42, title="Ein Titel"):
    return vault / EXPORT_DIR / typ / f"{item_id} {title}"


# --- Policy ---------------------------------------------------------------------------
def test_export_requires_folder_and_department(vault):
    assert make_policy(vault).allows("devops_export")
    assert not make_policy(vault, export_ordner="").allows("devops_export")
    assert not make_policy(vault, abteilungen=()).allows("devops_export")
    assert not make_policy(vault, aktiv=False).allows("devops_export")
    with pytest.raises(BrainError, match="export_ordner"):
        make_policy(vault, export_ordner="").require("devops_export")


@pytest.mark.parametrize("value", ["/abs/pfad", "../raus", "a/../../b", "C:/x", "a\\b"])
def test_export_folder_must_be_relative_vault_path(value):
    with pytest.raises(BrainError, match="export_ordner"):
        pol.from_dict({"azdevops": {"export_ordner": value}})


def test_export_folder_roundtrips_and_is_not_in_repo_defaults(vault):
    policy = make_policy(vault)
    again = pol.from_dict(pol.to_dict(policy))
    assert again.azdevops.export_ordner == EXPORT_DIR
    assert pol.Policy().azdevops.export_ordner == ""


def test_claude_settings_ask_for_export_and_deny_when_blocked(vault):
    allowed = pol.claude_settings(make_policy(vault))["permissions"]
    assert "Bash(brain devops export:*)" in allowed["ask"]
    assert "Bash(brain devops export:*)" not in allowed["allow"]
    blocked = pol.claude_settings(make_policy(vault, export_ordner=""))["permissions"]
    assert "Bash(brain devops export:*)" in blocked["deny"]


def test_export_update_requires_scoped_permission_and_confirmation(vault):
    policy = make_policy(vault)
    path = export.export_item(vault, policy, FakeClient(), work_item(), {}, None, None, None)
    original = export.read_export(vault, policy, path)
    revised = original["text"] + "\n## Auswertung\nErgebnis\n"
    with pytest.raises(BrainError, match="nicht freigegeben"):
        export.update_export(vault, policy, path, revised, original["sha256"], confirmed=True)
    allowed = replace(
        policy, azdevops=replace(policy.azdevops, export_bearbeiten=True), modus="einsortieren"
    )
    assert not replace(allowed, modus="aus").allows("devops_export_bearbeiten")
    with pytest.raises(BrainError, match="Bestätigung"):
        export.update_export(vault, allowed, path, revised, original["sha256"], confirmed=False)
    assert export.read_export(vault, allowed, path) == original
    assert (
        export.update_export(vault, allowed, path, revised, original["sha256"], confirmed=True)
        == path
    )
    assert export.read_export(vault, allowed, path)["text"] == revised
    with pytest.raises(BrainError, match="seit der Vorschau geändert"):
        export.update_export(vault, allowed, path, revised, original["sha256"], confirmed=True)


def test_export_update_rejects_modified_metadata_and_outside_paths(vault):
    policy = replace(make_policy(vault, export_bearbeiten=True), modus="einsortieren")
    path = export.export_item(vault, policy, FakeClient(), work_item(), {}, None, None, None)
    original = export.read_export(vault, policy, path)
    with pytest.raises(BrainError, match="Frontmatter"):
        export.update_export(
            vault,
            policy,
            path,
            original["text"].replace("source_category: export", "source_category: other"),
            original["sha256"],
            confirmed=True,
        )
    for bad_path in (
        "../Export 42.md",
        "Passwörter/Export 42.md",
        f"{EXPORT_DIR}/Bug/../Export 42.md",
    ):
        with pytest.raises(BrainError):
            export.read_export(vault, policy, bad_path)
    assert export.read_export(vault, policy, path) == original


def test_export_update_policy_roundtrip_and_tool_gating(vault, monkeypatch):
    from brain import mcp_server

    policy = replace(make_policy(vault, export_bearbeiten=True), modus="einsortieren")
    assert pol.from_dict(pol.to_dict(policy)).allows("devops_export_bearbeiten")
    assert not make_policy(vault).allows("devops_export_bearbeiten")
    assert "Bash(brain devops aktualisieren:*)" in pol.claude_settings(policy)["permissions"]["ask"]
    monkeypatch.setattr(pol, "load", lambda: policy)
    tools = mcp_server.tools(policy)
    path = export.export_item(vault, policy, FakeClient(), work_item(), {}, None, None, None)
    original = tools["devops_export_lesen"](path)
    with pytest.raises(BrainError, match="Bestätigung"):
        tools["devops_export_aktualisieren"](path, original["text"], original["sha256"], False)
    monkeypatch.setattr(pol, "load", lambda: make_policy(vault))
    with pytest.raises(BrainError, match="nicht freigegeben"):
        tools["devops_export_aktualisieren"](path, original["text"], original["sha256"], True)
    assert "devops_export_aktualisieren" not in mcp_server.tools(make_policy(vault))
    monkeypatch.setattr(pol, "load", lambda: policy)
    revised = original["text"] + "\nErgebnis\n"
    assert tools["devops_export_aktualisieren"](path, revised, original["sha256"], True)[
        "gespeichert"
    ]
    assert tools["devops_export_lesen"](path)["text"] == revised


def test_existing_devops_prompt_requires_preview_and_matching_hash(vault):
    from brain import setup

    policy = replace(make_policy(vault), modus="einsortieren")
    prompt = vault / ".github" / "prompts" / "devops-topics.prompt.md"
    prompt.parent.mkdir(parents=True)
    prompt.write_text("Alter Prompt\n", encoding="utf-8")
    preview = setup.devops_prompt(vault, policy)
    assert "Alter Prompt" in preview["diff"] and not preview["gespeichert"]
    with pytest.raises(BrainError, match="seit der Vorschau geändert"):
        setup.devops_prompt(vault, policy, apply=True)
    prompt.write_text("Anderweitig geändert\n", encoding="utf-8")
    with pytest.raises(BrainError, match="seit der Vorschau geändert"):
        setup.devops_prompt(vault, policy, expected=preview["sha256"], apply=True)
    current = setup.devops_prompt(vault, policy)
    result = setup.devops_prompt(vault, policy, expected=current["sha256"], apply=True)
    assert result["gespeichert"]
    assert "devops_export_aktualisieren" in prompt.read_text(encoding="utf-8")


# --- Anhang-Download ------------------------------------------------------------------
@pytest.mark.parametrize(
    "url",
    [
        "https://evil.test/_apis/wit/attachments/x",
        "https://example.test.evil.test/_apis/wit/attachments/x",
        "http://example.test/_apis/wit/attachments/x",
        "https://user@example.test/_apis/wit/attachments/x",
        "https://example.test:8443/_apis/wit/attachments/x",
        "https://example.test/other/path",
        "https://example.test/_apis/wit/attachments/../../secret",
        "",
    ],
)
def test_foreign_attachment_urls_never_get_credentials(url):
    client = AzDevOps(
        make_policy(None).azdevops,
        "geheim",
        transport=lambda *args: pytest.fail("kein Netzzugriff erlaubt"),
    )
    with pytest.raises(BrainError, match="außerhalb"):
        client.download_attachment({"name": "x", "url": url, "groesse": 1})


def test_download_uses_validated_url_and_size_limit():
    calls = []

    def transport(method, url, headers, body):
        calls.append(url)
        return 200, {}, b"inhalt"

    client = AzDevOps(make_policy(None).azdevops, "t", transport=transport)
    data = client.download_attachment({"name": "a", "url": f"{ATT}g?fileName=a.txt", "groesse": 6})
    assert data == b"inhalt" and calls[0].startswith(f"{ATT}g?download=true")
    with pytest.raises(BrainError, match="zu groß"):
        client.download_attachment({"name": "a", "url": f"{ATT}g", "groesse": 10**9})


def test_attachments_reads_only_attached_files():
    item = {
        "id": 42,
        "relations": [
            {
                "rel": "AttachedFile",
                "url": f"{ATT}g",
                "attributes": {"name": "a.txt", "resourceSize": 5},
            },
            {"rel": "ArtifactLink", "url": "vstfs:///x"},
        ],
    }
    client = AzDevOps(make_policy(None).azdevops, "t")
    client.http.get = lambda *a, **k: item
    assert client.attachments(42) == [{"name": "a.txt", "url": f"{ATT}g", "groesse": 5}]


# --- Speichern ------------------------------------------------------------------------
def test_save_text_pdf_and_image_and_never_overwrite(vault, monkeypatch):
    monkeypatch.setattr(export, "_pdf_text", lambda data: "PDF-Inhalt")
    client = FakeClient({"n.txt": b"Notiz", "d.pdf": b"%PDF", "b.png": PNG})
    policy = make_policy(vault)
    names = ["n.txt", "d.pdf", "b.png"]
    first = export.save_attachments(vault, policy, client, work_item(), [att(n) for n in names])
    assert [r.status for r in first] == ["gespeichert"] * 3
    folder = item_folder(vault) / "anhaenge"
    assert (folder / "n.txt.md").read_text() == "Notiz"
    assert "PDF-Inhalt" in (folder / "d.pdf.md").read_text()
    assert (folder / "b.png").read_bytes() == PNG
    (folder / "n.txt.md").write_text("von Hand geändert")
    again = export.save_attachments(vault, policy, client, work_item(), [att("n.txt")])
    assert again[0].status == "vorhanden"
    assert (folder / "n.txt.md").read_text() == "von Hand geändert"


def test_unsupported_dangerous_and_broken_files_are_reported(vault, monkeypatch):
    def no_pdf(data):
        raise BrainError("PDF enthält keinen Text (gescannt?)")

    monkeypatch.setattr(export, "_pdf_text", no_pdf)
    client = FakeClient(
        {
            "x.exe": b"MZ",
            "s.pdf": b"%PDF",
            "f.png": b"kein bild",
            "t.txt": b"a\x00b",
            "k.docx": b"PK",
            "n.zip.7z": b"7z",
            "weg.txt": BrainError("Azure: nicht gefunden"),
        }
    )
    results = export.save_attachments(
        vault, make_policy(vault), client, work_item(), [att(n) for n in client.files]
    )
    by = {r.name: r for r in results}
    assert by["x.exe"].status == "übersprungen" and "Sicherheit" in by["x.exe"].detail
    assert "gescannt" in by["s.pdf"].detail
    assert "passt nicht" in by["f.png"].detail
    assert "Binär" in by["t.txt"].detail
    assert "nicht unterstützt" in by["k.docx"].detail
    assert "Archive" in by["n.zip.7z"].detail
    assert by["weg.txt"].status == "fehler"
    assert not list((item_folder(vault) / "anhaenge").iterdir())


def test_missing_pdf_library_is_reported_not_raised(vault, monkeypatch):
    import builtins

    real = builtins.__import__

    def fake(name, *args, **kwargs):
        if name == "pypdf":
            raise ImportError
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake)
    client = FakeClient({"d.pdf": b"%PDF"})
    result = export.save_attachments(vault, make_policy(vault), client, work_item(), [att("d.pdf")])
    assert result[0].status == "übersprungen" and "pypdf" in result[0].detail


def test_zip_extracts_safe_members_and_flags_the_rest(vault):
    data = zip_bytes(
        {
            "ok.md": "# Ok",
            "../evil.txt": "raus",
            "/abs.txt": "abs",
            "inner.zip": zip_bytes({"a.txt": "x"}),
            "tool.exe": "MZ",
            "bild.png": PNG,
        }
    )
    client = FakeClient({"paket.zip": data})
    results = export.save_attachments(
        vault, make_policy(vault), client, work_item(), [att("paket.zip")]
    )
    by = {r.name.split(" → ")[1]: r for r in results}
    assert by["ok.md"].status == "gespeichert" and by["bild.png"].status == "gespeichert"
    assert by["../evil.txt"].status == "übersprungen" and by["/abs.txt"].status == "übersprungen"
    assert "Archive" in by["inner.zip"].detail and "Sicherheit" in by["tool.exe"].detail
    folder = item_folder(vault) / "anhaenge"
    assert sorted(p.name for p in folder.iterdir()) == ["paket_bild.png", "paket_ok.md"]
    assert not (vault / EXPORT_DIR / "evil.txt").exists() and not (vault / "evil.txt").exists()


def test_zip_limits_and_bad_archives(vault, monkeypatch):
    monkeypatch.setattr(export, "MAX_ZIP_FILES", 2)
    many = zip_bytes({f"{i}.txt": "x" for i in range(3)})
    client = FakeClient({"viele.zip": many, "kaputt.zip": b"kein zip"})
    results = export.save_attachments(
        vault, make_policy(vault), client, work_item(), [att("viele.zip"), att("kaputt.zip")]
    )
    assert [r.status for r in results] == ["übersprungen", "übersprungen"]
    assert "mehr als" in results[0].detail and "nicht lesbar" in results[1].detail


def test_zip_bomb_ratio_is_rejected(vault):
    bomb = zip_bytes({"gross.txt": "0" * 5_000_000})
    client = FakeClient({"b.zip": bomb})
    results = export.save_attachments(
        vault, make_policy(vault), client, work_item(), [att("b.zip")]
    )
    assert results[0].status == "übersprungen"


# --- Zielordner -----------------------------------------------------------------------
def test_target_is_type_then_item_and_created_only_on_use(vault):
    assert not (vault / "02_Bereiche/Business").exists()
    path = export.export_item(
        vault, make_policy(vault), FakeClient(), work_item(), {}, [], [], None,
        now=datetime(2026, 1, 2),
    )  # fmt: skip
    assert path == f"{EXPORT_DIR}/Bug/42 Ein Titel/Export 42.md"
    assert (vault / path).is_file()
    other = export.export_item(
        vault, make_policy(vault), FakeClient(), work_item(7, "Task", "Aufgabe"), {}, [], [], None
    )
    assert other == f"{EXPORT_DIR}/Task/7 Aufgabe/Export 7.md"


def test_existing_item_folder_is_reused_when_title_changes(vault):
    policy = make_policy(vault)
    export.export_item(vault, policy, FakeClient(), work_item(), {}, [], [], None)
    renamed = work_item(title="Neuer Titel")
    export.save_attachments(vault, policy, FakeClient({"a.txt": b"x"}), renamed, [att("a.txt")])
    assert (item_folder(vault) / "anhaenge" / "a.txt.md").is_file()
    assert not item_folder(vault, title="Neuer Titel").exists()


def test_export_without_policy_folder_writes_nothing(vault):
    policy = make_policy(vault, export_ordner="")
    with pytest.raises(BrainError, match="export_ordner"):
        export.export_item(vault, policy, FakeClient(), work_item(), {}, [], [], None)
    with pytest.raises(BrainError, match="export_ordner"):
        export.save_attachments(vault, policy, FakeClient(), work_item(), [])
    assert not (vault / "02_Bereiche/Business").exists()


def test_export_into_blocked_folder_is_refused(vault):
    policy = make_policy(vault, export_ordner="Passwörter/Export")
    with pytest.raises(BrainError, match="gesperrt"):
        export.export_item(vault, policy, FakeClient(), work_item(), {}, [], [], None)
    assert not (vault / "Passwörter" / "Export").exists()


def test_symlink_in_target_path_is_refused(vault, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (vault / "02_Bereiche" / "Business").mkdir(parents=True)
    (vault / "02_Bereiche" / "Business" / "Siemens").symlink_to(outside)
    with pytest.raises(BrainError, match="Symlink"):
        export.export_item(vault, make_policy(vault), FakeClient(), work_item(), {}, [], [], None)
    assert list(outside.iterdir()) == []


def test_hostile_titles_cannot_escape(vault):
    item = work_item(title="../../../etc/passwd")
    path = export.export_item(vault, make_policy(vault), FakeClient(), item, {}, [], [], None)
    assert (vault / path).resolve().is_relative_to((vault / EXPORT_DIR).resolve())
    assert ".." not in path


# --- Format ---------------------------------------------------------------------------
def test_export_follows_template_and_marks_missing(vault):
    policy = make_policy(vault)
    files = [
        export.FileResult(
            "a.txt", "gespeichert", "", f"{EXPORT_DIR}/Bug/42 Ein Titel/anhaenge/a.txt.md"
        ),
        export.FileResult(
            "x.exe", "übersprungen", "Dateityp aus Sicherheitsgründen nicht übernommen"
        ),
    ]
    path = export.export_item(
        vault, policy, FakeClient(), work_item(),
        {"verortung": "SIPS-123", "todos": "- [ ] Eigene Aufgabe"},
        [{"label": "Feld", "feld": "Custom.X", "wert": "Wert"}], ["- 2026-01-01 A: Status"], files,
        now=datetime(2026, 1, 2),
    )  # fmt: skip
    text = (vault / path).read_text(encoding="utf-8")
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    assert headings[:7] == [
        "## 🫆 Verortung / ID",
        "## 📍 Aktueller Stand / Nächster Schritt",
        "## 🤝 Entscheidungen, Absprachen, Anmerkungen",
        "## ✅ To-dos und offene Fragen",
        "## 🔤 Terminologie",
        "## 🛠️ Fachliche Grundlagen",
        "## ❓ Offene Fragen",
    ]
    assert "SIPS-123" in text and "- [ ] Eigene Aufgabe" in text
    assert "- [ ] Prüfen, ob Tooltips notwendig" in text
    assert (
        text.count(export.MISSING) == 2
    )  # nur Terminologie und Offene Fragen sind nicht ableitbar
    assert 'source_id: "azdevops:42"' in text and "source_system: azdevops" in text
    assert "Doku-Status: Im Review" in text and "Work-Item-Daten" not in text
    assert "a.txt: gespeichert" in text and "x.exe: übersprungen" in text
    assert "Anhänge wurden nicht geladen" not in text


def test_prefill_uses_azure_fields_and_explicit_input_wins(vault):
    item = work_item()
    item["fields"]["System.AreaPath"] = "Test\\Doku"
    rows = [{"label": "SIPS-ID", "feld": "Custom.Sips", "wert": "S-1"}]
    pre = export.prefill_sections(item, f"{BASE}/x/42", rows, ["- 2026-01-01 A: Status"])
    assert pre["verortung"].startswith(f"Azure-Item: {BASE}/x/42")
    assert "Bereich: Test\\Doku" in pre["verortung"] and "**SIPS-ID**: S-1" in pre["verortung"]
    assert "Doku-Status: Im Review" in pre["stand"] and pre["entscheidungen"].startswith("- 2026")
    assert "### Beschreibung\nBeschreibung" in pre["grundlagen"]
    assert "terminologie" not in pre and "fragen" not in pre

    path = export.export_item(
        vault, make_policy(vault), FakeClient(), item, {"stand": ""}, rows, [], None
    )
    text = (vault / path).read_text(encoding="utf-8")
    assert "**SIPS-ID**: S-1" in text and "Zuletzt geändert" not in text  # leerer Stand bleibt leer


def test_list_exports_reads_local_items_only(vault):
    policy = make_policy(vault)
    export.export_item(vault, policy, FakeClient(), work_item(), {}, [], [], None)
    export.export_item(vault, policy, FakeClient(), work_item(7, "Task", "Zweit"), {}, [], [], None)
    (vault / EXPORT_DIR / "Bug" / "42 Ein Titel" / "notiz.md").write_text("x", encoding="utf-8")
    rows = export.list_exports(vault, policy)
    assert [r["id"] for r in rows] == [42, 7]
    assert rows[0]["typ"] == "Bug" and rows[0]["titel"] == "Ein Titel"
    assert rows[0]["url"] == f"{BASE}/Test/_workitems/edit/42"
    assert rows[0]["pfad"] == f"{EXPORT_DIR}/Bug/42 Ein Titel/Export 42.md"
    with pytest.raises(BrainError, match="nicht freigegeben"):
        export.list_exports(vault, make_policy(vault, export_ordner=""))


def test_ablage_command_is_read_only_allowed_when_export_is_enabled(vault):
    on = pol.claude_settings(make_policy(vault))["permissions"]
    off = pol.claude_settings(make_policy(vault, export_ordner=""))["permissions"]
    assert "Bash(brain devops ablage:*)" in on["allow"]
    assert "Bash(brain devops ablage:*)" in off["deny"]


def test_export_marks_attachments_not_loaded_and_failed_sources(vault):
    path = export.export_item(
        vault, make_policy(vault), FakeClient(), work_item(), {}, None, None, None
    )
    text = (vault / path).read_text(encoding="utf-8")
    assert "Anhänge wurden nicht geladen" in text
    assert "Abruf fehlgeschlagen" in text and "Verlauf: Abruf fehlgeschlagen" in text


def test_second_export_is_refused_and_keeps_file(vault):
    policy = make_policy(vault)
    path = export.export_item(
        vault, policy, FakeClient(), work_item(), {"stand": "alt"}, [], [], None
    )
    with pytest.raises(BrainError, match="existiert bereits"):
        export.export_item(vault, policy, FakeClient(), work_item(), {"stand": "neu"}, [], [], None)
    assert "alt" in (vault / path).read_text(encoding="utf-8")


# --- Ablauf für CLI/MCP ---------------------------------------------------------------
def test_run_export_checks_scope_before_writing(vault):
    policy = make_policy(vault)
    client = FakeClient()
    client.http = type("H", (), {"get": lambda self, *a, **k: work_item()})()
    client._v = lambda: {}
    client.additional_info = lambda *a: []
    client._verlauf = lambda *a: []
    path, files = export.run_export(client, policy, 42, DEPT, {"stand": "x"}, root=vault)
    assert files is None and (vault / path).is_file()

    foreign = work_item()
    foreign["fields"]["System.AssignedTo"] = {"displayName": "B (ANDERE ABT)"}
    client.http = type("H", (), {"get": lambda self, *a, **k: foreign})()
    with pytest.raises(BrainError, match="Scope"):
        export.run_export(client, policy, 42, DEPT, root=vault)
    with pytest.raises(BrainError, match="nicht lokal freigegeben"):
        export.run_export(client, make_policy(vault, abteilungen=("X",)), 42, DEPT, root=vault)
