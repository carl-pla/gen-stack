---
name: setup
description: Richtet gen-stack ein oder ändert die Guardrails. Installiert die brain-CLI, legt einen 2brain-Vault (Obsidian, PARA) an oder bindet einen bestehenden an, fragt ab, worauf der Agent zugreifen und was er schreiben darf, bindet optional Outlook/Teams an und erzeugt die Rechte für Claude Code und Copilot. Verwenden bei /gen-stack:setup, "gen-stack einrichten", "2brain anlegen", "Rechte ändern", "Guardrails anpassen".
disable-model-invocation: true
argument-hint: "[rechte | m365]"
---

# gen-stack Setup

Modus: $ARGUMENTS (leer = Ersteinrichtung, `rechte` = nur Guardrails ändern, `m365` = nur Outlook/Teams anbinden)

Deutsch, freundlich, knapp. Erkläre bei jeder Rechte-Frage in einem Satz, was sie bedeutet.
Das Plugin-Root liegt zwei Ebenen über dem Verzeichnis dieser SKILL.md.

## 0. CLI prüfen
`brain --version`. Fehlt sie (`command not found`):
- `uv --version` prüfen. Ohne uv: Installationsweg nennen (`winget install astral-sh.uv` bzw.
  `curl -LsSf https://astral.sh/uv/install.sh | sh`) und warten.
- `uv tool install --force "<plugin-root>[m365,mcp]"` ausführen, danach erneut `brain --version`.

Bei `rechte`: aktuelle Rechte mit `brain policy show` zeigen, dann direkt zu Schritt 2 (nur ändern, was der User
ändern will, mit `brain policy init --edit …`). Bei `m365`: direkt zu Schritt 4.

## 1. Vault
Frage (AskUserQuestion): **Neuen Vault anlegen** oder **bestehenden Ordner nutzen**? Dazu Pfad und Vorname.
- Neu: `brain setup vault "<pfad>" --name "<Vorname>"` (überschreibt nie etwas).
- Bestehend: nichts kopieren. Hat der Vault kein `AGENTS.md`, anbieten, nur die fehlenden Vorlagen zu ergänzen
  (`brain setup vault "<pfad>"` legt nur Fehlendes an und listet Übersprungenes).

## 2. Guardrails abfragen (AskUserQuestion, max. 4 Fragen pro Runde)
1. **Schreibmodus** (Empfehlung `inbox`):
   - `aus`: Agent liest nur.
   - `inbox` (empfohlen): darf nur neue Rohnotizen in `00_Inbox/` anlegen.
   - `einsortieren`: darf zusätzlich Inbox-Notizen verschieben und Frontmatter ergänzen (`brain move/set`).
   - `voll`: darf zusätzlich bestehende Notizen bearbeiten. Löschen geht nie.
2. **Rückfrage** vor Einsortieren/Bearbeiten (Empfehlung: ja).
3. **Gesperrte Ordner** (multiSelect + "Other" für eigene): z. B. `02_Bereiche/Privat`, `05_Journal`,
   `02_Bereiche/Netzwerk/Personen`. `Passwörter/` ist immer gesperrt.
4. **Websuche** erlauben (Empfehlung: nein; in Firmenumgebungen oft ohnehin per Policy gesperrt).

## 3. Policy schreiben und anwenden
```
brain policy init --vault "<pfad>" --modus <m> --rueckfrage|--no-rueckfrage --gesperrt "<a,b>" --web|--no-web
```
Existiert schon eine Policy: mit `--edit` statt neu (nur Angegebenes ändern). Dann:
- Personalisieren (vor `apply`, solange Dateizugriff erlaubt ist): in `<vault>/AGENTS.md` unter `## Über mich`
  2–4 Stichpunkte aus dem, was der User erzählt hat; unter `## Eigene Zuordnungen` eine Zeile je Lebensbereich/Projekt.
  Für genannte Bereiche `02_Bereiche/<Bereich>/` + `99_Meta/MOCs/MOC <Bereich>.md` anlegen und in `MOC Bereiche`
  und `Home.md` verlinken. `python scripts/vault_checks.py --all` im Vault muss ✓ melden.
- `brain policy apply` (fragt der User nach globalen Rechten: `--global`, vorher erklären, dass dann
  `~/.claude/settings.json` zusammengeführt wird, mit Backup, fremde Regeln bleiben).

## 4. Outlook/Teams (optional)
Fragen: **Mail**, **Teams**, beides oder nichts. Gibt es schon eine App-Registrierung (tenant_id, client_id)?
- Nein: `docs/m365-app-registrierung.md` aus dem Plugin-Root zeigen (Text für den IT-Antrag) und M365 aus lassen.
- Ja: `brain policy init --edit --m365 --tenant-id <t> --client-id <c> --mail lesen|aus --teams lesen|aus`,
  `brain policy apply`, dann den User `! brain m365 login` selbst ausführen lassen (Device-Code im Browser),
  danach `brain m365 whoami` als Test.

## 5. Abschluss (kurz)
- `brain policy show` ausgeben.
- Claude Code **im Vault-Ordner neu starten**, erst dann greifen die Rechte.
- VS Code/Copilot: Vault-Ordner öffnen, MCP-Server `brain` in `.vscode/mcp.json` starten; Prompt-Dateien
  `/fragen`, `/inbox-einsortieren`, `/m365-abholen`.
- Rechte später ändern: `/gen-stack:setup rechte` oder `policy.toml` von Hand bearbeiten und `brain policy apply`.
