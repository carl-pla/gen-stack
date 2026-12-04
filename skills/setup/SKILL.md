---
name: setup
description: Richtet gen-stack für dich ein oder ändert die Guardrails. Installiert die brain-CLI, legt deinen eigenen 2brain-Vault (Obsidian, PARA) an oder bindet einen bestehenden an, fragt ab, was der Agent lesen und schreiben darf, bindet optional Outlook/Teams an und richtet MCP für Copilot sowie die Rechte für Claude Code ein. Verwenden bei /gen-stack:setup, "gen-stack einrichten", "2brain anlegen", "Rechte ändern", "Guardrails anpassen".
disable-model-invocation: true
argument-hint: "[rechte | quellen | m365]"
---
<!-- generiert aus src/brain/skills/setup/SKILL.md: dort bearbeiten, nicht hier -->

# gen-stack Setup

Modus = der Text nach dem Befehl: leer = Ersteinrichtung, `rechte` = nur Guardrails ändern, `quellen` = nur
Wissensquellen anbinden, `m365` = nur Outlook/Teams anbinden.

So arbeitest du:
- Deutsch, freundlich, knapp. Kündige jeden Schritt kurz an (`Schritt 2/7: Vault`). Erkläre bei jeder Rechte-Frage
  in einem Satz, was sie bedeutet.
- **Fragen:** mit dem Frage-Werkzeug des Clients (Claude Code: AskUserQuestion). Gibt es keins: als nummerierte
  Liste im Chat mit Empfehlung, dann auf die Antwort warten. Höchstens 4 Fragen auf einmal.
- **Befehle** im Terminal ausführen und die Ausgabe prüfen. Nichts raten: Schlägt etwas fehl, Fehlermeldung zeigen
  und den nächsten sinnvollen Schritt vorschlagen.
- **Geheimnisse** (Tokens, Passwörter) nie im Chat erfragen, nie anzeigen, nie in Dateien schreiben.
- Das gen-stack-Verzeichnis ist das Plugin-Root (zwei Ebenen über dem Ordner dieser SKILL.md).

## 1. CLI prüfen und installieren
`brain --version`. Fehlt der Befehl:
- `uv --version`. Ohne uv: Installationsbefehl nennen und warten, bis der User fertig ist
  (Windows: `winget install astral-sh.uv`, macOS/Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`).
  Danach muss ein neues Terminal geöffnet werden.
- Im gen-stack-Verzeichnis: `uv tool install --force ".[m365,mcp,quellen]"`, dann erneut `brain --version`.
  Meldet uv, dass das Tool-Verzeichnis nicht im PATH ist: `uv tool update-shell` ausführen, neues Terminal.

Bei `rechte`: `brain policy show` zeigen, dann direkt zu Schritt 3 und nur ändern, was der User ändern will
(`brain policy init --edit …`). Bei `m365`: direkt zu Schritt 6. Bei `quellen`: direkt zu Schritt 5.

## 2. Vault
Zeige auf Wunsch die grafische Übersicht unter `das Plugin-Root (zwei Ebenen über dem Ordner dieser SKILL.md)/docs/uebersicht.html`. Erkläre die Standardstruktur
`00_Inbox`, `01_Projekte`, `02_Bereiche`, `03_Wissen`, `04_Archiv`, `05_Journal`, `99_Meta`.
Frage: **Neuen Vault anlegen** (empfohlen, z. B. `~/2brain`) oder **bestehenden Obsidian-Ordner nutzen**? Dazu Pfad
und Vorname. Für ein bestehendes Verzeichnis vor jeder Anpassung fragen:
1. **Bestehende Struktur beibehalten** (Standard): keine Vorlagen und keine Ordner ungefragt ergänzen.
   Weise darauf hin, dass gen-stack feste Standardpfade wie `00_Inbox` benötigt; ein abweichendes Schema wird
   nicht automatisch unterstützt. Fehlen benötigte Pfade, eine Ergänzung oder einen separaten neuen Vault anbieten.
2. **Fehlende Standarddateien ergänzen**: `brain setup vault "<pfad>" --name "<Vorname>" --dry-run` ausführen.
   Die Liste der geplanten und übersprungenen Dateien zeigen und vor dem tatsächlichen Anlegen ausdrücklich
   bestätigen lassen. Erst danach `brain setup vault "<pfad>" --name "<Vorname>"` ausführen.
   Bestehende Dateien werden nicht überschrieben; die vorhandene Struktur wird nicht umbenannt oder verschoben.

Auch bei einem neuen Vault den Pfad und das Anlegen der Standardstruktur bestätigen lassen, dann
`brain setup vault "<pfad>" --name "<Vorname>"` ausführen. Eine Vorschau ist ebenso mit `--dry-run` möglich.
Individuelle Umbenennung oder Anpassung fester CLI-Pfade nicht als unterstützt darstellen.

## 3. Guardrails
1. **Schreibmodus** (Empfehlung `inbox`):
   - `aus`: Der Agent liest nur.
   - `inbox` (empfohlen): Er darf nur neue Rohnotizen in `00_Inbox/` anlegen.
   - `einsortieren`: Er darf zusätzlich Inbox-Notizen verschieben und Frontmatter ergänzen.
   - `voll`: Er darf zusätzlich bestehende Notizen bearbeiten. Löschen geht nie.
2. **Rückfrage** vor Einsortieren und Bearbeiten (Empfehlung: ja).
3. **Gesperrte Ordner** (Mehrfachauswahl, eigene möglich): z. B. `02_Bereiche/Privat`, `05_Journal`,
   `02_Bereiche/Netzwerk/Personen`. `Passwörter/` ist immer gesperrt.
4. **Websuche** erlauben (Empfehlung: nein).

Dann:
```
brain policy init --vault "<pfad>" --modus <m> --rueckfrage|--no-rueckfrage --gesperrt "<a,b>" --web|--no-web
```
Gibt es schon eine Policy: `--edit` statt neu (nur Angegebenes ändern).

## 4. Personalisieren und anwenden
- Frage vor Personalisierung und Ergänzungen im Vault ausdrücklich nach Zustimmung; bei Ablehnung überspringen.
  Frag nach 2–4 Stichpunkten zur Person (Rolle, Team, Themen) und nach Lebensbereichen oder Projekten.
  Trage sie in `<vault>/AGENTS.md` unter `## Über mich` und `## Eigene Zuordnungen` ein. Für jeden genannten Bereich
  `02_Bereiche/<Bereich>/` und `99_Meta/MOCs/MOC <Bereich>.md` anlegen und in `MOC Bereiche` und `Home.md`
  verlinken. Danach im Vault `python scripts/vault_checks.py --all`: Es muss ✓ melden.
- Vor `brain policy apply` erklären und bestätigen lassen, dass dabei Dateien im Vault angelegt oder verwaltete
  Abschnitte aktualisiert werden. Ohne Zustimmung nicht ausführen und fehlende Einrichtung offen benennen.
  `brain policy apply`: Schreibt die Rechte für Claude Code (`<vault>/.claude/settings.local.json`), den
  MCP-Server für Copilot (`<vault>/.vscode/mcp.json`) und den Rechte-Block in die Instruktionen.
  Nur auf Wunsch `--global` (führt `~/.claude/settings.json` zusammen, mit Backup, fremde Regeln bleiben).

## 5. Wissensquellen (optional)
Frage (Mehrfachauswahl), welche Quellen der Agent **lesen** darf. Jede Quelle ist nur lesend, schreiben geht nie:
- **GitLab:** Projekte, Issues, Merge Requests, Dateien, Code-Suche. Braucht URL (z. B. `https://code.siemens.com`)
  und optional Gruppen für die Suche über mehrere Projekte.
- **Azure DevOps / TFS:** Work Items des angemeldeten PAT-Kontos. Braucht URL (bei TFS inkl. `/tfs`),
  Collection und Projekt. Für fremde Work Items frage nach jedem gewünschten Profilnamen einzeln und konfiguriere
  diese als lokale Allowlist. Über `brain devops personen "<suche>"` kann eine begrenzte Auswahl aus den
  Projekt-Teams angezeigt werden (bei fehlender Berechtigung manuelle Eingabe des exakten `AssignedTo`-Namens).
  Ein Profil ist nur ein `AssignedTo`-Filter, keine Anmeldung oder Rechteübernahme für diese Person; der
  PAT-Besitzer muss selbst Zugriff haben.
  Bei Azure DevOps Server/TFS ist Entra-OAuth laut Microsoft nicht verfügbar; die Entra-App für M365 ersetzt das
  PAT nicht. PAT-Rechte so klein wie möglich halten (Work Items: Read).
- **Fluid Topics:** Produktdokumentation durchsuchen und lesen. Braucht die Portal-URL, optional Sprache (`de-DE`).

Für die gewählten Quellen URL und Einstellungen erfragen, dann in einem Befehl:
```
brain policy init --edit --quelle-an gitlab --gitlab-url "<url>" --gitlab-gruppen "<gruppe>" --quelle-an azdevops --devops-url "<url>" --devops-collection "<c>" --devops-projekt "<p>" --add-devops-person "<Anzeigename>" --quelle-an fluidtopics --ft-url "<url>" --ft-sprache de-DE
```
`--add-devops-person` ist wiederholbar und ergänzt bestehende Profile; `--devops-person` ersetzt die gesamte Liste;
`--clear-devops-personen` entfernt alle Profile. Namen mit Komma als einzelnes Argument in Anführungszeichen übergeben.
Ohne freigegebene Person funktionieren nur eigene Items (`@Me`).
Vor einer Abfrage fremder Items die Person, den Filter (z. B. Typ/Status) und das Limit nennen und bestätigen lassen.
GitLab-Gruppenfilter analog nur auf die angefragten Gruppen setzen.
Für den gezielten Import ins 2brain steht danach `/gen-stack:quellen-import` bereit, für Präsentationen `/gen-stack:slidev`.
**Tokens** (nie im Chat): Erkläre, welchen Token der User anlegen soll, und dass er ihn **selbst** in einem eigenen
Terminal eingibt. Die Eingabe bleibt unsichtbar und landet im Schlüsselbund des Betriebssystems:
- GitLab: Personal Access Token mit nur `read_api` (Einstellungen → Access Tokens), dann `brain secret set gitlab`.
- Azure DevOps Server/TFS: PAT mit „Work Items: Read“ (Profil → Security → Personal access tokens), dann
  `brain secret set azdevops`.
- Fluid Topics: nur wenn das Portal einen API-Key verlangt, dann `brain secret set fluidtopics`.

Warte, bis der User fertig ist, und prüfe mit `brain secret status gitlab azdevops` (zeigt nie den Wert). Dann
vor `brain policy apply` die Änderungen im Vault erklären und bestätigen lassen, damit Copilot (MCP) und
Claude Code die neuen Werkzeuge kennen. Bei Ablehnung nicht ausführen und die Einschränkung nennen.

## 6. Outlook und Teams (optional)
Frage: **Mail**, **Teams**, beides oder nichts? Gibt es schon eine App-Registrierung (Tenant-ID, Client-ID)?
- Nein: `docs/m365-app-registrierung.md` aus dem gen-stack-Verzeichnis zeigen (Text für den IT-Antrag), M365 bleibt
  aus. Alles andere funktioniert ohne.
- Ja: `brain policy init --edit --m365 --tenant-id <t> --client-id <c> --mail lesen|aus --teams lesen|aus`, dann
  `brain policy apply` nur nach Bestätigung der Änderungen im Vault. Den Login führt der User **selbst** in einem eigenen Terminal aus: `brain m365 login`
  (Device-Code im Browser). Danach `brain m365 whoami` als Test.

## 7. Prüfen und Abschluss
- `brain doctor` ausführen (testet auch die Verbindung zu jeder freigegebenen Quelle). Jedes ✗ mit dem angezeigten
  Hinweis beheben oder dem User erklären.
- Kurz sagen, wie es weitergeht:
  - **Copilot (VS Code):** den Vault-Ordner öffnen (`code "<pfad>"`), unter „MCP-Server“ `brain` starten bzw.
    vertrauen. Im Chat (Agent-Modus) stehen dann die Prompts `/fragen`, `/inbox-einsortieren`, `/m365-abholen`.
  - **Claude Code:** im Vault-Ordner neu starten, erst dann greifen die Rechte.
- Zum Schluss /gen-stack:intro anbieten: eine kurze Tour durch das eigene 2brain.
- Rechte später ändern: /gen-stack:setup rechte, oder `policy.toml` von Hand bearbeiten und `brain policy apply`.
