"""Lokale, flüchtige Übersicht über ausdrücklich freigegebene DevOps-Profile."""

from __future__ import annotations

import html
import sys
import threading
from collections import Counter
from collections.abc import Callable
from datetime import datetime, time, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from brain import policy as pol
from brain import quellen
from brain.quellen.azdevops import matches_department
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
            status = str(item.get("status") or "Unbekannt")
            url = str(item.get("url") or "")
            parts = urlsplit(url)
            if parts.scheme == "https" and parts.hostname and not parts.username:
                title = f'<a href="{_text(url)}" rel="noopener noreferrer">{title}</a>'
            rows.append(
                f"<li><span>{title}</span>"
                f'<span class="badge {status_class(status)}">{_text(status)}</span></li>'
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
<p>{scope} · Stand: {stamp} · Status im Original</p></header>
<main>{body}</main></body></html>"""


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

    def refresh(self) -> None:
        with self.refresh_lock:
            try:
                config, groups = load_groups()
                page = render(groups, datetime.now())
            except Exception:
                with self.lock:
                    self.config, self.page = None, None
                raise
            with self.lock:
                self.config, self.page = config, page

    def current_page(self) -> str:
        policy = pol.load()
        policy.require("quelle_azdevops")
        policy.require("quelle_azdevops_abteilungen")
        with self.lock:
            if self.config != policy.azdevops or self.page is None:
                raise BrainError("Übersicht nicht verfügbar; Policy oder Abruf prüfen.", 2)
            return self.page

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
            if self.path != "/":
                self.send_error(404)
                return
            try:
                content = dashboard.current_page()
                code = 200
            except BrainError:
                content = "Übersicht nicht verfügbar. Policy und letzten Abruf prüfen."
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
