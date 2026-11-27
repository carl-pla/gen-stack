import pytest


@pytest.fixture
def inbox_note(vault):
    path = vault / "00_Inbox" / "2026-11-26 0905 Idee.md"
    path.write_text("---\ncreated: 2026-11-26\nsource: brain-cli\n---\n\nIdee\n", encoding="utf-8")
    return path


def test_dry_run_changes_nothing(vault, run, inbox_note):
    code, out, _ = run("move", "2026-11-26 0905 Idee", "03_Wissen/Konzepte")
    assert code == 0
    assert "Trockenlauf" in out
    assert inbox_note.exists()
    assert not (vault / "03_Wissen/Konzepte" / inbox_note.name).exists()


def test_apply_moves(vault, run, inbox_note):
    code, out, _ = run("move", "2026-11-26 0905 Idee", "03_Wissen/Konzepte", "--apply")
    assert code == 0
    assert "verschoben" in out
    assert not inbox_note.exists()
    assert "Idee" in (vault / "03_Wissen/Konzepte" / inbox_note.name).read_text(encoding="utf-8")


def test_never_overwrites(vault, run, inbox_note):
    existing = vault / "03_Wissen/Konzepte" / inbox_note.name
    existing.write_text("alt", encoding="utf-8")
    code, _, err = run("move", "00_Inbox/2026-11-26 0905 Idee", "03_Wissen/Konzepte", "--apply")
    assert code == 1
    assert "überschrieben" in err
    assert existing.read_text(encoding="utf-8") == "alt"
    assert inbox_note.exists()


@pytest.mark.parametrize(
    "folder", ["Passwörter", "00_Inbox", "../draussen", "/tmp", "Gibt/es/nicht", ""]
)
def test_bad_target_rejected(vault, run, inbox_note, folder):
    code, _, _ = run("move", "2026-11-26 0905 Idee", folder, "--apply")
    assert code == 2
    assert inbox_note.exists()


@pytest.mark.parametrize("name", ["Projekt Alpha", "README"])
def test_only_inbox_notes_movable(vault, run, name):
    code, _, _ = run("move", name, "03_Wissen/Konzepte", "--apply")
    assert code == 2
    assert (vault / "01_Projekte/Projekt Alpha.md").exists()
    assert (vault / "00_Inbox/README.md").exists()


def test_set_dry_run_then_apply(vault, run, inbox_note):
    args = ("set", "2026-11-26 0905 Idee", "type=wissen", "up=[[MOC Projekte]]", "tags=ki, agent")
    code, out, _ = run(*args)
    assert code == 0
    assert 'up: "[[MOC Projekte]]"' in out
    assert "tags: [ki, agent]" in out
    assert "type" not in inbox_note.read_text(encoding="utf-8")

    code, _, _ = run(*args, "--apply")
    assert code == 0
    text = inbox_note.read_text(encoding="utf-8")
    assert text == (
        "---\ncreated: 2026-11-26\nsource: brain-cli\n---\n\nIdee\n".replace(
            "source: brain-cli\n",
            'source: brain-cli\ntype: wissen\nup: "[[MOC Projekte]]"\ntags: [ki, agent]\n',
        )
    )


def test_set_never_changes_existing_field(vault, run, inbox_note):
    run("set", "2026-11-26 0905 Idee", "type=wissen", "--apply")
    before = inbox_note.read_text(encoding="utf-8")
    code, _, err = run("set", "2026-11-26 0905 Idee", "type=projekt", "--apply")
    assert code == 1
    assert "existiert schon" in err
    assert inbox_note.read_text(encoding="utf-8") == before


def test_set_rejects_foreign_notes_and_bad_input(vault, run, inbox_note):
    assert run("set", "Projekt Alpha", "type=wissen", "--apply")[0] == 2
    assert run("set", "2026-11-26 0905 Idee", "created=heute", "--apply")[0] == 2
    assert run("set", "2026-11-26 0905 Idee", "type", "--apply")[0] == 2
    assert run("set", "2026-11-26 0905 Idee", "up=[[Gibt es nicht]]", "--apply")[0] == 1
    assert "type" not in inbox_note.read_text(encoding="utf-8")


def test_move_to_inbox_archive_allowed(vault, run):
    (vault / "00_Inbox" / "archiv").mkdir()
    run("inbox", "add", "Roh aus Outlook")
    note = next((vault / "00_Inbox").glob("*Roh aus Outlook*")).stem
    code, _, err = run("move", note, "00_Inbox/archiv", "--apply")
    assert code == 0, err
    assert (vault / "00_Inbox" / "archiv" / f"{note}.md").exists()
    assert run("move", "README", "00_Inbox/archiv")[0] == 2
