"""Minimaler Graph-Client auf Basis der Standardbibliothek (urllib). Nur GET."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

from brain.vault import BrainError

BASE = "https://graph.microsoft.com/v1.0"
MAX_RETRIES = 3
PAGE_SIZE = 50

# transport(url, headers) -> (status, headers, body). In Tests durch einen Fake ersetzt.
Transport = Callable[[str, dict[str, str]], tuple[int, dict[str, str], bytes]]


def urllib_transport(url: str, headers: dict[str, str]) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read()
    except urllib.error.URLError as e:
        raise BrainError(f"Graph nicht erreichbar: {e.reason}") from e


@dataclass
class Graph:
    token: Callable[[], str]
    transport: Transport = urllib_transport
    sleep: Callable[[float], None] = time.sleep
    base: str = BASE
    calls: list[str] = field(default_factory=list)

    def url(self, path: str, params: dict[str, str | int] | None = None) -> str:
        if path.startswith("https://"):
            if not path.startswith(self.base):
                raise BrainError(f"Unerwartete URL außerhalb von Graph: {path}")
            return path
        query = f"?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}" if params else ""
        return f"{self.base}/{path.lstrip('/')}{query}"

    def get(self, path: str, params: dict[str, str | int] | None = None) -> dict:
        url = self.url(path, params)
        headers = {
            "Authorization": f"Bearer {self.token()}",
            "Accept": "application/json",
            "ConsistencyLevel": "eventual",
        }
        for attempt in range(MAX_RETRIES + 1):
            self.calls.append(url)
            status, resp_headers, body = self.transport(url, headers)
            if status in (429, 503, 504) and attempt < MAX_RETRIES:
                retry = resp_headers.get("Retry-After") or resp_headers.get("retry-after") or "2"
                self.sleep(min(float(retry), 60.0))
                continue
            if status >= 400:
                raise BrainError(_error_text(status, body))
            return json.loads(body or b"{}")
        raise AssertionError("unreachable")

    def paged(
        self, path: str, params: dict[str, str | int] | None = None, limit: int | None = None
    ) -> Iterator[dict]:
        """Alle Einträge aus `value`, folgt @odata.nextLink bis `limit`."""
        count = 0
        data = self.get(path, params)
        while True:
            for item in data.get("value", []):
                yield item
                count += 1
                if limit and count >= limit:
                    return
            next_link = data.get("@odata.nextLink")
            if not next_link:
                return
            data = self.get(next_link)


def _error_text(status: int, body: bytes) -> str:
    try:
        err = json.loads(body).get("error", {})
        detail = f"{err.get('code', '')}: {err.get('message', '')}".strip(": ")
    except (ValueError, AttributeError):
        detail = body[:200].decode("utf-8", "replace")
    hints = {
        401: "Anmeldung abgelaufen oder ungültig → `brain m365 login`",
        403: "Keine Berechtigung. Fehlt ein Scope oder der Admin-Consent? "
        "(docs/m365-app-registrierung.md)",
        404: "Nicht gefunden (falsche ID?)",
    }
    return f"Graph-Fehler {status}: {detail}" + (
        f"\n  → {hints[status]}" if status in hints else ""
    )
