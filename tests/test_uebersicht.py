"""Die grafische Übersichtsseite ist offline und kennzeichnet geplante Funktionen."""

from html.parser import HTMLParser
from pathlib import Path


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.external = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag in {"script", "iframe", "img", "link", "form"}:
            self.external.append(tag)
        if any(name.startswith("on") for name in attrs):
            self.external.append("event handler")
        if tag == "meta" and attrs.get("http-equiv", "").casefold() == "refresh":
            self.external.append("refresh")


def test_offline_overview_sections_and_navigation():
    path = Path(__file__).resolve().parent.parent / "docs" / "uebersicht.html"
    text = path.read_text(encoding="utf-8")
    page = Page()
    page.feed(text)
    assert {"workflow", "struktur", "zusammenarbeit", "zugriff"} <= page.ids
    assert page.links and all(link.startswith("#") and link[1:] in page.ids for link in page.links)
    assert not page.external
    assert "Geplant, noch nicht implementiert" in text
    assert "keinen Shared-Brain-Konnektor" in text
    assert "Vermittlungsdienst" in text and "Privater Eingang" in text
    assert "Kein zusätzliches Repo pro privatem Austausch" in text
    assert "Übersicht im 2brain" in text and "Offline-Stand" in text
    assert "Anzeigenamen und Work Items sind kein vollständiger" in text
    assert "Geschützte Branches begrenzen Änderungen, nicht den Lesezugriff" in text
