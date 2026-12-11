"""Lokale, flüchtige Übersicht über ausdrücklich freigegebene DevOps-Profile."""

from __future__ import annotations

import base64
import hashlib
import hmac
import html
import re
import secrets as pysecrets
import sys
import threading
from collections import Counter
from collections.abc import Callable
from datetime import datetime, time, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from brain import devops_export, quellen, vault
from brain import policy as pol
from brain.m365.render import html_to_text
from brain.quellen.azdevops import (
    HIDDEN_STATES,  # noqa: F401
    TEXTFELDER,
    editorial_status,
    is_hidden_state,
    matches_department,
    verify_scoped_item,
)
from brain.vault import BrainError

DASHBOARD_DEPARTMENT = "DI AUT SP SYS IM 4"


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


COPY_SCRIPT = (
    "document.querySelectorAll('button[data-copy]').forEach(function(b){"
    "b.addEventListener('click',function(){"
    "var i=document.getElementById(b.dataset.copy);i.select();"
    "var m=document.getElementById(b.dataset.copy+'-ok');"
    "var done=function(){m.textContent=' Kopiert.'};"
    "if(navigator.clipboard&&navigator.clipboard.writeText){"
    "navigator.clipboard.writeText(i.value).then(done,function(){"
    "document.execCommand('copy');done()})}"
    "else{document.execCommand('copy');done()}})});"
)
COPY_SCRIPT_HASH = (
    "sha256-" + base64.b64encode(hashlib.sha256(COPY_SCRIPT.encode()).digest()).decode()
)


def topics_commands(path: str) -> list[tuple[str, str, str]]:
    """(id, Beschriftung, Text) zum manuellen Start der Auswertung (nie automatisch)."""
    clean = path.replace('"', "")
    return [
        ("cmd-copilot", "Copilot in VS Code: Befehl", "/devops-topics"),
        ("cmd-path", "Pfad (optional, sonst Auswahl aus der lokalen Liste)", clean),
        (
            "cmd-plugin",
            "Nur Claude-Code-Plugin: ganzer Befehl",
            f'/synapse:devops-topics "{clean}"',
        ),
    ]


def render_actions(
    item_id: int,
    csrf: str,
    can_export: bool,
    files: list[devops_export.FileResult] | None,
    form: dict[str, str],
    notice: str,
    export_path: str = "",
    target: str = "",
) -> str:
    """Anhänge laden und Export: nur Formulare ohne Skript, jede Aktion ein Klick."""
    note = f'<p role="status"><strong>{_text(notice)}</strong></p>' if notice else ""
    if not can_export:
        return (
            f"<section><h2>Angehängte Dateien und Export</h2>{note}"
            "<p>Nicht freigegeben: In der Policy fehlt <code>[azdevops] export_ordner</code> "
            "(oder die Abteilungsfreigabe). Nichts wird abgerufen oder gespeichert.</p></section>"
        )
    if files is None:
        listing = "<p>Anhänge wurden noch nicht geladen.</p>"
    elif not files:
        listing = "<p>Keine Anhänge am Item.</p>"
    else:
        rows = "".join(
            f"<li>{_text(r.name)}: <strong>{_text(r.status)}</strong>"
            f"{' (' + _text(r.detail) + ')' if r.detail else ''}"
            f"{' <code>' + _text(r.path) + '</code>' if r.path else ''}</li>"
            for r in files
        )
        listing = f"<ul>{rows}</ul>"
    fields = "".join(
        f'<h3><label for="f-{key}">{_text(title)}</label></h3>'
        f"<p><small>{_text(hint)}</small></p>"
        f'<textarea id="f-{key}" name="{key}" rows="8" cols="80" maxlength="20000">'
        f"{_text(form.get(key, ''))}</textarea>"
        for key, title, hint in devops_export.SECTIONS
    )
    evaluation = ""
    if export_path:
        rows = "".join(
            f'<p><label for="{cid}">{_text(label)}</label><br>'
            f'<input type="text" id="{cid}" readonly size="80" value="{_text(command)}"> '
            f'<button type="button" data-copy="{cid}">Kopieren</button>'
            f'<span id="{cid}-ok" role="status"></span></p>'
            for cid, label, command in topics_commands(export_path)
        )
        evaluation = (
            "<section><h2>Auswertung starten</h2>"
            "<p>In Copilot den Befehl in den Chat einfügen und den Pfad, wenn danach "
            "gefragt wird. Die Auswertung schlägt Suchbegriffe vor, fragt vor der "
            "Fluid-Topics-Suche nach deiner Bestätigung und zeigt mögliche Treffer.</p>"
            f"{rows}</section><script>{COPY_SCRIPT}</script>"
        )
    return f"""<form method="post" action="/item/{item_id}/export">
<input type="hidden" name="csrf" value="{_text(csrf)}">
<section><h2>Angehängte Dateien</h2>{note}{listing}
<p>Anhänge werden erst nach Klick abgerufen und neben dem Export gespeichert
(nur neue Dateien, nichts wird überschrieben).</p>
<button type="submit" formaction="/item/{item_id}/attachments">Anhänge laden</button></section>
<section><h2>Export-Abschnitte</h2>
<p>Aus dem Azure-Item vorbefüllt (nur vorhandene Felder, nichts erfunden). Du kannst alles
bearbeiten; leere Felder werden im Export als fehlend gekennzeichnet.</p>
{fields}</section>
<section><h2>Export</h2>
<p>Speichert <code>{_text(target)}</code> im Vault (nur neu, nichts wird überschrieben).
Danach <code>/devops-topics</code> starten und das Item aus der lokalen Liste wählen.</p>
<button type="submit">Als Markdown exportieren</button></section></form>{evaluation}"""


def render_detail(
    work_item: dict,
    client,
    additional: list[dict] | None,
    history: list[str] | None,
    actions: str = "",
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
    url = client.web_url(work_item["id"])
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
textarea {{ width: 100%; box-sizing: border-box; font: inherit; }}
button {{ font: inherit; padding: .4rem .8rem; }}
</style></head><body><p><a href="/">← Übersicht</a></p>
<h1>{_text(summary["typ"])} {_text(summary["id"])}: {_text(summary["titel"])}</h1>
<p>TFS-Status: {_text(summary["status"])} · Doku-Status: {_text(editorial_status(tags))}</p>
<p>Azure-Item: <a href="{_text(url)}">{_text(url)}</a></p>
<p>Zugewiesen: {_text(summary["zugewiesen"])} · Tags: {_text(tags or "Keine")}</p>
<section><h2>Anforderungen</h2><h3>Akzeptanzkriterien</h3>
<p>Quelle: Microsoft.VSTS.Common.AcceptanceCriteria</p>
<pre>{_text(texts["Microsoft.VSTS.Common.AcceptanceCriteria"][1])}</pre></section>
<section><h2>Betroffene Topics</h2>
<p>Kein eindeutig zugeordnetes Azure-Feld. Hinweise können in den Originalquellen stehen.
Hinweise stehen in den Originalquellen unten und vorbefüllt im Export unter „Fachliche
Grundlagen“; <code>devops-topics</code> wertet den Export gegen Fluid Topics aus.</p>
</section>
<section><h2>Kommunikation</h2><h3>Verlauf (letzte Ereignisse)</h3>
<p>Quelle: Work-Item-Verlauf; enthält auch Status- und Zuweisungsänderungen.</p>
<pre>{_text(events)}</pre></section>
<section><h2>To-dos</h2>
<p>Kein eindeutig zugeordnetes Azure-Feld. Hinweise können in den Originalquellen stehen.
Aufgaben erfasst du im Export unter „To-dos und offene Fragen“ (Seitenende).</p>
</section>
<section><h2>Weitere Originalquellen (nicht automatisch zugeordnet)</h2>
<h3>{_text(texts["System.Description"][0])}</h3>
<p>Quelle: System.Description</p><pre>{_text(texts["System.Description"][1])}</pre>
<h3>{_text(texts["Microsoft.VSTS.TCM.ReproSteps"][0])}</h3>
<p>Quelle: Microsoft.VSTS.TCM.ReproSteps</p>
<pre>{_text(texts["Microsoft.VSTS.TCM.ReproSteps"][1])}</pre>
<h3>Additional Info</h3>{extra}</section>
{actions}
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
        self.csrf = pysecrets.token_urlsafe(32)
        self.attachment_results: dict[int, list[devops_export.FileResult]] = {}

    def refresh(self) -> None:
        with self.refresh_lock:
            try:
                config, groups = load_groups()
                page = render(groups, datetime.now())
            except Exception:
                with self.lock:
                    self.config, self.page = None, None
                    self.item_ids = frozenset()
                    self.attachment_results = {}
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

    def _load_item(self, item_id: int):
        """Prüft Scope und Policy, lädt das Item frisch: (policy, client, item, recheck)."""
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
        verify_scoped_item(work_item, item_id, policy.azdevops.projekt, DASHBOARD_DEPARTMENT)
        return policy, client, work_item, recheck

    def _extras(self, client, item_id: int, work_item: dict, recheck):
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
        return additional, history

    def current_detail(
        self,
        item_id: int,
        notice: str = "",
        form: dict[str, str] | None = None,
        export_path: str = "",
    ) -> str:
        policy, client, work_item, recheck = self._load_item(item_id)
        additional, history = self._extras(client, item_id, work_item, recheck)
        with self.lock:
            files = self.attachment_results.get(item_id)
        can_export = policy.allows("devops_export")
        if form is None:
            form = devops_export.prefill_sections(
                work_item, client.web_url(item_id), additional, history
            )
        actions = render_actions(
            item_id,
            self.csrf,
            can_export,
            files,
            form,
            notice,
            export_path,
            devops_export.target_path(policy, work_item) if can_export else "",
        )
        page = render_detail(work_item, client, additional, history, actions)
        recheck()
        return page

    def attachments_action(self, item_id: int, form: dict[str, str]) -> str:
        """Lädt die Anhänge des gewählten Items (nur auf Klick) und legt sie neu im Vault ab."""
        policy, client, work_item, recheck = self._load_item(item_id)
        policy.require("devops_export")
        try:
            attachments = client.attachments(item_id)
        except BrainError:
            return self.current_detail(item_id, "Anhänge konnten nicht abgerufen werden.", form)
        recheck()
        try:
            files = devops_export.save_attachments(
                vault.vault_root(), policy, client, work_item, attachments
            )
        except (BrainError, OSError) as exc:
            return self.current_detail(item_id, f"Anhänge nicht gespeichert: {exc}", form)
        with self.lock:
            self.attachment_results[item_id] = files
        failed = sum(r.status in {"fehler", "übersprungen"} for r in files)
        notice = f"{len(files)} Anhangsdatei(en) verarbeitet, {failed} mit Hinweis oder Fehler."
        return self.current_detail(item_id, notice, form)

    def export_action(self, item_id: int, form: dict[str, str]) -> str:
        """Schreibt den Markdown-Export; verweigert bei vorhandener Datei."""
        policy, client, work_item, recheck = self._load_item(item_id)
        policy.require("devops_export")
        additional, history = self._extras(client, item_id, work_item, recheck)
        inputs = {key: form.get(key, "")[:20000] for key, _, _ in devops_export.SECTIONS}
        with self.lock:
            files = self.attachment_results.get(item_id)
        try:
            path = devops_export.export_item(
                vault.vault_root(), policy, client, work_item, inputs, additional, history, files
            )
        except (BrainError, OSError) as exc:
            return self.current_detail(item_id, f"Export nicht möglich: {exc}", form)
        notice = f"Export gespeichert: {path}. Nächster Schritt: Auswertung unten starten."
        return self.current_detail(item_id, notice, inputs, path)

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


MAX_FORM_BYTES = 200_000
CSP = (
    f"default-src 'none'; style-src 'unsafe-inline'; script-src '{COPY_SCRIPT_HASH}'; "
    "form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
)


def make_handler(dashboard: Dashboard, port: int):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    origins = {f"http://{host}" for host in hosts}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, content: str) -> None:
            data = content.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", CSP)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.headers.get("Host") not in hosts:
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
            self._send(code, content)

        def do_POST(self) -> None:
            if self.headers.get("Host") not in hosts:
                self.send_error(400)
                return
            if self.headers.get("Origin") not in origins:  # fremde Seiten dürfen nichts auslösen
                self.send_error(403)
                return
            action = re.fullmatch(r"/item/([1-9][0-9]{0,9})/(attachments|export)", self.path)
            if action is None:
                self.send_error(404)
                return
            ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
            if ctype != "application/x-www-form-urlencoded":
                self.send_error(415)
                return
            try:
                length = int(self.headers.get("Content-Length") or "")
            except ValueError:
                self.send_error(411)
                return
            if not 0 <= length <= MAX_FORM_BYTES:
                self.send_error(413)
                return
            try:
                raw = self.rfile.read(length).decode("utf-8")
                fields = parse_qs(raw, keep_blank_values=True, max_num_fields=30)
            except ValueError:
                self.send_error(400)
                return
            form = {key: values[0] for key, values in fields.items()}
            if not hmac.compare_digest(form.pop("csrf", "").encode(), dashboard.csrf.encode()):
                self.send_error(403)
                return
            item_id = int(action.group(1))
            try:
                run = (
                    dashboard.attachments_action
                    if action.group(2) == "attachments"
                    else (dashboard.export_action)
                )
                content, code = run(item_id, form), 200
            except (BrainError, OSError):
                content = "Aktion nicht verfügbar. Policy, Scope und Abruf prüfen."
                code = 503
            self._send(code, content)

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
