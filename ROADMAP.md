# Roadmap

> Erst Wissen anbinden, dann Werkzeuge, dann Produkte.

## Erledigt (0.4)

- [x] `brain`-CLI: search, read, related, inbox add, move, set
- [x] Policy mit Schreibmodi, gesperrten Ordnern, Web und M365; Durchsetzung im Code
- [x] Rechte-Generator für Claude Code (allow/ask/deny, Sandbox) und Copilot (MCP, Instruktionen)
- [x] Setup/Onboarding als Skill und als CLI (`brain setup vault`, `brain policy init/apply`)
- [x] Outlook-Mail und Teams lesen, als Rohnotizen in die Inbox (ohne Dubletten)
- [x] MCP-Server für Copilot in VS Code

## Erledigt (0.6)

- [x] Coding-Teil (Projekt-Baseline, ADRs, Evals) in das eigene Plugin `software-plugin` ausgelagert
- [x] Skills nur per Slash-Befehl (keine Grundlast im Kontext)
- [x] Plugin-Agents `recherche` und `vault-pfleger`, Lizenz Apache-2.0, GitLab-CI

## Erledigt (0.7–0.8)

- [x] Setup ohne Claude Code: `/setup`, `/intro` und `/hilfe` in Copilot direkt im geklonten Repo
- [x] Eine Skill-Quelle für beide Clients (`src/brain/skills/` → `skills/` und `.github/skills/`)
- [x] `brain doctor` (Installation, Policy, Vault, MCP, M365) und `brain secret` (Tokens im Schlüsselbund)

- [x] Wissensquellen (nur lesen) als CLI und MCP: GitLab, Azure DevOps (eigene Work Items über `@Me`),
  Fluid Topics (`clustered-search`), Freigabe je Quelle in der Policy, Live-Test in `brain doctor`

## Als Nächstes

- [ ] Profil `tia-docu`: Team-URLs, Docu-Writer-Agent, Writing Rules, OneNote

- [ ] M365 mit einer echten App-Registrierung end-to-end testen
- [ ] Kalender (`Calendars.Read`): Termine als Gesprächsnotiz-Gerüst mit Teilnehmenden
- [ ] OneDrive/SharePoint (`Files.Read`): Dokumente suchen, Link + Zusammenfassung in die Inbox

## Später

- [ ] Schreiben per Merge Request: Agents schreiben auf Branches, CI prüft Frontmatter und Links
- [x] Geplante Läufe: Rolle `inbox-kurator` hat einen Auto-Lauf (nur Trockenlauf, ein gesammelter Vorschlag); der Zeitplan selbst wird per Routine (`/schedule`) oder `launchd` eingerichtet
- [ ] Senden in M365 (Mail-Entwurf statt Senden, immer mit Rückfrage), nur wenn wirklich gebraucht
- [ ] Gemeinsame Wissensbasis für Teams: Freigabe per Merge Request, Rechte pro Agent

## Schleifen

| Schleife | Auslöser | Ergebnis |
|---|---|---|
| Verifikation | jede Aufgabe | Ziel + Test/Check, iterieren bis grün |
| Reaktiv | Fehler bemerkt | Regel → Skript/Test/Lint/Policy |
| Reflexion | Sitzungsende | `/gen-stack:reflect` schlägt Verbesserungen vor |

Eskalationsleiter: Satz in AGENTS.md → Skript → Test/Lint → Typ/API/Policy, die den Fehler unmöglich macht.
