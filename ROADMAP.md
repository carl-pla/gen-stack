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

## Als Nächstes

- [ ] App-Registrierung beantragen, echten Login und Abruf testen
- [ ] Kalender (`Calendars.Read`): Termine als Gesprächsnotiz-Gerüst mit Teilnehmenden
- [ ] OneDrive/SharePoint (`Files.Read`): Dokumente suchen, Link + Zusammenfassung in die Inbox
- [ ] `brain doctor`: Installation, Policy, Rechte, Login und Vault-Checks in einem Befehl prüfen
- [ ] Push-Mirror nach GitHub einrichten (`docs/spiegelung.md`)

## Später

- [ ] Schreiben per Merge Request: Agents schreiben auf Branches, CI prüft Frontmatter und Links
- [ ] Geplante Läufe: Inbox täglich vorsortieren, ein gesammelter Vorschlag
- [ ] Senden in M365 (Mail-Entwurf statt Senden, immer mit Rückfrage), nur wenn wirklich gebraucht
- [ ] Gemeinsame Wissensbasis für Teams: Freigabe per Merge Request, Rechte pro Agent

## Schleifen

| Schleife | Auslöser | Ergebnis |
|---|---|---|
| Verifikation | jede Aufgabe | Ziel + Test/Check, iterieren bis grün |
| Reaktiv | Fehler bemerkt | Regel → Skript/Test/Lint/Policy |
| Reflexion | Sitzungsende | `/gen-stack:reflect` schlägt Verbesserungen vor |

Eskalationsleiter: Satz in AGENTS.md → Skript → Test/Lint → Typ/API/Policy, die den Fehler unmöglich macht.
