import pytest


@pytest.mark.parametrize(
    "argv",
    [["search", "x"], ["read", "x"], ["inbox", "add", "x"], ["related", "x"]],
)
def test_brain_path_missing(run, monkeypatch, argv):
    monkeypatch.delenv("BRAIN_PATH", raising=False)
    code, _, err = run(*argv)
    assert code == 2
    assert "BRAIN_PATH" in err


def test_brain_path_not_a_directory(run, monkeypatch, tmp_path):
    monkeypatch.setenv("BRAIN_PATH", str(tmp_path / "gibt-es-nicht"))
    code, _, err = run("search", "x")
    assert code == 2
    assert "kein Verzeichnis" in err
