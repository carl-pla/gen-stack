"""Fluid Topics (nur lesen): Dokumentation durchsuchen und Topics als Text lesen.

Suche über `POST /api/khub/clustered-search` (der offizielle Endpunkt;
`GET /api/khub/search` gibt es nicht).
API-Key optional (`brain secret set fluidtopics`), öffentliche Portale gehen auch ohne.
"""

from __future__ import annotations

import urllib.parse

from brain import policy as pol
from brain.m365.render import html_to_text
from brain.quellen.http import Client, Transport, urllib_transport

MAX = 50


def _q(value: str) -> str:
    return urllib.parse.quote(value, safe="")


class FluidTopics:
    def __init__(self, cfg: pol.Quelle, token: str | None = None,
                 transport: Transport = urllib_transport):  # fmt: skip
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.cfg = cfg
        self.http = Client(cfg.url, headers, "Fluid Topics", transport)

    def suche(self, begriff: str, sprache: str = "", limit: int = 10) -> list[dict]:
        body: dict = {"query": begriff, "paging": {"perPage": max(1, min(limit, MAX)), "page": 1}}
        if lang := (sprache or self.cfg.sprache):
            body["contentLocale"] = lang
        res = self.http.post("api/khub/clustered-search", body)
        out = []
        for cluster in res.get("results", []):
            for entry in (cluster.get("entries") or [])[:1]:  # ein Treffer je Cluster (Versionen)
                t = entry.get("topic") or entry.get("map") or entry.get("document") or {}
                out.append({
                    "titel": t.get("title"), "dokument": t.get("mapTitle"),
                    "pfad": " > ".join(t.get("breadcrumb") or []),
                    "auszug": html_to_text(t.get("htmlExcerpt") or "").strip()[:300],
                    "map_id": t.get("mapId"), "content_id": t.get("contentId"),
                    "url": t.get("readerUrl"),
                })  # fmt: skip
        return out

    def inhalt(self, map_id: str, content_id: str) -> str:
        html = self.http.text(f"api/khub/maps/{_q(map_id)}/topics/{_q(content_id)}/content",
                              accept="text/html")  # fmt: skip
        return html_to_text(html).strip()

    def dokumente(self, limit: int = 50) -> list[dict]:
        res = self.http.get("api/khub/maps")
        return [{"titel": m.get("title"), "map_id": m.get("id"), "url": m.get("readerUrl")}
                for m in (res if isinstance(res, list) else [])[: max(1, limit)]]  # fmt: skip
