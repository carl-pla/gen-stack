# Roadmap

> Erst Wissen anbinden, dann Werkzeuge, dann Produkte.

## Erledigt (0.4)

- [x] `brain`-CLI: search, read, related, inbox add, move, set
- [x] Policy mit Schreibmodi, gesperrten Ordnern, Web und M365; Durchsetzung im Code
- [x] Rechte-Generator für Claude Code (allow/ask/deny, Sandbox) und Copilot (MCP, Instruktionen)
- [x] Setup/Onboarding als Skill und als CLI (`brain setup vault`, `brain policy init/apply`)
- [x] Outlook-Mail und Teams lesen, als Rohnotizen in die Inbox (ohne Dubletten)
- [x] MCP-Server für Copilot in VS Code

## Erledigt (0.5): Projekt-Baseline, Stufe 1a

- [x] Wissensbasis: `docs/wissen/` (Rohquelle) und 14 ADRs in `docs/adr/`
- [x] Rollen tool-neutral (`src/brain/roles/` → `.agents/roles/` → Claude Code und Copilot), `brain roles apply|list`
- [x] `brain project init|adopt|doctor` mit Projekt-Vorlage (Verfassung, Gate, Git-Hook, Rechte, STATE.md, Feature Maps, DESIGN.md)
- [x] Gate mit Versuchszähler (Eskalation nach 3) und Beweis-Pflicht vor `git merge`
- [x] Skills: projekt, loop, how, why, verify, design, invarianten-review, architektur
- [x] Plugin-Agents: distiller, recherche, vault-pfleger
- [x] Evals (5 Fälle) und GitLab-CI (pytest, ruff, `claude plugin validate`, Evals manuell)

## Stufe 1b: Zustand und Gates (nach dem Praxistest von 1a)

- [ ] SQLite über `brain`: `brain task add|get|complete`, `brain evidence add --repro|--verify`, `brain artifact put|query` (Handle-Pattern)
- [ ] Feature Maps abfragbar (`brain feature map <feature>`), Merge-Gate liest Evidence aus SQLite
- [ ] Eval-Baseline `evals/baseline.json` einchecken, Fälle aus echten Aufgaben auf 10–15 ausbauen

## Stufe 2: Skalierung (erst wenn Stufe 1 zuverlässig grün liefert, ADR 08)

- [ ] Worktree-Lifecycle: `.worktreeinclude`, Port- und Test-DB-Offset, Aufräumen nach `--no-ff`-Merge
- [ ] Parallel höchstens 3 Agents, Merges seriell
- [ ] OpenTelemetry aus Claude Code auswerten (Kosten, Tokens, Dauer je Rolle)

## Stufe 3: Research-Loop

- [ ] Geplante GitLab-Pipeline: `research/fetch.py` (arXiv, deterministisch) → Distiller (Haiku) filtert gegen die ADRs → Hypothese → Variante gegen `evals/baseline.json` → Merge Request mit Report. Nie automatisch mergen.
- [ ] Vorher klären: erlaubter LLM-API-Zugang in der CI, Freigabe für den GitHub-Spiegel

## Als Nächstes (2brain)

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
