"""Lokale, flüchtige Übersicht über ausdrücklich freigegebene DevOps-Profile."""

from __future__ import annotations

import html
import re
import sys
import threading
from collections import Counter
from collections.abc import Callable
from datetime import datetime, time, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from brain import policy as pol
from brain import quellen
from brain.m365.render import html_to_text
from brain.quellen.azdevops import TEXTFELDER, editorial_status, matches_department
from brain.vault import BrainError

DASHBOARD_DEPARTMENT = "DI AUT SP SYS IM 4"
HIDDEN_STATES = frozenset({"done", "closed", "completed"})


def next_refresh(now: datetime) -> datetime:
    target = datetime.combine(now.date(), time(8), tzinfo=now.tzinfo)
    return target if target > now else target + timedelta(days=1)


def status_class(status: str) -> str:
    key = status.strip().casefold()
    if key in {"done", "closed", "resolved", "completed"}:
        return "done"
    if key in {"active", "in progress", "committed"}:
        return "active"
    if key in {"blocked", "impediment"}:
        return "blocked"
    return "other"


def is_hidden_state(status: str) -> bool:
    return status.strip().casefold() in HIDDEN_STATES


def _text(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def render(groups: list[tuple[str, list[dict]]], updated: datetime) -> str:
    sections = []
    for name, items in groups:
        counts = Counter(str(item.get("status") or "Unbekannt") for item in items)
        badges = "".join(
            f'<span class="badge {status_class(status)}">{_text(status)}: {count}</span>'
            for status, count in sorted(counts.items(), key=lambda pair: pair[0].casefold())
        )
        rows = []
        for item in items:
            title = _text(item.get("titel") or "(Ohne Titel)")
            item_id = item.get("id")
            if type(item_id) is int and item_id > 0:
                title = f'<a href="/item/{item_id}">{title}</a>'
            status = str(item.get("status") or "Unbekannt")
            doku_status = _text(item.get("doku_status") or "Nicht gesetzt")
            url = str(item.get("url") or "")
            parts = urlsplit(url)
            source = ""
            if parts.scheme == "https" and parts.hostname and not parts.username:
                source = f'<a href="{_text(url)}" rel="noopener noreferrer">Azure öffnen</a>'
            rows.append(
                f"<li><span>{title}</span>"
                f'<span>TFS: <span class="badge {status_class(status)}">{_text(status)}</span> '
                f'Doku: <span class="badge other">{doku_status}'
                f"</span> {source}</span></li>"
            )
        content = "".join(rows) or "<li>Keine Work Items gefunden.</li>"
        sections.append(
            f"<details><summary>{_text(name)} <span>({len(items)} Work Items)</span></summary>"
            f'<div class="counts" aria-label="Statusanzahlen">{badges}</div>'
            f"<ul>{content}</ul></details>"
        )
    body = "".join(sections)
    stamp = updated.strftime("%d.%m.%Y %H:%M")
    scope = f"Abteilung: {_text(DASHBOARD_DEPARTMENT)}"
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="refresh" content="300"><title>Work-Item-Übersicht</title>
<style>
:root {{ color-scheme: light; font-family: system-ui, sans-serif; color: #142b32;
  background: #eef4f3; }}
body {{ max-width: 70rem; margin: auto; padding: 1.5rem; }}
header {{ border-bottom: .3rem solid #007c7c; margin-bottom: 1.5rem; }}
details {{ background: white; border: 1px solid #aebfbe; border-radius: .5rem;
  margin: .75rem 0; padding: 1rem; }}
summary {{ cursor: pointer; font-weight: 700; }}
summary:focus-visible, a:focus-visible {{ outline: .2rem solid #005eaa; outline-offset: .2rem; }}
.counts {{ display: flex; flex-wrap: wrap; gap: .4rem; margin: 1rem 0; }}
.badge {{ border: 1px solid currentColor; border-radius: .3rem; padding: .2rem .5rem;
  font-size: .9rem; font-weight: 600; white-space: normal; }}
.done {{ color: #145a32; background: #e6f5eb; }}
.active {{ color: #004b83; background: #e2f1fc; }}
.blocked {{ color: #8a1c17; background: #ffebe8; }}
.other {{ color: #50400b; background: #fbf3d9; }}
ul {{ padding: 0; list-style: none; }}
li {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: .5rem;
  padding: .75rem 0; border-top: 1px solid #d6e0df; overflow-wrap: anywhere; }}
a {{ color: #005eaa; }}
</style></head><body><header><h1>Work-Item-Übersicht</h1>
<p>{scope} · Stand: {stamp} · Status im Original</p>
<p>Ausgeblendet: Done, Closed und Completed. Resolved bleibt sichtbar.</p></header>
<main>{body}</main></body></html>"""


def render_detail(
    work_item: dict, client, additional: list[dict] | None, history: list[str] | None
) -> str:
    fields = work_item["fields"]
    summary = client._summary(work_item)
    tags = fields.get("System.Tags") or ""
    texts = {}
    for key, label in TEXTFELDER.items():
        value = fields.get(key) or ""
        if not isinstance(value, str):
            raise BrainError("Ungültiges Work-Item-Textfeld.")
        text = html_to_text(value).strip() or "Nicht vorhanden."
        texts[key] = (label, text)
    if additional is None:
        extra = "Abruf fehlgeschlagen oder Additional-Info-Reiter nicht verfügbar."
    elif not additional:
        extra = "Keine befüllten Felder."
    else:
        extra = "".join(
            f"<dt>{_text(row['label'])} <small>({_text(row['feld'])})</small></dt>"
            f"<dd><pre>{_text(row['wert'])}</pre></dd>"
            for row in additional
        )
        extra = f"<dl>{extra}</dl>"
    events = (
        "Abruf des Verlaufs fehlgeschlagen."
        if history is None
        else "\n".join(history) or "Keine Ereignisse vorhanden."
    )
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Work-Item-Details</title><style>
body {{ font-family: system-ui, sans-serif; max-width: 70rem; margin: auto;
  padding: 1.5rem; color: #142b32; background: #eef4f3; }}
section {{ background: white; border: 1px solid #aebfbe; border-radius: .5rem;
  margin: 1rem 0; padding: 1rem; }}
pre {{ font: inherit; white-space: pre-wrap; overflow-wrap: anywhere; }}
dt {{ font-weight: bold; }} dd {{ margin: .25rem 0 1rem; }}
a {{ color: #005eaa; }}
</style></head><body><p><a href="/">← Übersicht</a></p>
<h1>{_text(summary["typ"])} {_text(summary["id"])}: {_text(summary["titel"])}</h1>
<p>TFS-Status: {_text(summary["status"])} · Doku-Status: {_text(editorial_status(tags))}</p>
<p>Zugewiesen: {_text(summary["zugewiesen"])} · Tags: {_text(tags or "Keine")}</p>
<section><h2>Anforderungen</h2><h3>Akzeptanzkriterien</h3>
<p>Quelle: Microsoft.VSTS.Common.AcceptanceCriteria</p>
<pre>{_text(texts["Microsoft.VSTS.Common.AcceptanceCriteria"][1])}</pre></section>
<section><h2>Betroffene Topics</h2>
<p>Kein eindeutig zugeordnetes Azure-Feld. Hinweise können in den Originalquellen stehen.</p>
</section>
<section><h2>Kommunikation</h2><h3>Verlauf (letzte Ereignisse)</h3>
<p>Quelle: Work-Item-Verlauf; enthält auch Status- und Zuweisungsänderungen.</p>
<pre>{_text(events)}</pre></section>
<section><h2>To-dos</h2>
<p>Kein eindeutig zugeordnetes Azure-Feld. Hinweise können in den Originalquellen stehen.</p>
</section>
<section><h2>Weitere Originalquellen (nicht automatisch zugeordnet)</h2>
<h3>{_text(texts["System.Description"][0])}</h3>
<p>Quelle: System.Description</p><pre>{_text(texts["System.Description"][1])}</pre>
<h3>{_text(texts["Microsoft.VSTS.TCM.ReproSteps"][0])}</h3>
<p>Quelle: Microsoft.VSTS.TCM.ReproSteps</p>
<pre>{_text(texts["Microsoft.VSTS.TCM.ReproSteps"][1])}</pre>
<h3>Additional Info</h3>{extra}</section>
<p>Für eine semantische Einordnung dieses ausgewählten Items den Agenten gezielt fragen;
Quellen und Unsicherheiten sind anzugeben.</p></body></html>"""


def load_groups() -> tuple[pol.Quelle, list[tuple[str, list[dict]]]]:
    policy = pol.load()
    policy.require("quelle_azdevops")
    policy.require("quelle_azdevops_abteilungen")
    selected = next(
        (
            value
            for value in policy.azdevops.abteilungen
            if pol.normalize_department(value) == pol.normalize_department(DASHBOARD_DEPARTMENT)
        ),
        None,
    )
    if selected is None:
        raise BrainError(f"Dashboard-Abteilung {DASHBOARD_DEPARTMENT} nicht lokal freigegeben.", 2)
    client = quellen.client("azdevops", policy)
    items = {}

    def collect(rows: list[dict]) -> None:
        for item in rows:
            if not matches_department(item["zugewiesen"], selected):
                raise BrainError("Work Item außerhalb der freigegebenen Dashboard-Abteilung.")
            previous = items.get(item["id"])
            if previous is not None and previous != item:
                raise BrainError("Work Item während des Abrufs geändert; bitte erneut starten.")
            items[item["id"]] = item

    def require_current_scope() -> None:
        current = pol.load()
        current.require("quelle_azdevops")
        current.require("quelle_azdevops_abteilungen")
        if current.azdevops != policy.azdevops:
            raise BrainError("Azure-DevOps-Policy wurde während des Abrufs geändert.", 2)

    require_current_scope()
    collect(client.abteilungs_uebersicht(selected, policy))
    grouped = {}
    for item in items.values():
        if not is_hidden_state(item["status"]):
            grouped.setdefault(item["zugewiesen"], []).append(item)
    groups = sorted(grouped.items(), key=lambda pair: pair[0].casefold())
    require_current_scope()
    return policy.azdevops, groups


class Dashboard:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.refresh_lock = threading.Lock()
        self.config: pol.Quelle | None = None
        self.page: str | None = None
        self.item_ids: frozenset[int] = frozenset()
        self.generation = 0

    def refresh(self) -> None:
        with self.refresh_lock:
            try:
                config, groups = load_groups()
                page = render(groups, datetime.now())
            except Exception:
                with self.lock:
                    self.config, self.page = None, None
                    self.item_ids = frozenset()
                    self.generation += 1
                raise
            with self.lock:
                self.config, self.page = config, page
                self.item_ids = frozenset(item["id"] for _, items in groups for item in items)
                self.generation += 1

    def current_page(self) -> str:
        policy = pol.load()
        policy.require("quelle_azdevops")
        policy.require("quelle_azdevops_abteilungen")
        with self.lock:
            if self.config != policy.azdevops or self.page is None:
                raise BrainError("Übersicht nicht verfügbar; Policy oder Abruf prüfen.", 2)
            return self.page

    def current_detail(self, item_id: int) -> str:
        self.current_page()
        policy = pol.load()
        policy.require("quelle_azdevops")
        policy.require("quelle_azdevops_abteilungen")
        with self.lock:
            if self.config != policy.azdevops or item_id not in self.item_ids:
                raise BrainError("Item nicht in der freigegebenen Übersicht.", 2)
            generation = self.generation

        def recheck() -> None:
            self.current_page()
            with self.lock:
                if self.generation != generation or item_id not in self.item_ids:
                    raise BrainError("Übersicht während des Abrufs geändert.", 2)

        client = quellen.client("azdevops", policy)
        work_item = client.http.get(f"_apis/wit/workitems/{item_id}", client._v())
        recheck()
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
            or not matches_department(assigned, DASHBOARD_DEPARTMENT)
            or fields.get("System.TeamProject") != policy.azdevops.projekt
        ):
            raise BrainError("Work Item nicht mehr im freigegebenen Projekt oder Scope.", 2)
        if not isinstance(fields.get("System.Tags", ""), str):
            raise BrainError("Ungültige Work-Item-Tags.")
        status = fields.get("System.State")
        if not isinstance(status, str) or not status.strip() or is_hidden_state(status):
            raise BrainError("Work Item ist nicht mehr in der Dashboard-Übersicht.", 2)
        try:
            additional = client.additional_info(item_id, work_item)
        except BrainError:
            additional = None
        recheck()
        try:
            history = client._verlauf(item_id)[-15:]
        except BrainError:
            history = None
        recheck()
        page = render_detail(work_item, client, additional, history)
        recheck()
        return page

    def refresh_loop(
        self, stop: threading.Event, clock: Callable[[], datetime] = datetime.now
    ) -> None:
        next_due = next_refresh(clock())
        while not stop.is_set():
            now = clock()
            if now >= next_due:
                try:
                    self.refresh()
                except (BrainError, OSError):
                    print(
                        "Dashboard-Aktualisierung fehlgeschlagen; "
                        "Policy, Schlüsselbund und Verbindung lokal prüfen. "
                        "Anzeige gesperrt; nächster Versuch am nächsten Tag um 08:00.",
                        file=sys.stderr,
                    )
                next_due = next_refresh(clock())
                continue
            if stop.wait(min((next_due - now).total_seconds(), 60)):
                return


def make_handler(dashboard: Dashboard, port: int):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
                self.send_error(400)
                return
            detail = re.fullmatch(r"/item/([1-9][0-9]{0,9})", self.path)
            if self.path != "/" and detail is None:
                self.send_error(404)
                return
            try:
                content = (
                    dashboard.current_detail(int(detail.group(1)))
                    if detail
                    else dashboard.current_page()
                )
                code = 200
            except (BrainError, OSError):
                content = "Anzeige nicht verfügbar. Policy, Scope und Abruf prüfen."
                code = 503
            data = content.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; "
                "frame-ancestors 'none'; base-uri 'none'",
            )
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: object) -> None:
            pass

    return Handler


def serve(port: int = 8765) -> None:
    if not 1 <= port <= 65535:
        raise BrainError("Port muss zwischen 1 und 65535 liegen.", 2)
    dashboard = Dashboard()
    dashboard.refresh()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(dashboard, port))
    except OSError as exc:
        raise BrainError(f"Lokaler Dashboard-Port {port} nicht verfügbar: {exc}", 2) from exc
    stop = threading.Event()
    worker = threading.Thread(target=dashboard.refresh_loop, args=(stop,), daemon=True)
    worker.start()
    print(f"Dashboard: http://127.0.0.1:{port}/ (Beenden: Strg+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()
