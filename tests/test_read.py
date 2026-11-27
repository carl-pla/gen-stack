from conftest import FILES


def test_read_by_name(vault, run):
    code, out, _ = run("read", "Projekt Alpha")
    assert code == 0
    assert out == FILES["01_Projekte/Projekt Alpha.md"]


def test_read_case_insensitive_and_with_suffix(vault, run):
    code, out, _ = run("read", "projekt alpha.md")
    assert code == 0
    assert "Visum beantragen" in out


def test_read_nfc_name_finds_nfd_file(vault, run_json):
    code, note, _ = run_json("read", "Jörg Müller")
    assert code == 0
    assert note["path"] == "02_Bereiche/Netzwerk/Personen/Jörg Müller.md"
    assert note["frontmatter"]["type"] == "person"


def test_read_by_path(vault, run):
    code, out, _ = run("read", "04_Archiv/Notiz")
    assert code == 0
    assert "Alte Notiz" in out


def test_ambiguous_lists_candidates(vault, run):
    code, _, err = run("read", "Notiz")
    assert code == 1
    assert "mehrdeutig" in err
    assert "04_Archiv/Notiz.md" in err
    assert "05_Journal/Notiz.md" in err


def test_not_found(vault, run):
    code, _, err = run("read", "Gibt es nicht")
    assert code == 1
    assert "keine Notiz" in err


def test_path_escape_blocked(vault, run, tmp_path):
    (tmp_path / "draussen.md").write_text("geheim", encoding="utf-8")
    code, out, err = run("read", "../draussen.md")
    assert code == 2
    assert out == ""
    assert "innerhalb des Vaults" in err


def test_passwords_blocked(vault, run):
    code, out, _ = run("read", "Passwörter/Geheim")
    assert code == 2
    assert out == ""
    code, out, _ = run("read", "Geheim")
    assert code == 1
    assert out == ""


def test_frontmatter_only(vault, run, run_json):
    code, out, _ = run("read", "Projekt Alpha", "--frontmatter")
    assert code == 0
    assert "type: projekt" in out
    assert "Visum" not in out
    _, note, _ = run_json("read", "Projekt Alpha", "--frontmatter")
    assert "content" not in note
    assert note["frontmatter"]["up"] == "[[MOC Projekte]]"
