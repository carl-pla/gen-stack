"""Kleiner JSON-HTTP-Client (Standardbibliothek) für die Quellen.

- TLS über die Standard-Zertifikate des Systems
  (unter Windows der Zertifikatsspeicher, inkl. Firmen-CA).
- Retries bei 429/502/503/504, Timeout, verständliche Fehler ohne Token im Text.
- `Transport` ist austauschbar, Tests laufen ohne Netz.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field

from brain.vault import BrainError

MAX_RETRIES = 3
TIMEOUT = 30

# transport(method, url, headers, body) -> (status, headers, body)
Transport = Callable[[str, str, dict[str, str], bytes | None], tuple[int, dict[str, str], bytes]]


def urllib_transport(
    method: str, url: str, headers: dict[str, str], body: bytes | None
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read()
    except urllib.error.URLError as e:
        host = urllib.parse.urlsplit(url).netloc
        raise BrainError(f"{host} nicht erreichbar: {e.reason}") from e


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # Umleitung nie folgen: Zugangsdaten bleiben beim ursprünglichen Host


def urllib_transport_no_redirect(
    method: str, url: str, headers: dict[str, str], body: bytes | None
) -> tuple[int, dict[str, str], bytes]:
    """Wie `urllib_transport`, folgt aber keinen Weiterleitungen (3xx wird zum Fehler)."""
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read()
    except urllib.error.URLError as e:
        host = urllib.parse.urlsplit(url).netloc
        raise BrainError(f"{host} nicht erreichbar: {e.reason}") from e


def query(params: dict[str, object] | None) -> str:
    clean = {k: v for k, v in (params or {}).items() if v not in (None, "")}
    return f"?{urllib.parse.urlencode(clean, quote_via=urllib.parse.quote)}" if clean else ""


@dataclass
class Client:
    base: str
    headers: dict[str, str]
    name: str
    transport: Transport = urllib_transport
    sleep: Callable[[float], None] = time.sleep
    calls: list[str] = field(default_factory=list)

    def url(self, path: str, params: dict[str, object] | None = None) -> str:
        if path.startswith("https://"):
            if not path.startswith(self.base):
                raise BrainError(f"{self.name}: URL außerhalb von {self.base}: {path}")
            return path + query(params)
        return f"{self.base}/{path.lstrip('/')}{query(params)}"

    def request(self, method: str, path: str, params: dict[str, object] | None = None,
                body: object = None, accept: str = "application/json") -> bytes:  # fmt: skip
        url = self.url(path, params)
        headers = {**self.headers, "Accept": accept}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        for attempt in range(MAX_RETRIES + 1):
            self.calls.append(f"{method} {url}")
            status, resp_headers, raw = self.transport(method, url, headers, data)
            if status in (429, 502, 503, 504) and attempt < MAX_RETRIES:
                wait = resp_headers.get("Retry-After") or resp_headers.get("retry-after") or ""
                self.sleep(float(wait) if wait.isdigit() else 2.0 * (attempt + 1))
                continue
            if status in (401, 403):
                raise BrainError(
                    f"{self.name}: Zugriff verweigert ({status}). Token prüfen bzw. neu setzen "
                    "(brain secret set …) und Rechte des Tokens kontrollieren", 2
                )  # fmt: skip
            if status == 404:
                raise BrainError(f"{self.name}: nicht gefunden ({path})")
            if status >= 400:
                text = raw[:300].decode("utf-8", "replace").strip()
                raise BrainError(f"{self.name}: HTTP {status}: {text}")
            return raw
        raise BrainError(f"{self.name}: zu viele Anfragen, später erneut versuchen")

    def get(self, path: str, params: dict[str, object] | None = None) -> object:
        return _json(self.request("GET", path, params), self.name)

    def post(self, path: str, body: object, params: dict[str, object] | None = None) -> object:
        return _json(self.request("POST", path, params, body=body), self.name)

    def text(self, path: str, params: dict[str, object] | None = None, accept: str = "*/*") -> str:
        return self.request("GET", path, params, accept=accept).decode("utf-8", "replace")


def _json(raw: bytes, name: str) -> object:
    try:
        return json.loads(raw or b"null")
    except ValueError as e:
        raise BrainError(f"{name}: Antwort ist kein JSON") from e
