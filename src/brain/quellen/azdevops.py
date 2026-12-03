"""Azure DevOps / TFS (nur lesen): eigene Work Items und Details mit Verlauf.

„Eigene“ heißt: dem Besitzer des Tokens zugewiesen (`@Me` in WIQL,
Identität über `_apis/connectionData`).
Es gibt keine Personenliste und kein Profil, das man pflegen oder committen müsste.
Token: `brain secret set azdevops` (PAT mit „Work Items: Read“).
"""

from __future__ import annotations

import base64
import re
import urllib.parse

from brain import policy as pol
from brain.m365.render import html_to_text
from brain.quellen.http import Client, Transport, urllib_transport
from brain.vault import BrainError

FELDER = ["System.Id", "System.Title", "System.WorkItemType", "System.State",
          "System.AssignedTo", "System.IterationPath", "System.ChangedDate",
          "Microsoft.VSTS.Common.Priority"]  # fmt: skip
TEXTFELDER = {
    "System.Description": "Beschreibung",
    "Microsoft.VSTS.TCM.ReproSteps": "Reproduktion",
    "Microsoft.VSTS.Common.AcceptanceCriteria": "Akzeptanzkriterien",
}
GESCHLOSSEN = ("Closed", "Done", "Removed")
BATCH = 200
MAX_PERSONEN = 50


def wiql_str(value: str) -> str:
    """WIQL-String-Literal: einfache Anführungszeichen verdoppeln."""
    return "'" + str(value).replace("'", "''") + "'"


def _person(value: object) -> str:
    if isinstance(value, dict):
        return str(value.get("displayName") or value.get("uniqueName") or "")
    return str(value or "").split("<")[0].strip()


def _org_unit(display_name: str) -> str:
    matches = re.findall(r"\(([^()]*)\)", display_name)
    return max((m.strip() for m in matches), key=len, default="")


class AzDevOps:
    def __init__(self, cfg: pol.Quelle, token: str, transport: Transport = urllib_transport):
        if not cfg.projekt:
            raise BrainError("policy.toml: [azdevops] projekt fehlt", 2)
        self.cfg = cfg
        base = f"{cfg.url}/{urllib.parse.quote(cfg.collection)}" if cfg.collection else cfg.url
        auth = base64.b64encode(f":{token}".encode()).decode()
        self.base = base
        self.project = urllib.parse.quote(cfg.projekt)
        self.http = Client(base, {"Authorization": f"Basic {auth}"}, "Azure DevOps", transport)

    def _v(self, **params: object) -> dict[str, object]:
        return {**params, "api-version": self.cfg.api_version}

    def web_url(self, item_id: int) -> str:
        return f"{self.base}/{self.project}/_workitems/edit/{item_id}"

    def ich(self) -> dict:
        data = self.http.get("_apis/connectionData", {"api-version": "5.0-preview"})
        user = data.get("authenticatedUser") or {}
        return {"name": user.get("providerDisplayName") or user.get("customDisplayName")}

    def personen_suchen(self, suche: str = "", limit: int = 20) -> list[dict]:
        """Begrenzte Personenliste aus den Teams des konfigurierten Projekts."""
        limit = max(1, min(limit, MAX_PERSONEN))
        needle = suche.strip().casefold()
        teams_res = self.http.get(f"_apis/projects/{self.project}/teams", self._v())
        seen: dict[str, dict] = {}
        for team in teams_res.get("value", []):
            team_id = team.get("id")
            if not team_id:
                continue
            members_res = self.http.get(
                f"_apis/projects/{self.project}/teams/{urllib.parse.quote(str(team_id))}/members",
                self._v(),
            )
            for entry in members_res.get("value", []):
                identity = entry.get("identity") or entry
                name = str(
                    identity.get("displayName") or identity.get("providerDisplayName") or ""
                ).strip()
                if not name:
                    continue
                org = _org_unit(name)
                if needle and needle not in name.casefold() and needle not in org.casefold():
                    continue
                key = name.casefold()
                if key not in seen:
                    seen[key] = {"name": name, "org": org}
        return sorted(seen.values(), key=lambda x: x["name"].casefold())[:limit]

    def meine(
        self,
        offen: bool = True,
        typen: list[str] | None = None,
        limit: int = 50,
        person: str = "",
        status: list[str] | None = None,
    ) -> list[dict]:
        """Work Items des Token-Besitzers (oder von `person`, Anzeigename wie in Azure DevOps)."""
        if person:
            configured = next(
                (p for p in self.cfg.personen if p.casefold() == person.strip().casefold()), None
            )
            if configured is None:
                raise BrainError(
                    "Azure-DevOps-Profil nicht lokal freigegeben. Erst `brain devops profile` "
                    "prüfen oder es mit `brain policy init --edit --add-devops-person "
                    '"<Anzeigename>"` freigeben.',
                    2,
                )
            who = wiql_str(configured)
        else:
            who = "@Me"
        limit = max(1, min(limit, 100))
        where = [f"[System.TeamProject] = {wiql_str(self.cfg.projekt)}",
                 f"[System.AssignedTo] = {who}"]  # fmt: skip
        if status:
            where.append(f"[System.State] IN ({', '.join(map(wiql_str, status))})")
        elif offen:
            where.append(f"[System.State] NOT IN ({', '.join(map(wiql_str, GESCHLOSSEN))})")
        if typen:
            where.append(f"[System.WorkItemType] IN ({', '.join(map(wiql_str, typen))})")
        wiql = ("SELECT [System.Id] FROM WorkItems WHERE " + " AND ".join(where)
                + " ORDER BY [System.ChangedDate] DESC")  # fmt: skip
        res = self.http.post(f"{self.project}/_apis/wit/wiql", {"query": wiql},
                             self._v(**{"$top": max(1, min(limit, 1000))}))  # fmt: skip
        ids = [w["id"] for w in res.get("workItems", [])][: max(1, limit)]
        return [self._summary(w) for w in self._batch(ids)]

    def _batch(self, ids: list[int]) -> list[dict]:
        out: list[dict] = []
        for i in range(0, len(ids), BATCH):
            chunk = ",".join(str(x) for x in ids[i : i + BATCH])
            res = self.http.get("_apis/wit/workitems",
                                self._v(ids=chunk, fields=",".join(FELDER)))  # fmt: skip
            out += res.get("value", [])
        order = {x: n for n, x in enumerate(ids)}
        return sorted(out, key=lambda w: order.get(w.get("id"), 0))

    def _summary(self, w: dict) -> dict:
        f = w.get("fields", {})
        return {
            "id": w.get("id"), "typ": f.get("System.WorkItemType"), "titel": f.get("System.Title"),
            "status": f.get("System.State"), "zugewiesen": _person(f.get("System.AssignedTo")),
            "iteration": f.get("System.IterationPath"),
            "prio": f.get("Microsoft.VSTS.Common.Priority"),
            "geaendert": f.get("System.ChangedDate"), "url": self.web_url(w.get("id")),
        }  # fmt: skip

    def item(self, item_id: int, verlauf: int = 15) -> str:
        """Ein Work Item als Markdown: Kopf, Textfelder, letzte Kommentare und Statuswechsel."""
        w = self.http.get(f"_apis/wit/workitems/{int(item_id)}", self._v())
        s, f = self._summary(w), w.get("fields", {})
        lines = [f"# {s['typ']} {s['id']}: {s['titel']}", "",
                 f"Status: {s['status']} · Zugewiesen: {s['zugewiesen'] or '-'} · "
                 f"Iteration: {s['iteration']} · Prio: {s['prio'] or '-'}",
                 f"Tags: {f.get('System.Tags') or '-'} · {s['url']}"]  # fmt: skip
        for key, label in TEXTFELDER.items():
            if text := html_to_text(f.get(key) or "").strip():
                lines += ["", f"## {label}", text]
        if verlauf > 0:
            events = self._verlauf(int(item_id))[-verlauf:]
            if events:
                lines += ["", "## Verlauf (neueste zuletzt)", *events]
        return "\n".join(lines)

    def _verlauf(self, item_id: int) -> list[str]:
        res = self.http.get(f"_apis/wit/workitems/{item_id}/updates", self._v())
        out = []
        for u in res.get("value", []):
            changes = u.get("fields") or {}
            who = _person(u.get("revisedBy"))
            when = str((changes.get("System.ChangedDate") or {}).get("newValue") or "")[:10]
            if "System.State" in changes:
                st = changes["System.State"]
                out.append(
                    f"- {when} {who}: Status {st.get('oldValue') or '-'} → {st.get('newValue')}"
                )
            if "System.AssignedTo" in changes:
                neu = _person(changes["System.AssignedTo"].get("newValue")) or "-"
                out.append(f"- {when} {who}: zugewiesen an {neu}")
            if comment := html_to_text((changes.get("System.History") or {}).get("newValue") or ""):
                out.append(f"- {when} {who}: „{comment.strip()[:500]}“")
        return out
