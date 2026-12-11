"""GitLab (nur lesen): Projekte, Issues, Merge Requests, Dateien, Code-Suche, Commits.

Projekt-Angabe als Pfad (`gruppe/projekt`) oder numerische ID. Token: `brain secret set gitlab`
(Personal Access Token mit `read_api`, mehr braucht es nicht).
"""

from __future__ import annotations

import urllib.parse

from brain import policy as pol
from brain.quellen.http import Client, Transport, urllib_transport
from brain.vault import BrainError

MAX = 100


def _pid(projekt: str | int) -> str:
    return urllib.parse.quote(str(projekt).strip("/"), safe="")


def _limit(n: int) -> int:
    return max(1, min(int(n), MAX))


def _issue(i: dict) -> dict:
    return {
        "iid": i.get("iid"), "titel": i.get("title"), "status": i.get("state"),
        "labels": i.get("labels", []), "autor": (i.get("author") or {}).get("name"),
        "zugewiesen": [a.get("name") for a in i.get("assignees") or []],
        "aktualisiert": i.get("updated_at"), "url": i.get("web_url"),
    }  # fmt: skip


class GitLab:
    def __init__(self, cfg: pol.Quelle, token: str, transport: Transport = urllib_transport):
        self.cfg = cfg
        self.http = Client(f"{cfg.url}/api/v4", {"PRIVATE-TOKEN": token}, "GitLab", transport)

    def ich(self) -> dict:
        u = self.http.get("user")
        return {"name": u.get("name"), "username": u.get("username")}

    def projekte(self, suche: str = "", limit: int = 20) -> list[dict]:
        params = {"search": suche, "per_page": _limit(limit), "order_by": "last_activity_at",
                  "simple": "true"}  # fmt: skip
        if self.cfg.gruppen:
            out: list[dict] = []
            for g in self.cfg.gruppen:
                out += self.http.get(f"groups/{_pid(g)}/projects",
                                     {**params, "include_subgroups": "true"})  # fmt: skip
        else:
            out = self.http.get("projects", {**params, "membership": "true"})
        return [{"pfad": p.get("path_with_namespace"), "id": p.get("id"),
                 "beschreibung": p.get("description"), "url": p.get("web_url")}
                for p in out[: _limit(limit)]]  # fmt: skip

    def projekt(self, projekt: str) -> dict:
        p = self.http.get(f"projects/{_pid(projekt)}")
        return {
            "id": p.get("id"),
            "pfad": p.get("path_with_namespace"),
            "url": p.get("web_url"),
            "default_branch": p.get("default_branch"),
        }

    def issues(self, projekt: str, status: str = "opened", suche: str = "",
               limit: int = 20) -> list[dict]:  # fmt: skip
        params = {"state": status, "search": suche, "per_page": _limit(limit)}
        data = self.http.get(f"projects/{_pid(projekt)}/issues", params)
        return [_issue(i) for i in data]

    def issue(self, projekt: str, iid: int) -> dict:
        i = self.http.get(f"projects/{_pid(projekt)}/issues/{int(iid)}")
        notes = self.http.get(f"projects/{_pid(projekt)}/issues/{int(iid)}/notes",
                              {"sort": "asc", "per_page": MAX})  # fmt: skip
        return {**_issue(i), "beschreibung": i.get("description") or "",
                "kommentare": [{"autor": (n.get("author") or {}).get("name"),
                                "datum": n.get("created_at"), "text": n.get("body")}
                               for n in notes if not n.get("system")]}  # fmt: skip

    def mrs(self, projekt: str, status: str = "opened", limit: int = 20) -> list[dict]:
        data = self.http.get(f"projects/{_pid(projekt)}/merge_requests",
                             {"state": status, "per_page": _limit(limit)})  # fmt: skip
        return [{"iid": m.get("iid"), "titel": m.get("title"), "status": m.get("state"),
                 "quelle": m.get("source_branch"), "ziel": m.get("target_branch"),
                 "autor": (m.get("author") or {}).get("name"), "url": m.get("web_url")}
                for m in data]  # fmt: skip

    def datei(self, projekt: str, pfad: str, ref: str = "") -> str:
        if not ref:
            ref = self.http.get(f"projects/{_pid(projekt)}").get("default_branch") or "main"
        return self.http.text(
            f"projects/{_pid(projekt)}/repository/files/{_pid(pfad)}/raw", {"ref": ref}
        )

    def suche(self, begriff: str, projekt: str = "", limit: int = 20) -> list[dict]:
        if not begriff.strip():
            raise BrainError("Suchbegriff fehlt", 2)
        params = {"scope": "blobs", "search": begriff, "per_page": _limit(limit)}
        if projekt:
            data = self.http.get(f"projects/{_pid(projekt)}/search", params)
        elif self.cfg.gruppen:
            data = []
            for g in self.cfg.gruppen:
                data += self.http.get(f"groups/{_pid(g)}/search", params)
        else:
            data = self.http.get("search", params)
        return [{"projekt_id": b.get("project_id"), "pfad": b.get("path"), "ref": b.get("ref"),
                 "zeile": b.get("startline"), "ausschnitt": (b.get("data") or "")[:400]}
                for b in data[: _limit(limit)]]  # fmt: skip

    def commits(self, projekt: str, ref: str = "", limit: int = 20) -> list[dict]:
        data = self.http.get(f"projects/{_pid(projekt)}/repository/commits",
                             {"ref_name": ref, "per_page": _limit(limit)})  # fmt: skip
        return [{"sha": c.get("short_id"), "titel": c.get("title"), "autor": c.get("author_name"),
                 "datum": c.get("created_at"), "url": c.get("web_url")} for c in data]  # fmt: skip
