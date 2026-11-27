# AGENTS.md – 2brain von {{NAME}}

Persönlicher Obsidian-Vault nach dem **Second-Brain-Ansatz** (PARA + Zettelkasten), angelegt am {{DATUM}} mit `gen-stack`.
Gilt für alle Agents: Claude Code (`CLAUDE.md` importiert diese Datei) und GitHub Copilot in VS Code.

Sprache der Notizen und Antworten: Deutsch (Englisch erlaubt).

## Über mich
<!-- Vom Setup ausgefüllt, jederzeit ergänzbar: Rolle, Team, aktuelle Schwerpunkte -->

## Eigene Zuordnungen
<!-- Vom Setup ausgefüllt: welche Themen wohin gehören. Wird beim Einsortieren zuerst gelesen. -->
| Inhalt | Ziel |
|---|---|

---

## Zugriff auf den Vault

- **Nur über die `brain`-CLI** (oder den MCP-Server `brain` in VS Code). Nicht mit Datei-Tools durchsuchen oder ändern,
  außer der Schreibmodus ist `voll`.
- Erst suchen, dann lesen: `brain search "<begriff>" --limit 10` → `brain read "<Notiz>"` → `brain related "<Notiz>"`.
- Neue Infos: `brain inbox add --title "<Titel>" "<Text>"`. Einsortieren: `brain set` / `brain move` erst als Trockenlauf
  zeigen, `--apply` nur nach OK.
- Outlook/Teams: `brain m365 mail …` / `brain m365 teams …` (nur lesen); `… pull` legt Rohnotizen in `00_Inbox/`.
- Was erlaubt ist, steht unten unter **Deine Rechte** und in `brain policy show`. Gesperrtes nicht umgehen
  (kein Ausweichen auf andere Tools), sondern dem User sagen, welche Policy-Einstellung fehlt.

## Regeln

- **Nichts löschen.** Duplikate und Altlasten nach `04_Archiv/` verschieben oder fragen.
- **Nicht raten:** Unklare Infos, Kürzel oder Personenbezüge wörtlich unter `## Offene Fragen` notieren.
- **Datenschutz:** Notizen über Personen und interne Infos bleiben im Vault: keine Websuche zu Personen, keine internen
  Namen oder Inhalte in externe Dienste. Mail- und Chat-Inhalte nur gemäß Informationsklassifizierung verarbeiten.
- **Sensible Daten** (Passwörter, Pins, Schlüssel) gehören in einen Passwortmanager. `Passwörter/` ist immer gesperrt.

## Ordnerstruktur (PARA)

```
00_Inbox/          Rohnotizen (auch aus brain m365 … pull). archiv/ = verarbeitete Originale (nur lokal)
01_Projekte/       Vorhaben mit Ziel und Ende · _Ideen/ = Backlog
02_Bereiche/       Dauerhafte Bereiche · Netzwerk/{Personen,Organisationen,Gespräche}/
03_Wissen/         Zeitlose Wissensnotizen (Bücher, Vorträge, Konzepte)
04_Archiv/         Abgeschlossenes / Inaktives
05_Journal/        Tagesnotizen YYYY-MM-DD.md
99_Meta/           MOCs/ · Dashboards/ · System/Learnings · Templates/ · Anhänge/
scripts/           vault_checks.py
```

Einordnung: **Hat es ein Ende?** → Projekt. **Dauerhaft?** → Bereich. **Gilt unabhängig von mir?** → Wissen.
**Nicht mehr aktiv?** → Archiv.

## Notiz-Konventionen

```yaml
---
type: projekt | bereich | wissen | idee | person | organisation | gespraech | buch | paper | vortrag | journal | moc | dashboard
status: idee | aktiv | pausiert | erledigt | archiviert
tags: [ki, business]
created: YYYY-MM-DD
up: "[[MOC Projekte]]"          # Pflicht, außer MOCs und Home
related: ["[[Andere Notiz]]"]
---
```

Personen zusätzlich: `name`, `org`, `rolle`, `themen`, `beziehung` (stark | mittel | schwach | keine),
`kontakt_status` (nicht kontaktiert | angefragt | in Kontakt | keine Antwort), `letzter_kontakt`, `naechster_schritt`,
`kontakt_ueber`, `kennt`. Vorlagen in `99_Meta/Templates/`.

- Jede Notiz hängt per `up:` an genau einem MOC oder Parent. Links in beide Richtungen, Wikilinks über den Dateinamen.
- Dateinamen ohne `& / : " ? ! #`. Datumsformat `YYYY-MM-DD`. To-dos als `- [ ]`.
- Prüfen: `python scripts/vault_checks.py --all` (läuft in Claude Code nach jeder Änderung automatisch).
