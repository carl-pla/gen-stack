"""CLI der Wissensquellen (nur lesen): `brain gitlab …`, `brain devops …`, `brain ft …`.

Listen kommen als JSON (gut für Agents), Einzelinhalte als Text.
Policy und Token prüft `quellen.client`.
"""

from __future__ import annotations

import argparse
import json
import sys

from brain import policy as pol
from brain import quellen
from brain.vault import BrainError


def _out(data: object) -> int:
    if isinstance(data, str):
        print(data)
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def _c(name: str):
    return quellen.client(name, pol.load())


def _devops_profile() -> list[str]:
    policy = pol.load()
    policy.require("quelle_azdevops")
    return list(policy.azdevops.personen)


def _devops_abteilungen() -> list[str]:
    policy = pol.load()
    policy.require("quelle_azdevops_abteilungen")
    return list(policy.azdevops.abteilungen)


def _dashboard(args: argparse.Namespace) -> int:
    from brain.devops_dashboard import serve

    serve(args.port)
    return 0


def _devops_attachments(item_id: int) -> list[dict]:
    """Nur Namen und Größen der Anhänge; nichts wird heruntergeladen oder gespeichert."""
    rows = _c("azdevops").attachments(item_id)
    return [{"name": r["name"], "groesse": r["groesse"]} for r in rows]


def _devops_export(args: argparse.Namespace) -> int:
    from brain import devops_export
    from brain.devops_dashboard import DASHBOARD_DEPARTMENT

    keys = {key for key, _, _ in devops_export.SECTIONS}
    inputs: dict[str, str] = {}
    for entry in args.eingabe or []:
        key, sep, text = entry.partition("=")
        if not sep or key not in keys:
            raise BrainError(f"--eingabe: KEY=TEXT mit KEY in {', '.join(sorted(keys))}", 2)
        inputs[key] = text
    policy = pol.load()
    path, files = devops_export.run_export(
        quellen.client("azdevops", policy),
        policy,
        args.id,
        DASHBOARD_DEPARTMENT,
        inputs,
        args.mit_anhaengen,
    )
    report = [{"name": f.name, "status": f.status, "detail": f.detail} for f in files or []]
    return _out({"export": path, "anhaenge": report if files is not None else "nicht geladen"})


def _devops_ablage(args: argparse.Namespace) -> int:
    from brain import devops_export, vault

    return _out(devops_export.list_exports(vault.vault_root(), pol.load()))


def _devops_export_lesen(args: argparse.Namespace) -> int:
    from brain import devops_export, vault

    return _out(devops_export.read_export(vault.vault_root(), pol.load(), args.pfad))


def _devops_aktualisieren(args: argparse.Namespace) -> int:
    from brain import devops_export, vault

    if not args.apply:
        raise BrainError("Keine Änderung ohne --apply und vorherige Bestätigung.", 2)
    if sys.stdin.isatty():
        raise BrainError("Vollständigen Markdown-Inhalt über stdin übergeben.", 2)
    path = devops_export.update_export(
        vault.vault_root(), pol.load(), args.pfad, sys.stdin.read(), args.sha256, confirmed=True
    )
    return _out({"pfad": path, "gespeichert": True})


def add_parsers(sub) -> None:
    # gitlab
    p = sub.add_parser("gitlab", help="GitLab lesen: Projekte, Issues, MRs, Dateien, Suche")
    g = p.add_subparsers(dest="gitlab_command", required=True)
    p = g.add_parser("ich", help="Verbindung testen: wem gehört der Token")
    p.set_defaults(func=lambda a: _out(_c("gitlab").ich()))
    p = g.add_parser("projekte")
    p.add_argument("suche", nargs="?", default="")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=lambda a: _out(_c("gitlab").projekte(a.suche, a.limit)))
    p = g.add_parser("projekt", help="Projekt-ID oder -Pfad auflösen")
    p.add_argument("projekt")
    p.set_defaults(func=lambda a: _out(_c("gitlab").projekt(a.projekt)))
    p = g.add_parser("issues")
    p.add_argument("projekt", help="gruppe/projekt oder ID")
    p.add_argument("--status", default="opened", choices=("opened", "closed", "all"))
    p.add_argument("--suche", default="")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=lambda a: _out(_c("gitlab").issues(a.projekt, a.status, a.suche, a.limit)))
    p = g.add_parser("issue")
    p.add_argument("projekt")
    p.add_argument("iid", type=int)
    p.set_defaults(func=lambda a: _out(_c("gitlab").issue(a.projekt, a.iid)))
    p = g.add_parser("mr")
    p.add_argument("projekt")
    p.add_argument("--status", default="opened", choices=("opened", "merged", "closed", "all"))
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=lambda a: _out(_c("gitlab").mrs(a.projekt, a.status, a.limit)))
    p = g.add_parser("datei")
    p.add_argument("projekt")
    p.add_argument("pfad")
    p.add_argument("--ref", default="")
    p.set_defaults(func=lambda a: _out(_c("gitlab").datei(a.projekt, a.pfad, a.ref)))
    p = g.add_parser("suche", help="Code-Suche")
    p.add_argument("begriff")
    p.add_argument("--projekt", default="")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=lambda a: _out(_c("gitlab").suche(a.begriff, a.projekt, a.limit)))
    p = g.add_parser("commits")
    p.add_argument("projekt")
    p.add_argument("--ref", default="")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=lambda a: _out(_c("gitlab").commits(a.projekt, a.ref, a.limit)))

    # devops
    p = sub.add_parser("devops", help="Azure DevOps lesen: eigene Work Items")
    d = p.add_subparsers(dest="devops_command", required=True)
    p = d.add_parser("ich", help="Verbindung testen: wem gehört der Token")
    p.set_defaults(func=lambda a: _out(_c("azdevops").ich()))
    p = d.add_parser("meine", help="mir zugewiesene Work Items, neueste zuerst")
    p.add_argument("--alle", action="store_true", help="auch geschlossene")
    p.add_argument("--typ", action="append", help="z. B. Bug, Task, Feature (mehrfach möglich)")
    p.add_argument("--status", action="append", help="z. B. Active, Resolved (mehrfach möglich)")
    p.add_argument("--person", default="", help="freigegebenes Profil einer anderen Person")
    p.add_argument("--limit", type=int, default=3, help="maximale Trefferzahl (höchstens 100)")
    p.set_defaults(func=lambda a: _out(
        _c("azdevops").meine(not a.alle, a.typ, a.limit, a.person, a.status)))  # fmt: skip
    d.add_parser("profile", help="lokal freigegebene AssignedTo-Profile anzeigen").set_defaults(
        func=lambda a: _out(_devops_profile())
    )
    d.add_parser(
        "abteilungen", help="freigegebene vollständige Abteilungsklammerwerte"
    ).set_defaults(func=lambda a: _out(_devops_abteilungen()))
    p = d.add_parser("dashboard", help="lokales Work-Item-Dashboard starten")
    p.add_argument("--port", type=int, default=8765, help="lokaler TCP-Port (Standard: 8765)")
    p.set_defaults(func=_dashboard)
    p = d.add_parser("personen", help="Personen aus Projekt-Teams suchen (begrenzt)")
    p.add_argument("suche", nargs="?", default="", help="Teil des Namens oder der Org-Einheit")
    p.add_argument("--limit", type=int, default=20, help="maximale Trefferzahl (höchstens 50)")
    p.set_defaults(func=lambda a: _out(_c("azdevops").personen_suchen(a.suche, a.limit)))
    p = d.add_parser("item", help="ein Work Item mit Verlauf")
    p.add_argument("id", type=int)
    p.add_argument("--verlauf", type=int, default=15)
    p.set_defaults(func=lambda a: _out(_c("azdevops").item(a.id, a.verlauf)))
    p = d.add_parser("additional-info", help="befüllte Additional-Info-Felder eines Work Items")
    p.add_argument("id", type=int)
    p.set_defaults(func=lambda a: _out(_c("azdevops").additional_info(a.id)))

    p = d.add_parser("attachments", help="Anhänge eines Work Items auflisten (ohne Download)")
    p.add_argument("id", type=int)
    p.set_defaults(func=lambda a: _out(_devops_attachments(a.id)))
    p = d.add_parser(
        "export",
        help="Work Item nach template.md in den freigegebenen Vault-Ordner exportieren (nur neu)",
    )
    p.add_argument("id", type=int)
    p.add_argument("--mit-anhaengen", action="store_true", help="Anhänge laden und ablegen")
    p.add_argument("--eingabe", action="append", metavar="KEY=TEXT", help="Abschnitt vorbelegen")
    p.set_defaults(func=_devops_export)
    d.add_parser(
        "ablage", help="lokal exportierte Work Items im Vault auflisten (nur lesen)"
    ).set_defaults(func=_devops_ablage)
    p = d.add_parser("export-lesen", help="Export mit SHA-256 für Änderungsvorschau lesen")
    p.add_argument("pfad", help="Vault-relativer Exportpfad")
    p.set_defaults(func=_devops_export_lesen)
    p = d.add_parser("aktualisieren", help="Freigegebenen Export nach Bestätigung aktualisieren")
    p.add_argument("pfad", help="Vault-relativer Exportpfad")
    p.add_argument("--sha256", required=True, help="SHA-256 aus export-lesen")
    p.add_argument("--apply", action="store_true", help="nach ausdrücklicher Bestätigung speichern")
    p.set_defaults(func=_devops_aktualisieren)

    # fluid topics
    p = sub.add_parser("ft", help="Fluid Topics lesen: Doku suchen und Topics lesen")
    f = p.add_subparsers(dest="ft_command", required=True)
    p = f.add_parser("suche")
    p.add_argument("begriff")
    p.add_argument("--sprache", default="", help="z. B. de-DE, en-US")
    p.add_argument("--limit", type=int, default=10)
    p.set_defaults(func=lambda a: _out(_c("fluidtopics").suche(a.begriff, a.sprache, a.limit)))
    p = f.add_parser("inhalt")
    p.add_argument("map_id")
    p.add_argument("content_id")
    p.set_defaults(func=lambda a: _out(_c("fluidtopics").inhalt(a.map_id, a.content_id)))
    p = f.add_parser("dokumente")
    p.add_argument("--limit", type=int, default=50)
    p.set_defaults(func=lambda a: _out(_c("fluidtopics").dokumente(a.limit)))


def add_policy_flags(p: argparse.ArgumentParser) -> None:
    """Flags für `brain policy init` (Quellen freigeben und konfigurieren)."""
    p.add_argument("--quelle-an", action="append", default=[], choices=tuple(pol.QUELLEN),
                   help="Quelle freigeben (mehrfach möglich)")  # fmt: skip
    p.add_argument("--quelle-aus", action="append", default=[], choices=tuple(pol.QUELLEN))
    p.add_argument("--gitlab-url")
    p.add_argument("--gitlab-gruppen", help="kommagetrennt")
    p.add_argument("--devops-url")
    p.add_argument("--devops-collection")
    p.add_argument("--devops-projekt")
    p.add_argument("--devops-api-version")
    profiles = p.add_mutually_exclusive_group()
    profiles.add_argument(
        "--devops-person",
        action="append",
        help="freigegebenes AssignedTo-Profil (wiederholbar, ersetzt die Liste)",
    )
    profiles.add_argument(
        "--add-devops-person",
        action="append",
        help="AssignedTo-Profil zur bestehenden Liste hinzufügen (wiederholbar)",
    )
    profiles.add_argument(
        "--clear-devops-personen",
        action="store_true",
        help="alle lokal freigegebenen Azure-DevOps-Profile entfernen",
    )
    departments = p.add_mutually_exclusive_group()
    departments.add_argument(
        "--devops-abteilung",
        action="append",
        help="vollständiger letzter Klammerwert ohne Klammern (wiederholbar, ersetzt Liste)",
    )
    departments.add_argument(
        "--add-devops-abteilung",
        action="append",
        help="Abteilung zur expliziten Freigabeliste hinzufügen (wiederholbar)",
    )
    departments.add_argument("--clear-devops-abteilungen", action="store_true")
    p.add_argument("--ft-url")
    p.add_argument("--ft-sprache")


def apply_policy_flags(data: dict, args: argparse.Namespace) -> None:
    def csv(v: str) -> list[str]:
        return [x.strip() for x in v.split(",") if x.strip()]

    fields = {
        ("gitlab", "url"): args.gitlab_url,
        ("gitlab", "gruppen"): csv(args.gitlab_gruppen)
        if args.gitlab_gruppen is not None
        else None,
        ("azdevops", "url"): args.devops_url,
        ("azdevops", "collection"): args.devops_collection,
        ("azdevops", "projekt"): args.devops_projekt,
        ("azdevops", "api_version"): args.devops_api_version,
        ("azdevops", "personen"): args.devops_person,
        ("azdevops", "abteilungen"): args.devops_abteilung,
        ("fluidtopics", "url"): args.ft_url,
        ("fluidtopics", "sprache"): args.ft_sprache,
    }
    for (section, key), value in fields.items():
        if value is not None:
            data[section][key] = value.rstrip("/") if key == "url" else value
    if args.add_devops_person:
        existing = list(data["azdevops"].get("personen", []))
        seen = {p.strip().casefold() for p in existing}
        for name in args.add_devops_person:
            clean = name.strip()
            if clean and clean.casefold() not in seen:
                existing.append(clean)
                seen.add(clean.casefold())
        data["azdevops"]["personen"] = existing
    if args.clear_devops_personen:
        data["azdevops"]["personen"] = []
    if args.add_devops_abteilung:
        existing = list(data["azdevops"].get("abteilungen", []))
        seen = {pol.normalize_department(value) for value in existing}
        for value in args.add_devops_abteilung:
            if pol.normalize_department(value) not in seen:
                existing.append(value)
                seen.add(pol.normalize_department(value))
        data["azdevops"]["abteilungen"] = existing
    if args.clear_devops_abteilungen:
        data["azdevops"]["abteilungen"] = []
    for name in args.quelle_an:
        data[name]["aktiv"] = True
    for name in args.quelle_aus:
        data[name]["aktiv"] = False
