"""Azure DevOps / TFS (nur lesen): eigene Work Items und Details mit Verlauf.

„Eigene“ heißt: dem Besitzer des Tokens zugewiesen (`@Me` in WIQL,
Identität über `_apis/connectionData`).
Weitere Personen müssen lokal als Profile in der Policy freigegeben sein.
Token: `brain secret set azdevops` (PAT mit „Work Items: Read“).
"""

from __future__ import annotations

import base64
import re
import urllib.parse
import xml.etree.ElementTree as ET
from collections.abc import Callable

from brain import policy as pol
from brain.m365.render import html_to_text
from brain.quellen.http import (
    Client,
    Transport,
    urllib_transport,
    urllib_transport_no_redirect,
)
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
DASHBOARD_FIELDS = ("System.Id", "System.Title", "System.State", "System.AssignedTo", "System.Tags")
DASHBOARD_LIMIT = 20000
HIDDEN_STATES = frozenset({"done", "closed", "completed"})
MAX_ATTACHMENT_BYTES = 50 * 1024 * 1024
EDITORIAL_TAGS = {
    "doku-in-bearbeitung": "In Bearbeitung",
    "doku-im-review": "Im Review",
    "doku-in-uebersetzung": "In Übersetzung",
}


def is_hidden_state(status: str) -> bool:
    return status.strip().casefold() in HIDDEN_STATES


def verify_scoped_item(work_item: object, item_id: int, project: str, department: str) -> dict:
    """Prüft ein geladenes Work Item gegen Projekt, Abteilung und Sichtbarkeit; liefert `fields`."""
    if not isinstance(work_item, dict):
        raise BrainError("Ungültige Work-Item-Antwort.")
    fields = work_item.get("fields")
    if not isinstance(fields, dict) or work_item.get("id") != item_id:
        raise BrainError("Ungültiges Work Item.")
    assigned = fields.get("System.AssignedTo")
    if isinstance(assigned, dict):
        assigned = assigned.get("displayName")
    if (
        not isinstance(assigned, str)
        or not matches_department(assigned, department)
        or fields.get("System.TeamProject") != project
    ):
        raise BrainError("Work Item nicht mehr im freigegebenen Projekt oder Scope.", 2)
    if not isinstance(fields.get("System.Tags", ""), str):
        raise BrainError("Ungültige Work-Item-Tags.")
    status = fields.get("System.State")
    if not isinstance(status, str) or not status.strip() or is_hidden_state(status):
        raise BrainError("Work Item ist nicht mehr in der Dashboard-Übersicht.", 2)
    return fields


def editorial_status(tags: str) -> str:
    present = {tag.strip().casefold() for tag in tags.split(";")}
    matches = [label for tag, label in EDITORIAL_TAGS.items() if tag in present]
    if not matches:
        return "Nicht gesetzt"
    if len(matches) > 1:
        return "Widersprüchliche Tags"
    return matches[0]


def department_of(display_name: str) -> str:
    match = re.search(r"\(([^()]*)\)\s*$", display_name)
    return pol.normalize_department(match[1]) if match else ""


def matches_department(display_name: str, department: str) -> bool:
    value = department_of(display_name)
    normalized = pol.normalize_department(department)
    return bool(value) and value == normalized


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
        # Downloads folgen keinen Weiterleitungen: der Token geht nie an einen anderen Host
        self.download_http = Client(
            base,
            {"Authorization": f"Basic {auth}"},
            "Azure DevOps",
            urllib_transport_no_redirect if transport is urllib_transport else transport,
        )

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
        who = self._profile_literal(person) if person else "@Me"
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

    def _profile_literal(self, person: str) -> str:
        configured = next(
            (p for p in self.cfg.personen if p.casefold() == person.strip().casefold()), None
        )
        if configured is None:
            raise BrainError("Azure-DevOps-Profil nicht lokal freigegeben.", 2)
        return wiql_str(configured)

    def profil_uebersicht(self, person: str) -> list[dict]:
        """Alle Work Items eines freigegebenen Profils, einschließlich geschlossener."""
        who = self._profile_literal(person)
        name = next(p for p in self.cfg.personen if p.casefold() == person.strip().casefold())
        return self._overview_query(
            f"[System.AssignedTo] = {who}", lambda assigned: assigned == name
        )

    def abteilungs_uebersicht(self, department: str, policy: pol.Policy) -> list[dict]:
        """Nur explizit freigegebene vollständige Werte der letzten Klammer."""
        policy.require("quelle_azdevops_abteilungen")
        if policy.azdevops != self.cfg:
            raise BrainError(
                "Azure-DevOps-Client stimmt nicht mit freigegebener Policy überein.", 2
            )
        normalized = pol.normalize_department(department)
        configured = next(
            (
                value
                for value in self.cfg.abteilungen
                if pol.normalize_department(value) == normalized
            ),
            None,
        )
        if configured is None:
            raise BrainError("Azure-DevOps-Abteilung nicht lokal freigegeben.", 2)
        return self._overview_query(
            f"[System.AssignedTo] CONTAINS {wiql_str('(' + configured + ')')}",
            lambda assigned: matches_department(assigned, normalized),
            filter_scope=True,
        )

    def _overview_query(
        self, predicate: str, allowed: Callable[[str], bool], *, filter_scope: bool = False
    ) -> list[dict]:
        try:
            return self._overview_items(predicate, allowed, filter_scope=filter_scope)
        except (BrainError, OSError, ValueError, TypeError, KeyError, AttributeError):
            raise BrainError(
                "Azure-DevOps-Dashboard: Abruf fehlgeschlagen oder Antwort unvollständig. "
                "Verbindung, Berechtigungen und freigegebenen Scope lokal prüfen."
            ) from None

    def _overview_items(
        self, predicate: str, allowed: Callable[[str], bool], *, filter_scope: bool
    ) -> list[dict]:
        query = (
            "SELECT [System.Id] FROM WorkItems WHERE "
            f"[System.TeamProject] = {wiql_str(self.cfg.projekt)} AND "
            f"{predicate} ORDER BY [System.ChangedDate] DESC"
        )
        res = self.http.post(
            f"{self.project}/_apis/wit/wiql",
            {"query": query},
            self._v(**{"$top": DASHBOARD_LIMIT}),
        )
        if not isinstance(res, dict) or not isinstance(res.get("workItems"), list):
            raise BrainError("Ungültige Query-Antwort.")
        ids = [w["id"] for w in res["workItems"]]
        if len(ids) >= DASHBOARD_LIMIT:
            raise BrainError("Query-Limit erreicht; Vollständigkeit nicht belegt.")
        if any(type(item_id) is not int or item_id <= 0 for item_id in ids):
            raise BrainError("Ungültige Work-Item-ID.")
        if len(set(ids)) != len(ids):
            raise BrainError("Doppelte Query-IDs.")
        items = []
        for offset in range(0, len(ids), BATCH):
            chunk = ids[offset : offset + BATCH]
            res = self.http.get(
                "_apis/wit/workitems",
                self._v(ids=",".join(map(str, chunk)), fields=",".join(DASHBOARD_FIELDS)),
            )
            if not isinstance(res, dict) or not isinstance(res.get("value"), list):
                raise BrainError("Ungültige Batch-Antwort.")
            batch = res["value"]
            returned = [w["id"] for w in batch]
            if any(type(item_id) is not int or item_id <= 0 for item_id in returned):
                raise BrainError("Ungültige Batch-ID.")
            if len(returned) != len(chunk) or set(returned) != set(chunk):
                raise BrainError("Batch unvollständig oder doppelt.")
            for item in batch:
                fields = item.get("fields")
                if not isinstance(fields, dict):
                    raise BrainError("Work-Item-Felder fehlen.")
                for key in ("System.Title", "System.State"):
                    value = fields.get(key)
                    if not isinstance(value, str) or not value.strip():
                        raise BrainError("Work-Item-Pflichtfeld fehlt.")
                assigned = fields.get("System.AssignedTo")
                if isinstance(assigned, dict):
                    assigned = assigned.get("displayName")
                if not isinstance(assigned, str) or not assigned.strip():
                    raise BrainError("AssignedTo-Anzeigename fehlt.")
                if "System.Tags" in fields and not isinstance(fields["System.Tags"], str):
                    raise BrainError("Ungültige Work-Item-Tags.")
                if not allowed(assigned) and not filter_scope:
                    raise BrainError("Zugewiesener Anzeigename stimmt nicht mit Profil überein.")
            items.extend(batch)
        order = {item_id: index for index, item_id in enumerate(ids)}
        items.sort(key=lambda item: order[item["id"]])
        summaries = []
        for item in items:
            fields = item["fields"]
            assigned = fields["System.AssignedTo"]
            name = assigned["displayName"] if isinstance(assigned, dict) else assigned
            if allowed(name):
                summaries.append(
                    {
                        "id": item["id"],
                        "titel": fields["System.Title"],
                        "status": fields["System.State"],
                        "doku_status": editorial_status(fields.get("System.Tags") or ""),
                        "zugewiesen": name,
                        "url": self.web_url(item["id"]),
                    }
                )
        return summaries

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
                 f"Doku-Status: {editorial_status(f.get('System.Tags') or '')}",
                 f"Tags: {f.get('System.Tags') or '-'} · {s['url']}"]  # fmt: skip
        for key, label in TEXTFELDER.items():
            if text := html_to_text(f.get(key) or "").strip():
                lines += ["", f"## {label}", text]
        if verlauf > 0:
            events = self._verlauf(int(item_id))[-verlauf:]
            if events:
                lines += ["", "## Verlauf (neueste zuletzt)", *events]
        return "\n".join(lines)

    def additional_info(self, item_id: int, work_item: dict | None = None) -> list[dict]:
        """Liest die befüllten Felder des Additional-Info-Tabs eines einzelnen Items."""
        w = (
            work_item
            if work_item is not None
            else self.http.get(f"_apis/wit/workitems/{int(item_id)}", self._v())
        )
        if not isinstance(w, dict):
            raise BrainError("Ungültige Work-Item-Antwort.")
        fields = w.get("fields")
        if (
            not isinstance(fields, dict)
            or not isinstance(fields.get("System.WorkItemType"), str)
            or not fields["System.WorkItemType"].strip()
        ):
            raise BrainError("Work-Item-Typ oder Felder fehlen.")
        typ = urllib.parse.quote(fields["System.WorkItemType"], safe="")
        form = self.http.get(f"{self.project}/_apis/wit/workitemtypes/{typ}", self._v())
        if not isinstance(form, dict):
            raise BrainError("Additional Info: ungültige Formularantwort.")
        xml = form.get("xmlForm")
        if not isinstance(xml, str) or not xml.strip() or len(xml) > 2_000_000:
            raise BrainError("Additional Info: Formular ist nicht verfügbar oder zu groß.")
        if "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
            raise BrainError("Additional Info: unsicheres XML-Formular.")
        try:
            root = ET.fromstring(xml)
        except ET.ParseError as exc:
            raise BrainError("Additional Info: ungültiges XML-Formular.") from exc
        tabs = [
            el
            for el in root.iter()
            if el.tag.rsplit("}", 1)[-1].casefold() == "tab"
            and el.attrib.get("Label", "").casefold() == "additional info"
        ]
        if len(tabs) != 1:
            raise BrainError("Additional Info: Reiter fehlt oder ist nicht eindeutig.")
        if not isinstance(form.get("fields", []), list):
            raise BrainError("Additional Info: ungültige Feldmetadaten.")
        labels = {
            entry["referenceName"]: entry.get("name") or entry["referenceName"]
            for entry in form.get("fields", [])
            if isinstance(entry, dict) and isinstance(entry.get("referenceName"), str)
        }
        result = []
        seen = set()
        for el in tabs[0].iter():
            ref = el.attrib.get("FieldName") or el.attrib.get("fieldName")
            if not ref or ref in seen:
                continue
            seen.add(ref)
            value = fields.get(ref)
            if value is None or value == "":
                continue
            if isinstance(value, dict):
                value = value.get("displayName")
            if not isinstance(value, (str, int, float, bool)):
                raise BrainError(f"Additional Info: unbekannter Feldtyp für {ref}.")
            result.append(
                {
                    "feld": ref,
                    "label": labels.get(ref, ref),
                    "wert": html_to_text(str(value)) if isinstance(value, str) else str(value),
                }
            )
        return result

    def attachments(self, item_id: int, work_item: dict | None = None) -> list[dict]:
        """Angehängte Dateien eines einzelnen Items: name, url, groesse (Bytes oder None)."""
        w = self.http.get(
            f"_apis/wit/workitems/{int(item_id)}", self._v(**{"$expand": "relations"})
        )
        if not isinstance(w, dict) or w.get("id") != int(item_id):
            raise BrainError("Ungültige Work-Item-Antwort.")
        relations = w.get("relations") or []
        if not isinstance(relations, list):
            raise BrainError("Anhänge: ungültige Beziehungsliste.")
        out = []
        for rel in relations:
            if not isinstance(rel, dict) or rel.get("rel") != "AttachedFile":
                continue
            url = rel.get("url")
            attrs = rel.get("attributes") if isinstance(rel.get("attributes"), dict) else {}
            name = attrs.get("name")
            size = attrs.get("resourceSize")
            out.append(
                {
                    "name": name if isinstance(name, str) and name.strip() else "anhang",
                    "url": url if isinstance(url, str) else "",
                    "groesse": size
                    if isinstance(size, int) and not isinstance(size, bool)
                    else None,
                }
            )
        return out

    def attachment_url_ok(self, url: str) -> bool:
        """Nur Anhänge desselben Hosts und Pfadpräfixes wie die konfigurierte Quelle."""
        base = urllib.parse.urlsplit(self.base)
        parts = urllib.parse.urlsplit(url)
        prefix = base.path.rstrip("/") + "/"
        return (
            parts.scheme == "https"
            and parts.hostname == base.hostname
            and (parts.port or 443) == (base.port or 443)
            and not parts.username
            and not parts.fragment
            and "/_apis/wit/attachments/" in parts.path
            and (parts.path + "/").startswith(prefix)
            and ".." not in parts.path.split("/")
        )

    def download_attachment(self, attachment: dict) -> bytes:
        """Lädt einen Anhang. Fremde URLs, Weiterleitungen und zu große Dateien werden abgelehnt."""
        url = attachment.get("url", "")
        if not isinstance(url, str) or not self.attachment_url_ok(url):
            raise BrainError("Anhang-URL liegt außerhalb der freigegebenen Quelle.")
        size = attachment.get("groesse")
        if isinstance(size, int) and size > MAX_ATTACHMENT_BYTES:
            raise BrainError("Anhang ist zu groß.")
        data = self.download_http.request(
            "GET", url.split("?", 1)[0], {"download": "true", "api-version": self.cfg.api_version},
            accept="application/octet-stream",
        )  # fmt: skip
        if len(data) > MAX_ATTACHMENT_BYTES:
            raise BrainError("Anhang ist zu groß.")
        return data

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
