# gen-stack

Ein persönliches **2brain** (Obsidian-Vault nach PARA) für Agents, mit **einstellbaren Guardrails**.
Claude Code und GitHub Copilot können Notizen lesen, neue Notizen in die Inbox legen und Outlook- sowie Teams-Inhalte
abrufen. Was sie dürfen, legt jede Person im Setup selbst fest. Das Repo ist eine **Vorlage ohne private Daten**:
Jede Person legt damit ihren eigenen Vault an.

> **Software-Projekte:** Das technische Grundgerüst (Verfassung, Rollen, Gate, Beweis-Pflicht, ADRs) ist ein
> eigenes Plugin: `software-plugin` (CLI `agentctl`). Beide Plugins lassen sich nebeneinander installieren und
> überschneiden sich nicht.

**Kontext nur bei Bedarf:** Alle Skills sind nur per Slash-Befehl aufrufbar (`disable-model-invocation: true`).
Sie belasten den Kontext also erst, wenn du sie nutzt (CLI vor MCP).

Das Repo enthält:

- **Python-CLI `brain`** (`src/brain/`): Suchen, Lesen, Inbox, Einsortieren, Setup, Policy, Outlook/Teams, MCP-Server.
- **Claude-Code-Plugin `gen-stack`** (`skills/`, `agents/`, `hooks/`, `.claude-plugin/`) und sein eigener Marketplace.
- **Copilot-Setup** (`.github/`): `/setup`, `/intro` und `/hilfe` direkt im geklonten Repo.
- **Skill-Quellen** (`src/brain/skills/`): eine Quelle für beide Clients, daraus werden `skills/` und
  `.github/skills/` erzeugt.
- **Vault-Vorlage** (`src/brain/templates/vault/`): PARA-Ordner, Vorlagen, MOCs, Dashboard, `AGENTS.md`,
  Copilot-Dateien und `vault_checks.py`.

## Idee

- **Der Vault ist die Wahrheit, der Agent bekommt ihn auf Abruf:** `brain search` → `brain read`, statt alles in
  den Kontext zu laden.
- **CLI vor MCP:** Werkzeuge sind Kommandozeilenbefehle. MCP (`brain mcp`) ist nur eine dünne Hülle für Copilot in VS Code.
- **Guardrails im Code, nicht nur im Prompt:** Eine Policy pro Person (außerhalb des Vaults) wird von der CLI
  durchgesetzt und zusätzlich in Claude-Code-Rechte übersetzt. Siehe [`docs/guardrails.md`](docs/guardrails.md).
- **Wiederholung wird Skript, Fehler wird Test.** Mehr in [`AGENTS.md`](AGENTS.md).

## Schnellstart (Kolleg:innen)

Du brauchst Zugriff auf dieses Repo und **entweder** GitHub Copilot in VS Code **oder** Claude Code.
[uv](https://docs.astral.sh/uv/) installiert das Setup bei Bedarf mit. Obsidian ist optional.

### Mit GitHub Copilot (VS Code)

**Empfohlen: als Plugin installieren, ohne das Repo zu klonen.**

1. Prüfen, dass die Einstellung `chat.plugins.enabled` aktiv ist.
2. Befehlspalette (`Ctrl+Shift+P`) → **Chat: Open Customizations** → **Browse**.
3. Das Plugin über die Repo-URL hinzufügen: `https://code.siemens.com/carl.placek/gen-stack.git`
   und installieren.

Ein Plugin, das du separat in Claude Code installiert hast, steht Copilot **nicht** automatisch zur Verfügung:
Für VS Code musst du es hier einmal extra installieren.

Im Copilot-Chat (Agent-Modus) `/setup` eingeben. Copilot führt dich durch alles:
1. installiert die CLI `brain`,
2. legt deinen Vault an,
3. fragt deine Guardrails ab,
4. richtet den MCP-Server `brain` in `<vault>/.vscode/mcp.json` ein,
5. prüft alles mit `brain doctor`.

Alternativ (z. B. zum Entwickeln) das Repo klonen und den Ordner öffnen: `/setup`, `/intro` und `/hilfe` liegen
auch in `.github/skills/`.

```bash
git clone https://code.siemens.com/carl.placek/gen-stack.git
code gen-stack
```

Danach zeigt `/intro` dein 2brain in fünf Minuten, und `/hilfe` listet alle Befehle. Für die tägliche Arbeit öffnest
du den **Vault-Ordner** in VS Code.

Mit `/update` im gen-stack-Repo bzw. `/gen-stack:update` im Plugin kannst du später die Installation und
ihre Quelle prüfen und ein Update nach Bestätigung durchführen. Plugin, CLI und MCP-Server sind getrennte
Komponenten; ein Plugin-Update oder MCP-Neustart kann einen manuellen Schritt erfordern. Der Skill ändert
weder deinen Vault noch deine persönliche Policy.

Mit `/gen-stack:feedback` im Plugin beziehungsweise `/feedback` im gen-stack-Klon kannst du eine
konkrete Plugin-Verbesserung auf einem separaten Branch umsetzen und als GitLab-Merge-Request
einreichen. Vor der Weitergabe von Sitzungskontext werden die bereinigten Inhalte bestätigt;
private Vault-Daten und Zugangsdaten gehören nicht ins Projekt.

### Mit Claude Code

```text
/plugin marketplace add https://code.siemens.com/carl.placek/gen-stack.git
/plugin install gen-stack@gen-stack
```

Claude Code neu starten, dann:

```text
/gen-stack:setup
```

Das Setup installiert die CLI (`uv tool install`), legt deinen Vault an oder bindet einen bestehenden an, fragt die
Guardrails ab, bindet auf Wunsch Outlook/Teams an und erzeugt die Rechte. Danach Claude Code **im Vault-Ordner** starten.

Von Hand, ohne Agent:

```bash
uv tool install "gen-stack[m365,mcp,quellen] @ git+https://code.siemens.com/carl.placek/gen-stack.git"
brain setup vault ~/2brain --name Alex
brain policy init --vault ~/2brain --modus inbox
brain policy apply
brain doctor           # prüft Vault, Policy, MCP und Zugänge
code ~/2brain          # MCP-Server "brain" in .vscode/mcp.json starten, siehe docs/copilot.md
```

**Wissensquellen** (nur lesen, je einzeln freizugeben): GitLab (`brain gitlab`), Azure DevOps / TFS mit deinen
Work Items (`brain devops`) und Fluid Topics (`brain ft`), dieselben Funktionen auch als MCP-Tools für Copilot.
Bei TFS sind fremde Work Items nur über explizit lokal freigegebene `AssignedTo`-Profile abfragbar:
`brain devops profile` zeigt diese Liste, `brain devops personen` sucht begrenzt in Projekt-Teams. Ein Profil ist
kein Login als diese Person; die API verwendet weiterhin das PAT des angemeldeten Users und dessen Berechtigungen.
Entra-OAuth unterstützt Azure DevOps Server/TFS nicht
(siehe [Microsoft-Dokumentation](https://learn.microsoft.com/en-us/azure/devops/integrate/get-started/authentication/oauth?view=azure-devops)).
Einrichten mit `/setup quellen`, gezielt in `00_Inbox/` importieren mit `/quellen-import` (mit Dublettenprüfung
und `Dashboard Quellen.md` in der Vault-Vorlage). Für Präsentationen außerhalb des Vaults gibt es `/slidev` und
`brain setup slidev <ordner>`. Zugangs-Tokens tippst du selbst ins Terminal: `brain secret set <name>`. Sie landen
im Schlüsselbund des Betriebssystems, nie im Repo, im Vault oder im Chat.
`/quellen-import` begleitet bei Bedarf auch die persönliche Einrichtung jeder gewählten Quelle und fragt vor
Änderungen und Abrufen nach. Ähnliche Profilnamen oder Organisationskürzel belegen keine identischen Konten;
Profile werden nicht automatisch zusammengeführt.

### Lokale DevOps-Arbeitsübersicht

Im lokalen gen-stack-Repository zunächst `uv sync --extra quellen`, dann ausschließlich die
lokale CLI mit `uv run brain ...` verwenden (ein global installiertes `brain` kann älter sein).
Voraussetzung ist die einmalig ausdrücklich eingerichtete DevOps-Quelle und das PAT im
Betriebssystem-Schlüsselbund (`uv run brain secret set azdevops`, selbst im Terminal eingeben).
Die Quellkonfiguration verwendet die bestehenden Flags, beispielsweise:

```powershell
uv run brain policy init --edit --quelle-an azdevops --devops-url "https://server.example/tfs" --devops-collection "<Collection>" --devops-projekt "<Projekt>" --devops-api-version "5.0"
```

Bei Neueinrichtung ohne vorhandene Policy stattdessen `--vault "<Vaultpfad>"` ohne `--edit`
verwenden. Der Vault wird vom Dashboard nicht gelesen. Collection bei Cloud-Instanzen weglassen.
Die Dashboard-Abteilung `DI AUT SP SYS IM 4` muss ausdrücklich freigegeben sein:

```powershell
uv run brain policy init --edit --add-devops-abteilung "DI AUT SP SYS IM 4"
uv run brain devops profile
uv run brain devops abteilungen
uv run brain policy apply
```

`--devops-abteilung` ersetzt die Liste (wiederholbar); `--add-devops-abteilung` ergänzt sie;
`--clear-devops-abteilungen` entfernt die Abteilungsfreigabe. Standard ist eine leere Liste:
Ohne diese neue Freigabe bleibt ausschließlich der bisherige Profil-Scope erhalten.
Abteilungen sind **vollständige Werte der letzten Klammer im AssignedTo-Anzeigenamen**, ohne Klammern.
Ein generisches Beispiel: Freigabe `UNIT-A` akzeptiert `Beispiel (UNIT-A)`, nicht
`Beispiel (Bereich UNIT-A)`, `Beispiel (UNIT-A2)` oder `Beispiel (UNIT-A) Zusatz`.
Die lokale Nachprüfung normalisiert Unicode, Groß-/Kleinschreibung und Leerraum und verlangt
Gleichheit des vollständigen Klammerwerts. WIQL `CONTAINS '(<Klammerwert>)'` dient nur der Vorauswahl;
fremde Treffer werden lokal ausgeschlossen. Es gibt keine Namens-/Organisations- oder TM/IM-Aliasse.
Alle aktuellen zugewiesenen Anzeigenamen der freigegebenen Abteilungen werden bei jedem Abruf
neu berücksichtigt, nicht aus einer gespeicherten Accountliste. Die konkreten gewünschten
Klammerwerte trägt der Benutzer ausschließlich lokal ein. Das Dashboard fragt ausschließlich
`DI AUT SP SYS IM 4` ab; andere freigegebene Abteilungen und Einzelprofile werden nicht abgefragt.
Work Items werden nach ID dedupliziert. Historische Trefferzahlen werden nicht zugesichert.
Bei 20.000 Query-Treffern oder ungültigen/unvollständigen Batch-Antworten scheitert der Abruf.
Policy-Freigaben werden vor dem Abruf und bei jeder Anzeige geprüft.

Im Chat führt `/gen-stack:devops-dashboard` (Claude-Plugin) beziehungsweise
`/devops-dashboard` (Copilot im gen-stack-Klon) durch den Start. Alternativ mit
`uv run brain devops dashboard` starten, dann `http://127.0.0.1:8765/` öffnen. Optional:
`--port 8766`. Der Scope ist für alle Nutzer auf `DI AUT SP SYS IM 4` beschränkt; ohne
entsprechende lokale Freigabe startet das Dashboard nicht. Andere Policy-Freigaben bleiben unverändert.
Pro tatsächlichem zugewiesenen Anzeigenamen erscheinen aufklappbare Gruppen mit Titel,
Link und Originalstatus. Die TFS-Status `Done`, `Closed` und `Completed` werden ausgeblendet;
`Resolved` bleibt sichtbar. Statusanzahlen beziehen sich auf die angezeigten Items; es gibt
keine geschätzten Fortschrittsprozente. Abrufe verwenden das
konfigurierte Projekt und den vorhandenen Keyring-Zugang. API-Serverlimits können einen Abruf
scheitern lassen. Daten bleiben im Prozessspeicher, nicht als Datei; lokale Programme und
Benutzer können den auf IPv4-Loopback gebundenen Dienst erreichen.

Ein Klick auf einen Titel lädt die Details dieses einzelnen Items in vier Bereichen:
**Anforderungen** zeigt die Akzeptanzkriterien; **Kommunikation** zeigt die letzten 15
Verlaufsereignisse einschließlich möglicher Status- und Zuweisungsänderungen. Für
**betroffene Topics** und **To-dos** ist kein eindeutig zugeordnetes Feld bekannt.
Beschreibung, Reproduktion und befüllte Felder des tatsächlichen **Additional Info**-Reiters
stehen als nicht automatisch zugeordnete Originalquellen darunter. Zugriff nur, solange das Item
in der aktuellen Übersicht ist und nicht inzwischen einen ausgeblendeten Status angenommen hat
und Projekt, Zuweisung und Policy weiterhin stimmen. Bei fehlendem Formular oder Fehlern wird
dies ausdrücklich angezeigt. Es werden keine Details für alle Items vorgeladen.

Der Doku-Status steht getrennt vom originalen TFS-Status und wird ausschließlich aus den
manuell in Azure gesetzten Tags `doku-in-bearbeitung`, `doku-im-review` und
`doku-in-uebersetzung` gelesen. Fehlt ein Tag oder sind mehrere gesetzt, wird das angezeigt;
andere Tags wie `DocuDone` haben keine implizite Bedeutung. Änderungen erfolgen nur in Azure.
Für eine gezielte Einordnung in Anforderungen, betroffene Topics, Kommunikation und To-dos
kann der Agent für das ausgewählte Item `brain devops item <id>` und
`brain devops additional-info <id>` bzw. die entsprechenden MCP-Tools nutzen. Er muss Belege
nennen und Unsicherheit kennzeichnen; das Dashboard klassifiziert Inhalte nicht automatisch.

**Der Befehl läuft dauerhaft als Server, nicht als beendender täglicher Collector.**
Er aktualisiert beim Start und täglich um 08:00 lokaler Windows-Zeit. Ein fester Fälligkeitstermin
bleibt über Wartezyklen erhalten: Nach Standby werden verpasste Aktualisierungen einmal
nachgeholt, danach gilt der nächste 08:00-Termin. Die Browseransicht lädt alle fünf Minuten neu.
Erwartete Abruffehler sperren die Anzeige und erzeugen eine allgemeine stderr-Meldung ohne
Token, Exceptiontext oder API-Antwortinhalt. Der nächste automatische Abruf erfolgt am nächsten
Tag; nach Behebung kann man den Dienst früher neu starten. Policy-Änderungen sperren gecachte
Daten sofort beim nächsten Seitenaufruf. Ein Fehler beim ersten Abruf beendet den Start.

**Optionale Windows-Automatisierung – selbst registrieren, noch nicht installiert/verifiziert:**
Zuerst den manuellen Start samt Schlüsselbundzugriff im eigenen Benutzerkonto testen und mit
Strg+C beenden. Dann in PowerShell, ohne Administratorrechte:

```powershell
$repo = (Get-Location).Path # im lokalen gen-stack-Repository ausführen
$brain = (Resolve-Path (Join-Path $repo '.venv\Scripts\brain.exe')).Path
$action = New-ScheduledTaskAction -Execute $brain -Argument 'devops dashboard'
$trigger = New-ScheduledTaskTrigger -Daily -At '08:00'
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Seconds 0) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'Brain DevOps Dashboard' -Action $action -Trigger $trigger -Settings $settings -Principal $principal
```

Diese Aufgabe startet den **langlaufenden Server** täglich um 08:00; `StartWhenAvailable` holt
verpasste Aufgabenstarts nach, `IgnoreNew` verhindert weitere Aufgabeninstanzen. Der laufende
Server aktualisiert selbst. `Interactive` benötigt die Anmeldung desselben Benutzers, dessen
Schlüsselbund und freigegebene Policy. Eine nur in der aktuellen Shell gesetzte `BRAIN_POLICY`
wird nicht automatisch übernommen: vor Verwendung muss das Aufgabenkonto dieselbe ausdrücklich
freigegebene Policy über seine Benutzerumgebung auflösen. Tokens gehören weder in Argumente
noch in Dateien. Die Aufgabe öffnet keinen Browser. Ein manuell belegter Port oder ein initialer
Abruffehler lässt den Aufgabenstart scheitern; Ergebnis in der Aufgabenplanung prüfen.
Startfehler lösen höchstens drei Neustarts im Minutenabstand aus. Bestehende Aufgaben werden
nicht per `-Force` überschrieben. Registrierung, Aufgabenstatus, Schlüsselbundzugriff und
Wiederaufnahmeverhalten müssen vom Benutzer auf dem Zielrechner noch geprüft werden;
bis dahin ist die Automatisierung ausstehend.

## Guardrails in einem Satz je Modus

| Modus | Agent darf |
|---|---|
| `aus` | nur lesen |
| `inbox` (Standard) | + neue Notizen in `00_Inbox/` |
| `einsortieren` | + Inbox-Notizen verschieben und Frontmatter ergänzen (Trockenlauf, dann `--apply`) |
| `voll` | + bestehende Notizen bearbeiten (mit Rückfrage). Löschen nie. |

Dazu: gesperrte Ordner (`Passwörter/` immer), Websuche an/aus, Outlook/Teams je `aus`/`lesen`, Zeitraum.
Ändern: `/gen-stack:setup rechte` oder `policy.toml` bearbeiten → `brain policy apply`.

## Die CLI

Jeder Befehl versteht `--json`. Exit-Codes: `0` ok, `1` nichts gefunden oder mehrdeutig, `2` Bedienfehler oder
**durch die Policy gesperrt**.

| Befehl | Zweck | Schreibt? |
|---|---|---|
| `brain search <query> [--type T] [--folder F] [--limit N]` | Volltextsuche | nein |
| `brain read <name\|pfad> [--frontmatter]` | Notiz lesen (Auflösung wie Obsidian) | nein |
| `brain related <name>` | up, related, Links, Backlinks | nein |
| `brain inbox add [text] [--title T]` | neue Rohnotiz in `00_Inbox/` | ab `inbox` |
| `brain move <name> <ordner> [--apply]` | Inbox-Notiz einsortieren | ab `einsortieren`, nur mit `--apply` |
| `brain set <name> KEY=VALUE… [--apply]` | fehlende Frontmatter-Felder ergänzen | ab `einsortieren`, nur mit `--apply` |
| `brain m365 mail list\|read` · `brain m365 teams chats\|messages\|teams\|channels\|channel-messages` | Outlook/Teams lesen | nein |
| `brain m365 mail pull` · `brain m365 teams pull` | als Rohnotizen in `00_Inbox/` (ohne Dubletten) | ab `inbox` |
| `brain m365 login\|whoami\|logout` | Anmeldung (Device Code) | Token-Cache, verschlüsselt |
| `brain policy show\|init\|apply` | Guardrails anzeigen, anlegen/ändern, anwenden | Policy, Settings |
| `brain setup vault <ordner> [--name N]` | Vault aus der Vorlage (überschreibt nie) | neue Dateien |
| `brain mcp` | MCP-Server (stdio) für Copilot | wie die Policy |

Der Vault-Pfad kommt aus `BRAIN_PATH`, sonst aus `vault` in der Policy.

## Outlook und Teams

Lesen über Microsoft Graph mit einer **eigenen Entra-App-Registrierung** (Public Client, Device Code, nur delegierte
Leserechte). Text für den IT-Antrag: [`docs/m365-app-registrierung.md`](docs/m365-app-registrierung.md).
Bis die Registrierung da ist, bleibt M365 aus; alles andere funktioniert.

## Entwickeln

```bash
uv sync                       # inkl. dev-Abhängigkeiten
uv run pytest -q              # Tests (Fixture-Vault, Fake-Graph, kein Netz)
uv run ruff check && uv run ruff format --check
claude plugin validate .
uv run python scripts/sync_agents.py   # nach Änderungen an src/brain/roles/ oder src/brain/skills/
```

CI: `.gitlab-ci.yml` (Pakete über den internen Artifactory-Spiegel).

Fertig heißt: Tests und ruff grün, neuer Befehl ⇒ neuer Test. Version in `pyproject.toml` und
`.claude-plugin/plugin.json` gemeinsam erhöhen.

## Datenschutz

Der Vault enthält persönliche Notizen und ggf. Daten über andere Menschen und bleibt lokal bzw. in einem privaten,
internen Repo. Mail- und Chat-Inhalte gehen beim Verarbeiten an das Sprachmodell. Nur gemäß
Informationsklassifizierung nutzen. Dieses Repo enthält keine persönlichen Daten, Tenant- oder Client-IDs.

## Roadmap

[`ROADMAP.md`](ROADMAP.md)

## Lizenz

[Apache-2.0](LICENSE)
