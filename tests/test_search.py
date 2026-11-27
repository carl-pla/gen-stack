def test_finds_content_case_insensitive(vault, run):
    code, out, _ = run("search", "VISUM")
    assert code == 0
    assert "01_Projekte/Projekt Alpha.md:9: Mit [[Jörg Müller]] besprochen." in out
    assert "Personen/Jörg Müller.md" in out


def test_filename_hits_first(vault, run_json):
    code, hits, _ = run_json("search", "alpha")
    assert code == 0
    assert hits[0] == {"path": "01_Projekte/Projekt Alpha.md", "line": 0, "text": "Projekt Alpha"}
    assert any(h["line"] > 0 for h in hits[1:])


def test_umlaut_query_matches_nfd_filename(vault, run_json):
    _, hits, _ = run_json("search", "Müller")
    assert {
        "path": "02_Bereiche/Netzwerk/Personen/Jörg Müller.md",
        "line": 0,
        "text": "Jörg Müller",
    } in hits


def test_never_searches_passwords(vault, run_json):
    _, hits, _ = run_json("search", "PIN")
    assert all(not h["path"].startswith("Passwörter") for h in hits or [])


def test_type_filter(vault, run_json):
    _, hits, _ = run_json("search", "visum", "--type", "person")
    assert {h["path"] for h in hits} == {"02_Bereiche/Netzwerk/Personen/Jörg Müller.md"}


def test_folder_filter(vault, run_json):
    _, hits, _ = run_json("search", "notiz", "--folder", "04_Archiv")
    assert {h["path"] for h in hits} == {"04_Archiv/Notiz.md"}


def test_limit(vault, run_json):
    _, hits, _ = run_json("search", "a", "--limit", "2")
    assert len(hits) == 2


def test_no_hits_exit_1(vault, run):
    code, out, err = run("search", "xyz-gibt-es-nicht")
    assert code == 1
    assert out == ""
    assert "Keine Treffer" in err


def test_full_text_includes_code_blocks(vault, run):
    # Suche ist Volltext: auch Code-Blöcke werden gefunden (nur Links ignorieren Code)
    code, out, _ = run("search", "Code Link")
    assert code == 0
    assert "Projekt Alpha.md" in out
