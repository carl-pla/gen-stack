"""MCP-Server (stdio) als dünne Hülle um dieselben Funktionen wie die CLI. Für Copilot in VS Code.

Welche Tools es gibt, entscheidet die Policy beim Start: Gesperrtes wird gar nicht erst angeboten.
Jeder Aufruf eines freigegebenen Tools prüft die aktuelle Policy erneut:
Entzogene Rechte wirken sofort, neue Rechte erst nach Neustart des Servers.
Start: `brain mcp` (Konfiguration in `.vscode/mcp.json`, erzeugt von `brain policy apply`).
"""

from __future__ import annotations

from collections.abc import Callable

from brain import inbox, vault
from brain import policy as pol
from brain.vault import BrainError


def _graph(policy: pol.Policy):
    from brain.m365 import auth
    from brain.m365.graph import Graph

    return Graph(token=lambda: auth.token(policy))


def _require_now(action: str) -> None:
    """Policy zum Zeitpunkt des Aufrufs prüfen, nicht nur beim Start."""
    pol.load().require(action)


def tools(policy: pol.Policy) -> dict[str, Callable]:
    """Name -> Funktion. Reine Python-Funktionen, damit sie ohne MCP testbar sind."""
    out: dict[str, Callable] = {}

    def search(query: str, type: str | None = None, folder: str | None = None, limit: int = 10):
        """Volltextsuche im Vault (Dateinamen und Inhalt): Pfad, Zeile, Ausschnitt."""
        hits, _ = vault.search(vault.vault_root(), query, type_=type, folder=folder, limit=limit)
        return hits

    def read(name: str):
        """Eine Notiz lesen (Dateiname ohne .md oder relativer Pfad)."""
        return vault.read_note(vault.vault_root(), name)

    def related(name: str):
        """Beziehungen einer Notiz: up, related, Links und Backlinks."""
        return vault.related(vault.vault_root(), name)

    def rights():
        """Was der Agent laut Policy darf."""
        return pol.rights_markdown(policy)

    out.update(search=search, read=read, related=related, rights=rights)

    if policy.allows("inbox"):

        def inbox_add(text: str, title: str | None = None):
            """Neue Rohnotiz in 00_Inbox/ anlegen (überschreibt nie etwas)."""
            root = vault.vault_root()
            return {"path": vault.rel(root, inbox.add(root, text, title=title))}

        def inbox_add_quelle(
            quelle: str,
            quelle_id: str,
            url: str,
            kategorie: str,
            text: str,
            title: str | None = None,
        ):
            """Einzelnes Quellenobjekt (azdevops|gitlab|fluidtopics) mit Metadaten und
            Dublettenprüfung in 00_Inbox/ speichern. Erst nach Vorschau und Nutzerbestätigung
            aufrufen."""
            root = vault.vault_root()
            path, duplicate = inbox.add_source(
                root,
                quelle=quelle,
                quelle_id=quelle_id,
                url=url,
                kategorie=kategorie,
                text=text,
                title=title,
            )
            return {"path": vault.rel(root, path), "duplicate": duplicate}

        out["inbox_add"] = inbox_add
        out["inbox_add_quelle"] = inbox_add_quelle

    days = policy.m365.max_tage
    if policy.allows("m365_mail"):
        from brain.m365 import mail, render

        def m365_mail_list(
            since_days: int = 7, sender: str | None = None, search: str | None = None,
            limit: int = 20,
        ):  # fmt: skip
            """Outlook-Mails auflisten (nur lesen): Datum, Absender, Betreff, Vorschau, id."""
            _require_now("m365_mail")
            msgs = mail.list_messages(_graph(policy), days=min(since_days, days), sender=sender,
                                      search=search, limit=limit)  # fmt: skip
            return [render.mail_summary(m) for m in msgs]

        def m365_mail_read(message_id: str):
            """Eine Mail als Text lesen (nur lesen)."""
            _require_now("m365_mail")
            return render.mail_markdown(mail.get_message(_graph(policy), message_id))

        out.update(m365_mail_list=m365_mail_list, m365_mail_read=m365_mail_read)

    if policy.allows("m365_teams"):
        from brain.m365 import render, teams

        def m365_teams_chats(limit: int = 20):
            """Teams-Chats auflisten (id, Titel)."""
            _require_now("m365_teams")
            return [{"id": c["id"], "titel": render.chat_title(c)}
                    for c in teams.list_chats(_graph(policy), limit)]  # fmt: skip

        def m365_teams_messages(chat_id: str, since_days: int = 7):
            """Nachrichten eines Chats lesen (chronologisch)."""
            _require_now("m365_teams")
            msgs = teams.chat_messages(_graph(policy), chat_id, days=min(since_days, days))
            return "\n".join(render.message_line(m) for m in msgs)

        out.update(m365_teams_chats=m365_teams_chats, m365_teams_messages=m365_teams_messages)

    out.update(quellen_tools(policy))
    return out


def _q(name: str):
    """Client zum Zeitpunkt des Aufrufs: aktuelle Policy und aktueller Token."""
    from brain import quellen

    return quellen.client(name, pol.load())


def quellen_tools(policy: pol.Policy) -> dict[str, Callable]:
    """Tools der Wissensquellen (nur lesen), nur für freigegebene Quellen."""
    out: dict[str, Callable] = {}
    if policy.allows("quelle_gitlab"):

        def gitlab_projekte(suche: str = "", limit: int = 20):
            """GitLab-Projekte finden (in den konfigurierten Gruppen bzw. eigene): Pfad, id, URL."""
            return _q("gitlab").projekte(suche, limit)

        def gitlab_projekt(projekt: str):
            """Projekt-ID oder -Pfad auflösen: Projektpfad, URL und Default-Branch."""
            return _q("gitlab").projekt(projekt)

        def gitlab_issues(projekt: str, status: str = "opened", suche: str = "", limit: int = 20):
            """Issues eines Projekts (projekt = 'gruppe/name'), status: opened | closed | all."""
            return _q("gitlab").issues(projekt, status, suche, limit)

        def gitlab_issue(projekt: str, iid: int):
            """Ein Issue mit Beschreibung und Kommentaren."""
            return _q("gitlab").issue(projekt, iid)

        def gitlab_mrs(projekt: str, status: str = "opened", limit: int = 20):
            """Merge Requests eines Projekts, status: opened | merged | closed | all."""
            return _q("gitlab").mrs(projekt, status, limit)

        def gitlab_datei(projekt: str, pfad: str, ref: str = ""):
            """Inhalt einer Datei (ref leer = Default-Branch)."""
            return _q("gitlab").datei(projekt, pfad, ref)

        def gitlab_suche(begriff: str, projekt: str = "", limit: int = 20):
            """Code-Suche in einem Projekt oder in den konfigurierten Gruppen."""
            return _q("gitlab").suche(begriff, projekt, limit)

        def gitlab_commits(projekt: str, ref: str = "", limit: int = 20):
            """Letzte Commits eines Projekts."""
            return _q("gitlab").commits(projekt, ref, limit)

        out.update(gitlab_projekte=gitlab_projekte, gitlab_projekt=gitlab_projekt,
                   gitlab_issues=gitlab_issues,
                   gitlab_issue=gitlab_issue, gitlab_mrs=gitlab_mrs, gitlab_datei=gitlab_datei,
                   gitlab_suche=gitlab_suche, gitlab_commits=gitlab_commits)  # fmt: skip

    if policy.allows("quelle_azdevops"):

        def devops_profile():
            """Lokal freigegebene AssignedTo-Profile (keine TFS-Benutzerliste)."""
            current = pol.load()
            current.require("quelle_azdevops")
            return list(current.azdevops.personen)

        def devops_personen(suche: str = "", limit: int = 20):
            """Begrenzte Personenliste aus den Teams des konfigurierten TFS-Projekts.
            Liefert exakte AssignedTo-Anzeigenamen zur Auswahl; höchstens 50 Treffer."""
            return _q("azdevops").personen_suchen(suche, limit)

        def devops_meine(
            offen: bool = True,
            typen: list[str] | None = None,
            limit: int = 3,
            person: str = "",
            status: list[str] | None = None,
        ):
            """Work Items des Token-Besitzers oder eines lokal freigegebenen AssignedTo-Profils.
            Andere Profile nur nach expliziter Benennung und Nutzerbestätigung abfragen. typen z. B.
            ['Bug', 'Task', 'Feature'], status z. B. ['Active', 'New', 'Resolved']; max. 100."""
            return _q("azdevops").meine(offen, typen, limit, person, status)

        def devops_item(id: int, verlauf: int = 15):
            """Ein Work Item als Text: Beschreibung, Reproduktion, Akzeptanzkriterien, Verlauf."""
            return _q("azdevops").item(id, verlauf)

        def devops_additional_info(id: int):
            """Befüllte Additional-Info-Felder eines einzelnen Work Items aus dem TFS-Formular."""
            return _q("azdevops").additional_info(id)

        out.update(devops_profile=devops_profile, devops_personen=devops_personen,
                   devops_meine=devops_meine, devops_item=devops_item,
                   devops_additional_info=devops_additional_info)  # fmt: skip

    if policy.allows("quelle_azdevops_abteilungen"):

        def devops_abteilungen():
            """Explizit freigegebene vollständige letzte Klammerwerte; keine Aliasse."""
            current = pol.load()
            current.require("quelle_azdevops_abteilungen")
            return list(current.azdevops.abteilungen)

        out["devops_abteilungen"] = devops_abteilungen

    if policy.allows("devops_export"):

        def devops_export(
            id: int, mit_anhaengen: bool = False, eingaben: dict[str, str] | None = None
        ):
            """Work Item der freigegebenen Abteilung nach template.md exportieren (nur neue Dateien
            im Policy-Ordner export_ordner). Nur auf ausdrückliche Bitte; Anhänge nur mit
            mit_anhaengen=True. eingaben: Abschnittsname -> Text (verortung, stand, entscheidungen,
            todos, terminologie, grundlagen, fragen); Fehlendes bleibt als fehlend markiert."""
            from brain import devops_export as export
            from brain.devops_dashboard import DASHBOARD_DEPARTMENT

            current = pol.load()
            current.require("devops_export")
            allowed = {key for key, _, _ in export.SECTIONS}
            clean = {
                k: v for k, v in (eingaben or {}).items() if k in allowed and isinstance(v, str)
            }
            path, files = export.run_export(
                _q("azdevops"), current, id, DASHBOARD_DEPARTMENT, clean, mit_anhaengen
            )
            report = [{"name": f.name, "status": f.status, "detail": f.detail} for f in files or []]
            return {"export": path, "anhaenge": report if files is not None else "nicht geladen"}

        out["devops_export"] = devops_export

        def devops_ablage():
            """Lokal exportierte Work Items im Vault-Ordner export_ordner auflisten (nur lesen):
            ID, Typ, Titel, Azure-URL und Vault-Pfad der Export-Datei zur Auswahl."""
            from brain import devops_export as export

            current = pol.load()
            current.require("devops_export")
            return export.list_exports(vault.vault_root(), current)

        out["devops_ablage"] = devops_ablage

        def devops_export_lesen(pfad: str):
            """Vorhandenen Export mit Inhalt und SHA-256 für eine Änderungsvorschau lesen."""
            from brain import devops_export as export

            return export.read_export(vault.vault_root(), pol.load(), pfad)

        out["devops_export_lesen"] = devops_export_lesen

    if policy.allows("devops_export_bearbeiten"):

        def devops_export_aktualisieren(pfad: str, text: str, sha256: str, bestaetigt: bool):
            """Nur nach Vorschau und ausdrücklichem OK: ausgewählten Export aktualisieren.
            SHA-256 aus devops_export_lesen verhindert veraltete Änderungen."""
            from brain import devops_export as export

            path = export.update_export(
                vault.vault_root(), pol.load(), pfad, text, sha256, confirmed=bestaetigt
            )
            return {"pfad": path, "gespeichert": True}

        out["devops_export_aktualisieren"] = devops_export_aktualisieren

    if policy.allows("quelle_fluidtopics"):

        def ft_suche(begriff: str, sprache: str = "", limit: int = 10):
            """Dokumentation durchsuchen: Titel, Pfad, Auszug, map_id/content_id, URL."""
            return _q("fluidtopics").suche(begriff, sprache, limit)

        def ft_inhalt(map_id: str, content_id: str):
            """Ein Topic als Text lesen (ids aus ft_suche)."""
            return _q("fluidtopics").inhalt(map_id, content_id)

        out.update(ft_suche=ft_suche, ft_inhalt=ft_inhalt)
    return out


def build_server(policy: pol.Policy | None = None):
    policy = policy or pol.load()
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as e:
        raise BrainError(
            "MCP-Paket fehlt. Installieren: uv tool install --force '<synapse>[mcp]'", 2
        ) from e
    server = FastMCP("brain")
    for name, func in tools(policy).items():
        server.tool(name=name)(func)
    return server


def main() -> int:
    build_server().run()  # stdio
    return 0
