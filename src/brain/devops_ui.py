"""Statische Auslieferung der gebauten Oberfläche (/neu/). Nur lesen, nur feste Pfade."""

from __future__ import annotations

import re
from pathlib import Path

UI_DIR = Path(__file__).parent / "dashboard_ui"

# Das gebaute Bundle kommt aus dem eigenen Ordner ('self'); Astryx setzt Inline-Styles.
# Kein Skript von außen, keine Verbindung außer zum eigenen lokalen Server.
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
    "form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
)

TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
}
ROUTE = re.compile(r"/neu/?|/neu/(assets/[A-Za-z0-9._-]+)")


def asset(path: str, root: Path = UI_DIR) -> tuple[bytes, str] | None:
    """(Inhalt, Content-Type) für /neu/… oder None; nie außerhalb des UI-Ordners."""
    match = ROUTE.fullmatch(path)
    if match is None:
        return None
    file = root / (match.group(1) or "index.html")
    kind = TYPES.get(file.suffix)
    try:
        if kind is None or file.is_symlink() or not file.is_file():
            return None
        if root.resolve() not in file.resolve().parents:
            return None
        return file.read_bytes(), kind
    except OSError:
        return None
