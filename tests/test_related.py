def test_related_groups(vault, run_json):
    code, data, _ = run_json("related", "Projekt Alpha")
    assert code == 0
    assert data["path"] == "01_Projekte/Projekt Alpha.md"
    assert data["up"] == [{"target": "MOC Projekte", "path": "99_Meta/MOCs/MOC Projekte.md"}]
    assert data["related"] == [
        {"target": "Konzept Beta", "path": "03_Wissen/Konzepte/Konzept Beta.md"},
        {"target": "Fehlt", "path": None},
    ]
    assert data["links"] == [
        {"target": "Jörg Müller", "path": "02_Bereiche/Netzwerk/Personen/Jörg Müller.md"}
    ]
    assert data["backlinks"] == [
        "02_Bereiche/Netzwerk/Personen/Jörg Müller.md",
        "03_Wissen/Konzepte/Konzept Beta.md",
        "99_Meta/MOCs/MOC Projekte.md",
    ]


def test_code_block_links_ignored(vault, run_json):
    _, data, _ = run_json("related", "Projekt Alpha")
    assert all(e["target"] != "Code Link" for e in data["links"])


def test_block_list_related(vault, run_json):
    _, data, _ = run_json("related", "Konzept Beta")
    assert data["related"] == [{"target": "Projekt Alpha", "path": "01_Projekte/Projekt Alpha.md"}]
    assert data["backlinks"] == ["01_Projekte/Projekt Alpha.md"]


def test_text_output_marks_unresolved(vault, run):
    code, out, _ = run("related", "Projekt Alpha")
    assert code == 0
    assert "Fehlt  (nicht aufgelöst)" in out
    assert "backlinks:" in out


def test_related_not_found(vault, run):
    code, _, err = run("related", "Gibt es nicht")
    assert code == 1
    assert "keine Notiz" in err
