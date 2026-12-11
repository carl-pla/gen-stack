"""Lokale, flüchtige Übersicht über ausdrücklich freigegebene DevOps-Profile."""

from __future__ import annotations

import base64
import hashlib
import hmac
import html
import json
import re
import secrets as pysecrets
import sys
import threading
from collections import Counter
from collections.abc import Callable
from datetime import datetime, time, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from brain import devops_export, devops_ui, quellen, vault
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


TOKENS = """
:root { color-scheme: light dark;
  --bg: #f4f6f6; --surface: #ffffff; --text: #17262b; --muted: #4a5f66; --border: #d3dcdc;
  --link: #00598f; --accent: #006262; --on-accent: #ffffff; --focus: #00598f;
  --done-fg: #145a32; --done-bg: #e6f5eb; --active-fg: #004b83; --active-bg: #e2f1fc;
  --blocked-fg: #8a1c17; --blocked-bg: #ffebe8; --other-fg: #50400b; --other-bg: #fbf3d9;
  --radius: .6rem; --shadow: 0 1px 2px rgb(0 0 0 / .06); }
@media (prefers-color-scheme: dark) { :root {
  --bg: #11191c; --surface: #182226; --text: #e6eef0; --muted: #a3b5ba; --border: #2b3a3f;
  --link: #7cc4f2; --accent: #4fd0d0; --on-accent: #0b1a1c; --focus: #7cc4f2;
  --done-fg: #8fe0b0; --done-bg: #12301f; --active-fg: #9ad2f7; --active-bg: #11293d;
  --blocked-fg: #ffb4ae; --blocked-bg: #3a1816; --other-fg: #f0d98a; --other-bg: #34290b;
  --shadow: none; } }
"""
STYLE = (
    TOKENS
    + """
* { box-sizing: border-box; }
body { margin: 0; font: 1rem/1.55 ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  color: var(--text); background: var(--bg); }
.wrap { max-width: 72rem; margin: auto; padding: 0 1.25rem 3rem; }
.top { background: var(--surface); border-bottom: 1px solid var(--border);
  border-top: .25rem solid var(--accent); margin-bottom: 1.5rem; }
.top .wrap { padding-top: 1.25rem; padding-bottom: 1.1rem; }
h1 { margin: 0 0 .35rem; font-size: 1.6rem; line-height: 1.25; letter-spacing: -.01em; }
h2 { font-size: 1.1rem; margin: 0 0 .6rem; } h3 { font-size: .95rem; margin: 1rem 0 .3rem; }
.meta { color: var(--muted); margin: .2rem 0; font-size: .92rem; }
.mono, code, .id { font-size: .92em;
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.id { color: var(--muted); }
a { color: var(--link); text-underline-offset: .15em; }
a:focus-visible, summary:focus-visible, button:focus-visible, textarea:focus-visible,
input:focus-visible { outline: .18rem solid var(--focus); outline-offset: .15rem; }
.card, details, section { background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); box-shadow: var(--shadow); margin: .9rem 0; padding: 1rem 1.15rem;
  transition: border-color .12s; }
details:hover, section:hover { border-color: var(--muted); }
summary { cursor: pointer; font-weight: 650; display: flex; flex-wrap: wrap; gap: .5rem;
  align-items: baseline; }
summary span { color: var(--muted); font-weight: 400; font-size: .9rem; }
.counts { display: flex; flex-wrap: wrap; gap: .4rem; margin: .9rem 0 .4rem; }
.badge, .chip { display: inline-block; border-radius: 999px; padding: .1rem .65rem;
  font-size: .82rem; font-weight: 600; border: 1px solid currentColor; }
.chip { color: var(--muted); font-weight: 500; border-color: var(--border); }
.done { color: var(--done-fg); background: var(--done-bg); }
.active { color: var(--active-fg); background: var(--active-bg); }
.blocked { color: var(--blocked-fg); background: var(--blocked-bg); }
.other { color: var(--other-fg); background: var(--other-bg); }
ul { padding: 0; list-style: none; margin: .5rem 0; }
li { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
  gap: .5rem 1rem; padding: .7rem 0; border-top: 1px solid var(--border);
  overflow-wrap: anywhere; }
table { border-collapse: collapse; width: -webkit-fill-available; width: stretch;
  margin-top: .6rem; }
th { text-align: left; font-size: .75rem; letter-spacing: .06em; text-transform: uppercase;
  color: var(--muted); font-weight: 600; padding: .4rem .6rem;
  border-bottom: 1px solid var(--border); }
td { padding: .6rem; border-bottom: 1px solid var(--border); vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; } tbody tr:hover { background: var(--bg); }
td.id { width: 5.5rem; white-space: nowrap; color: var(--muted); }
td.t { overflow-wrap: anywhere; } td.r { text-align: right; white-space: nowrap; width: 6rem; }
.badge, .chip { min-width: 7rem; text-align: center; white-space: nowrap; }
.sr { position: absolute; left: -999rem; }
.state { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; }
pre { font: inherit; white-space: pre-wrap; overflow-wrap: anywhere; margin: .3rem 0; }
dt { font-weight: 650; } dd { margin: .2rem 0 1rem; }
textarea { display: block; width: -webkit-fill-available; width: -moz-available;
  width: stretch; font: .92rem/1.5 ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  color: var(--text); background: var(--bg); border: 1px solid var(--border);
  border-radius: .4rem; padding: .6rem; }
input[type=text] { font: inherit; color: var(--text); background: var(--bg);
  border: 1px solid var(--border); border-radius: .4rem; padding: .35rem .5rem; }
button { font: inherit; font-weight: 600; cursor: pointer; color: var(--on-accent);
  background: var(--accent); border: 0; border-radius: .4rem; padding: .45rem 1rem; }
button:hover { filter: brightness(1.1); }
small, .hint { color: var(--muted); }
.back { display: inline-block; margin: 1rem 0 .2rem; }
.srcs summary { font-weight: 600; }
.srcs { padding: .75rem 1.15rem; }
.todo { display: block; padding: .15rem 0; border: 0; }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
"""
)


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
                source = f'<a href="{_text(url)}" rel="noopener noreferrer">Azure ↗</a>'
            id_cell = f"{item_id}" if type(item_id) is int and item_id > 0 else ""
            rows.append(
                f'<tr><td class="id">{id_cell}</td><td class="t">{title}</td>'
                f'<td><span class="badge {status_class(status)}">{_text(status)}</span></td>'
                f'<td><span class="chip">{doku_status}</span></td>'
                f'<td class="r">{source}</td></tr>'
            )
        table = (
            '<table><thead><tr><th scope="col">ID</th><th scope="col">Titel</th>'
            '<th scope="col">TFS-Status</th><th scope="col">Doku-Status</th>'
            '<th scope="col"><span class="sr">Azure</span></th></tr></thead>'
            f"<tbody>{''.join(rows)}</tbody></table>"
            if rows
            else '<p class="hint">Keine Work Items gefunden.</p>'
        )
        sections.append(
            f"<details open><summary>{_text(name)} <span>({len(items)} Work Items)</span></summary>"
            f'<div class="counts" aria-label="Statusanzahlen">{badges}</div>{table}</details>'
        )
    body = "".join(sections)
    stamp = updated.strftime("%d.%m.%Y %H:%M")
    scope = f"Abteilung: {_text(DASHBOARD_DEPARTMENT)}"
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="refresh" content="300"><title>Work-Item-Übersicht</title>
<style>{STYLE}</style></head><body><header class="top"><div class="wrap">
<h1>Work-Item-Übersicht</h1>
<p class="meta">{scope} · Stand: {stamp} · Status im Original</p>
<p class="meta">Ausgeblendet: Done, Closed und Completed. Resolved bleibt sichtbar.</p>
</div></header>
<main class="wrap">{body}</main></body></html>"""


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


def _standard_todos() -> str:
    items = "".join(f'<li class="todo">☐ {_text(t)}</li>' for t in devops_export.STANDARD_TODOS)
    return f'<ul class="hint" aria-label="Standard-To-dos">{items}</ul>'


def _section_cards(sections: dict[str, str]) -> str:
    """Nur lesende Ansicht der Export-Abschnitte (wenn kein Export freigegeben ist)."""
    cards = []
    for key, title, hint in devops_export.SECTIONS:
        text = _text(sections.get(key, "").strip() or devops_export.MISSING.strip("_"))
        std = _standard_todos() if key == "todos" else ""
        cards.append(
            f'<section><h2>{_text(title)}</h2><p class="hint">{_text(hint)}</p>{std}'
            f"<pre>{text}</pre></section>"
        )
    return "".join(cards)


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
        f'<section><h2><label for="f-{key}">{_text(title)}</label></h2>'
        f'<p class="hint">{_text(hint)}</p>'
        f"{_standard_todos() if key == 'todos' else ''}"
        f'<textarea id="f-{key}" name="{key}" rows="8" maxlength="20000">'
        f"{_text(form.get(key, ''))}</textarea></section>"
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
<p class="hint">Aus dem Azure-Item vorbefüllt (nur vorhandene Felder, nichts erfunden). Alles ist
bearbeitbar; leere Felder werden im Export als fehlend gekennzeichnet.</p>
{fields}
<section><h2>📎 Anhänge</h2>{note}{listing}
<p class="hint">Anhänge werden erst nach Klick abgerufen und neben dem Export gespeichert
(nur neue Dateien, nichts wird überschrieben).</p>
<button type="submit" formaction="/item/{item_id}/attachments">Anhänge laden</button></section>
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
    sections: dict[str, str] | None = None,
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
    state = str(summary["status"] or "Unbekannt")
    body_sections = _section_cards(sections) if sections is not None else ""
    originals = "".join(
        f'<h3>{_text(texts[key][0])}</h3><p class="hint">Quelle: {key}</p>'
        f"<pre>{_text(texts[key][1])}</pre>"
        for key in (
            "Microsoft.VSTS.Common.AcceptanceCriteria",
            "System.Description",
            "Microsoft.VSTS.TCM.ReproSteps",
        )
    )
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Work-Item-Details</title><style>{STYLE}</style></head><body>
<header class="top"><div class="wrap"><a class="back" href="/">← Übersicht</a>
<h1><span class="id">{_text(summary["typ"])} {_text(summary["id"])}</span>
{_text(summary["titel"])}</h1>
<p class="state"><span class="badge {status_class(state)}">TFS: {_text(state)}</span>
<span class="chip">Doku: {_text(editorial_status(tags))}</span>
<span class="chip">Zugewiesen: {_text(summary["zugewiesen"])}</span>
<span class="chip">Tags: {_text(tags or "Keine")}</span></p>
<p class="meta">Azure-Item: <a href="{_text(url)}">{_text(url)}</a></p></div></header>
<main class="wrap">
{body_sections}{actions}
<details class="srcs"><summary>Originalquellen aus Azure
<span>(Details zum Nachlesen)</span></summary>
{originals}
<h3>Verlauf (letzte Ereignisse)</h3><p class="hint">Quelle: Work-Item-Verlauf</p>
<pre>{_text(events)}</pre>
<h3>Additional Info</h3>{extra}</details>
<p class="hint">Für eine semantische Einordnung dieses Items den Agenten gezielt fragen;
Quellen und Unsicherheiten sind anzugeben.</p></main></body></html>"""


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
        self.groups: list[tuple[str, list[dict]]] = []
        self.updated: datetime | None = None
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
                    self.groups, self.updated = [], None
                    self.item_ids = frozenset()
                    self.attachment_results = {}
                    self.generation += 1
                raise
            with self.lock:
                self.config, self.page = config, page
                self.groups, self.updated = groups, datetime.now()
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
        page = render_detail(
            work_item, client, additional, history, actions, None if can_export else form
        )
        recheck()
        return page

    def _attachments_core(self, item_id: int) -> str:
        """Lädt die Anhänge (nur auf Klick), legt sie neu im Vault ab; liefert den Hinweistext."""
        policy, client, work_item, recheck = self._load_item(item_id)
        policy.require("devops_export")
        try:
            attachments = client.attachments(item_id)
        except BrainError:
            return "Anhänge konnten nicht abgerufen werden."
        recheck()
        try:
            files = devops_export.save_attachments(
                vault.vault_root(), policy, client, work_item, attachments
            )
        except (BrainError, OSError) as exc:
            return f"Anhänge nicht gespeichert: {exc}"
        with self.lock:
            self.attachment_results[item_id] = files
        failed = sum(r.status in {"fehler", "übersprungen"} for r in files)
        return f"{len(files)} Anhangsdatei(en) verarbeitet, {failed} mit Hinweis oder Fehler."

    def _export_core(self, item_id: int, form: dict[str, str]) -> tuple[str, dict[str, str], str]:
        """Schreibt den Export, verweigert bei vorhandener Datei: (Hinweis, Felder, Pfad)."""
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
            return f"Export nicht möglich: {exc}", form, ""
        notice = f"Export gespeichert: {path}. Nächster Schritt: Auswertung unten starten."
        return notice, inputs, str(path)

    def attachments_action(self, item_id: int, form: dict[str, str]) -> str:
        """Lädt die Anhänge des gewählten Items (nur auf Klick) und legt sie neu im Vault ab."""
        return self.current_detail(item_id, self._attachments_core(item_id), form)

    def export_action(self, item_id: int, form: dict[str, str]) -> str:
        """Schreibt den Markdown-Export; verweigert bei vorhandener Datei."""
        notice, fields, path = self._export_core(item_id, form)
        return self.current_detail(item_id, notice, fields, path)

    # --- JSON für die neue Oberfläche (/neu/); gleiche Prüfungen wie die HTML-Seiten ---

    def api_overview(self) -> dict:
        self.current_page()  # Policy, Scope und Abrufstand wie bei der alten Übersicht
        with self.lock:
            groups, updated = self.groups, self.updated
        items = []
        for name, rows in groups:
            for item in rows:
                item_id = item.get("id")
                if type(item_id) is not int or item_id <= 0:
                    continue
                status = str(item.get("status") or "Unbekannt")
                url = str(item.get("url") or "")
                parts = urlsplit(url)
                safe = parts.scheme == "https" and parts.hostname and not parts.username
                items.append(
                    {
                        "id": item_id,
                        "title": str(item.get("titel") or "(Ohne Titel)"),
                        "status": status,
                        "statusClass": status_class(status),
                        "doku": str(item.get("doku_status") or "Nicht gesetzt"),
                        "assignee": name,
                        "url": url if safe else "",
                    }
                )
        return {
            "csrf": self.csrf,
            "department": DASHBOARD_DEPARTMENT,
            "updated": updated.strftime("%d.%m.%Y %H:%M") if updated else "",
            "items": items,
        }

    def api_detail(
        self,
        item_id: int,
        notice: str = "",
        sections: dict[str, str] | None = None,
        export_path: str = "",
    ) -> dict:
        policy, client, work_item, recheck = self._load_item(item_id)
        additional, history = self._extras(client, item_id, work_item, recheck)
        with self.lock:
            files = self.attachment_results.get(item_id)
        can_export = policy.allows("devops_export")
        values = devops_export.prefill_sections(
            work_item, client.web_url(item_id), additional, history
        )
        values = {**values, **(sections or {})}
        summary = client._summary(work_item)
        fields = work_item["fields"]
        tags = fields.get("System.Tags") or ""
        originals = []
        for key in (
            "Microsoft.VSTS.Common.AcceptanceCriteria",
            "System.Description",
            "Microsoft.VSTS.TCM.ReproSteps",
        ):
            value = fields.get(key) or ""
            if not isinstance(value, str):
                raise BrainError("Ungültiges Work-Item-Textfeld.")
            originals.append(
                {
                    "label": TEXTFELDER[key],
                    "source": key,
                    "text": html_to_text(value).strip() or "Nicht vorhanden.",
                }
            )
        status = str(summary["status"] or "Unbekannt")
        target = devops_export.target_path(policy, work_item) if can_export else ""
        recheck()
        return {
            "id": item_id,
            "title": str(summary["titel"] or ""),
            "type": str(summary["typ"] or ""),
            "status": status,
            "statusClass": status_class(status),
            "doku": editorial_status(tags),
            "assignee": str(summary["zugewiesen"] or ""),
            "tags": str(tags),
            "url": client.web_url(item_id),
            "canExport": can_export,
            "target": target,
            "files": None
            if files is None
            else [
                {"name": r.name, "status": r.status, "detail": r.detail, "path": r.path}
                for r in files
            ],
            "sections": [
                {"key": key, "title": title, "hint": hint, "value": values.get(key, "")}
                for key, title, hint in devops_export.SECTIONS
            ],
            "standardTodos": list(devops_export.STANDARD_TODOS),
            "originals": originals,
            "history": None if history is None else "\n".join(history),
            "additional": None
            if additional is None
            else [
                {"label": row["label"], "field": row["feld"], "value": row["wert"]}
                for row in additional
            ],
            "notice": notice,
            "exportPath": export_path,
            "commands": [
                {"id": cid, "label": label, "text": text}
                for cid, label, text in topics_commands(export_path)
            ]
            if export_path
            else [],
        }

    def api_attachments(self, item_id: int, sections: dict[str, str]) -> dict:
        return self.api_detail(item_id, self._attachments_core(item_id), sections)

    def api_export(self, item_id: int, sections: dict[str, str]) -> dict:
        notice, fields, path = self._export_core(item_id, sections)
        return self.api_detail(item_id, notice, fields, path)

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

        def _send_json(self, code: int, payload: dict) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'")
            self.end_headers()
            self.wfile.write(data)

        def _get_neu(self) -> None:
            """Neue Oberfläche: statische Dateien unter /neu/ und JSON unter /api/."""
            api = re.fullmatch(r"/api/(items|item/([1-9][0-9]{0,9}))", self.path)
            if api is not None:
                try:
                    payload = (
                        dashboard.api_overview()
                        if api.group(2) is None
                        else dashboard.api_detail(int(api.group(2)))
                    )
                    code = 200
                except (BrainError, OSError):
                    payload = {"error": "Anzeige nicht verfügbar. Policy, Scope und Abruf prüfen."}
                    code = 503
                self._send_json(code, payload)
                return
            found = devops_ui.asset(self.path)
            if found is None:
                self.send_error(404)
                return
            data, kind = found
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", devops_ui.CSP)
            self.end_headers()
            self.wfile.write(data)

        def _post_api(self, item_id: int, action: str) -> None:
            ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
            if ctype != "application/json":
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
            token = self.headers.get("X-CSRF-Token") or ""
            if not hmac.compare_digest(token.encode(), dashboard.csrf.encode()):
                self.send_error(403)
                return
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                raw = body["sections"]
                if not isinstance(raw, dict):
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                self.send_error(400)
                return
            sections = {
                key: value[:20000]
                for key, _, _ in devops_export.SECTIONS
                if isinstance((value := raw.get(key, "")), str)
            }
            try:
                run = dashboard.api_attachments if action == "attachments" else dashboard.api_export
                payload, code = run(item_id, sections), 200
            except (BrainError, OSError):
                payload = {"error": "Aktion nicht verfügbar. Policy, Scope und Abruf prüfen."}
                code = 503
            self._send_json(code, payload)

        def do_GET(self) -> None:
            if self.headers.get("Host") not in hosts:
                self.send_error(400)
                return
            if self.path.startswith(("/api/", "/neu")):
                self._get_neu()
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
            api = re.fullmatch(r"/api/item/([1-9][0-9]{0,9})/(attachments|export)", self.path)
            if api is not None:
                self._post_api(int(api.group(1)), api.group(2))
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
    print(f"Neue Oberfläche: http://127.0.0.1:{port}/neu/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()
