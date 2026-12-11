# synapse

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
- **Claude-Code-Plugin `synapse`** (`skills/`, `agents/`, `hooks/`, `.claude-plugin/`) und sein eigener Marketplace.
- **Copilot-Setup** (`.github/`): `/setup`, `/intro` und `/hilfe` direkt im geklonten Repo.
- **Skill-Quellen** (`src/brain/skills/`): eine Quelle für beide Clients, daraus werden `skills/` und
  `.github/skills/` erzeugt.
- **Vault-Vorlage** (`src/brain/templates/vault/`): PARA-Ordner, Vorlagen, MOCs, Dashboard, `AGENTS.md`,
  Copilot-Dateien und `vault_checks.py`.

## Für Einsteiger: Was macht synapse?

synapse verbindet deinen persönlichen Notizordner mit einem Agenten. Du kannst Fragen zu deinem Wissen stellen,
neue Rohnotizen sammeln und ausdrücklich freigegebene Quellen einzeln lesen. Der Agent soll dabei nicht selbst
entscheiden, alle verfügbaren Daten einzusammeln oder zu teilen.

| Begriff | Einfach erklärt |
|---|---|
| **Plugin** | Sammlung von Anleitungen (Skills) und Rollen für deinen Agenten. |
| **Skill** | Ein gezielt aufgerufener Ablauf, z. B. `/setup` oder `/quellen-import`. |
| **Vault / 2brain** | Dein persönlicher Ordner mit Markdown-Notizen; Obsidian ist optional. |
| **brain** | Das lokale Kommandozeilenprogramm, das den Vault und freigegebene Quellen anspricht. |
| **Policy / Guardrails** | Deine lokalen Einstellungen, was `brain` und der Agent tun dürfen. |
| **MCP** | Eine standardisierte Schnittstelle, über die z. B. Copilot `brain`-Funktionen aufrufen kann. |
| **Inbox** | Eingang für neue, noch nicht einsortierte Notizen. |
| **MOC** | „Map of Content“: eine Notiz als Inhaltsverzeichnis zu einem Thema. |
| **Repository (Repo)** | Ein versionierter Ordner in Git, z. B. ein Plugin- oder Wissensrepo. |
| **Branch / Merge Request (MR)** | Ein separater Änderungszweig / ein Vorschlag, ihn nach Prüfung zu übernehmen. |

### Grafische Übersicht

Im Plugin `/synapse:uebersicht` bzw. im geöffneten synapse-Klon `/uebersicht` aufrufen. Die
[grafische Übersichtsseite](docs/uebersicht.html) kann auch als lokale HTML-Datei im Browser geöffnet werden;
sie braucht keinen Server und lädt keine externen Ressourcen. Wird sie in GitLab nur als Quelltext angezeigt,
die Datei aus dem Klon bzw. installierten Plugin lokal öffnen. Die Mermaid-Diagramme unten bieten dieselbe
Orientierung direkt in einer Markdown-Ansicht mit Mermaid-Unterstützung.

```mermaid
flowchart LR
  U["Du: Frage / Auswahl"] --> A["Agent + Skill"]
  A --> B["brain-CLI / MCP"]
  P["Deine Policy"] --> B
  B --> V["Persönlicher Vault"]
  B --> Q["Einzeln freigegebene Quellen"]
  Q -. "ausgewählt und bestätigt" .-> I["00_Inbox"]
  I --> V
```

**Heute:** Zugriff nur nach individueller Freigabe und mit den Rechten des jeweiligen Kontos; keine automatische
Massenübernahme. Die Policy schützt die synapse-Werkzeuge, ersetzt aber keine Betriebssystemrechte,
GitLab-Berechtigungen oder die Regeln deiner Organisation. Der Agent und das verwendete Sprachmodell sehen die
Inhalte, die du zur Verarbeitung freigibst.

### Die Standardstruktur im Vault

```text
2brain/
├── Home.md                 Einstieg, Links zu MOCs
├── 00_Inbox/               neue Rohnotizen
├── 01_Projekte/            Vorhaben mit Ziel und Ende
├── 02_Bereiche/            dauerhafte Aufgaben und Netzwerk
├── 03_Wissen/              Konzepte und wiederverwendbares Wissen
├── 04_Archiv/              abgeschlossene Inhalte
├── 05_Journal/             zeitbezogene persönliche Notizen
└── 99_Meta/                MOCs, Vorlagen, Dashboards und Systemdateien
```

Das ist die **Standardvorlage**, keine Aufforderung, vorhandene Ordner umzubenennen. Im Setup kannst du einen
bestehenden Vault beibehalten oder nach Vorschau und Bestätigung fehlende Standarddateien ergänzen. Vorschau ohne
Schreibzugriff: `brain setup vault "<pfad>" --dry-run`. Sie listet geplante und vorhandene Vorlagendateien; sie
prüft nicht, ob spätere Schreibvorgänge überall möglich sind. Das eigentliche `brain setup vault` legt fehlende
Dateien an und überschreibt vorhandene Dateien nicht. `brain policy apply` kann gesondert Einstellungen und
verwaltete Abschnitte im Vault ändern; auch dafür vorher zustimmen.

**Grenze:** Funktionen wie die Inbox erwarten feste Pfade wie `00_Inbox`. Ein eigenes abweichendes Ordnerschema
wird noch nicht automatisch auf diese Pfade abgebildet. Wenn die Struktur unverändert bleiben soll und benötigte
Pfade fehlen, ist ein separater Standard-Vault eine Möglichkeit; die fehlenden Funktionen werden offen gemeldet.

### Typische Arbeitsabläufe und Dashboards

| Wunsch | Rolle | Ablauf | Ergebnis / Grenze |
|---|---|---|
| Einrichten | keine feste Rolle | `/synapse:setup` oder `/setup` | Pfad, Struktur, Schreibrechte und optionale Quellen bewusst wählen. |
| Im eigenen Wissen suchen | `wissens-scout` | Frage im Chat; ggf. `/synapse:brain` bzw. `/fragen` im Copilot-Vault | Relevante Stellen gezielt suchen und lesen, statt den ganzen Vault zu laden. |
| Eine Rohnotiz festhalten | `inbox-kurator` | `brain inbox add` oder `/notiz` | Neue Datei in `00_Inbox`, nur bei erlaubtem Schreibmodus. |
| Inbox aufräumen | `inbox-kurator` | `/synapse:inbox-einsortieren` bzw. `/inbox-einsortieren` im Copilot-Vault | Vorschlag und Trockenlauf; tatsächliche Änderung nach Freigabe und Policy. |
| GitLab, TFS oder Fluid Topics | `quellen-importeur` | `/synapse:quellen-import` bzw. `/quellen-import` | Quelle, Suchumfang und einzelnes Objekt auswählen; Import nach Bestätigung. |
| Mail / Teams | `m365-assistent` | `/synapse:m365` bzw. `/m365-abholen` im Copilot-Vault | Optionaler Microsoft-Graph-Zugang und getrennte Freigabe erforderlich. |
| DevOps-Übersicht | `devops-analyst` | `/synapse:devops-dashboard` bzw. `/devops-dashboard` | Lokale Browserseite nur für die freigegebene Abteilung `DI AUT SP SYS IM 4`; Details erst beim Anklicken. |
| Work-Item-Export auswerten | `devops-auswerter` | `/synapse:devops-topics` bzw. `/devops-topics` | Export lesen, Suchbegriffe bestätigen lassen, mögliche Fluid-Topics-Treffer zeigen; Ergebnis nur als neue Inbox-Notiz. |
| Quellen-Dashboard | keine feste Rolle | `99_Meta/Dashboards/Dashboard Quellen.md` im Vault | Persönliche Markdown-Übersicht für ausgewählte Einträge; kein Live-Dashboard und kein automatischer Abgleich. |
| Netzwerk-Dashboard | keine feste Rolle | `99_Meta/Dashboards/Dashboard Netzwerk.md` im Vault | Markdown-Vorlage für Kontakte und Follow-ups; kein automatischer Datenabruf. |
| Präsentation | `praesentations-autor` | `/synapse:slidev` bzw. `/slidev` | Separater Slidev-Projektordner außerhalb des Vaults, nach Auswahl der Quellen. |
| Plugin verbessern | keine feste Rolle | `/synapse:feedback` bzw. `/feedback` | Bereinigter Vorschlag und separater Branch/MR **im Plugin-Repo**, nicht Wissensfreigabe. |
| Hilfe / Update | keine feste Rolle | `/synapse:hilfe`, `/synapse:intro`, `/synapse:update` bzw. ohne Präfix im Repo | Befehle nachschlagen, Einstieg und Update nach Bestätigung. |

Die `brain`- und Inbox-Skills sind im Claude-Plugin direkt verfügbar; im Copilot-Vault gibt es entsprechende
Prompts und MCP-Werkzeuge. Ein Skill ist eine Anleitung, die CLI und die tatsächlichen Quellberechtigungen
setzen die technischen Grenzen.

### Agents: welcher Befehl läuft mit welcher Rolle

| Rolle | Befehle | Agent-Werkzeuge | Rechte |
|---|---|---|---|
| `wissens-scout` | `/fragen`, `/brain` | `Bash` (brain-CLI) | Nur `search`, `read`, `related`; Modus `aus`, kein Schreibzugriff über `brain`. |
| `inbox-kurator` | `/notiz`, `/inbox-einsortieren` | `Bash` (brain-CLI) | Inbox ergänzen; Verschieben/Setzen erst nach Trockenlauf und Freigabe im Modus `einsortieren`. Im geplanten „Auto-Lauf“ nur Trockenlauf und eine Notiz `Vorschlag YYYY-MM-DD`. |
| `quellen-importeur` | `/quellen-import` | `Bash` (brain-CLI) | GitLab, Azure DevOps/TFS und Fluid Topics einzeln freigeben; Ablage nur über die Inbox. |
| `m365-assistent` | `/m365-abholen`, `/m365` | `Bash` (brain-CLI) | Outlook/Teams lesen; Pull nur mit Freigabe und Modus `inbox`. |
| `devops-analyst` | `/devops-dashboard` | `Bash` (brain-CLI) | Nur lesen; Quelle und Abteilung `DI AUT SP SYS IM 4` müssen freigegeben sein. |
| `devops-auswerter` | `/devops-topics` | `Bash` (brain-CLI) | Export und Fluid Topics nur lesen; Suchbegriffe vorher bestätigen; Ergebnis nur über `brain inbox add`. |
| `praesentations-autor` | `/slidev` | `Bash` (brain-CLI/Slidev) | Vault nur lesen; Schreiben ausschließlich im bestätigten Slidev-Ordner außerhalb des Vaults. |

Die Rollen ergänzen die persönliche Policy: Sie begrenzen Werkzeuge und Abläufe zusätzlich, ersetzen aber weder
Policy-Rechte noch die technische Durchsetzung durch `brain` und `brain mcp`. Claude-Code-Pluginrollen werden
aus `src/brain/roles/` generiert. Für bestehende Copilot-Prompts im Vault-Template ist die Rolle im Promptkopf
als `agent:` eingetragen; ob die installierte VS-Code-Version diesen Kopf tatsächlich auswählt und ob
Plugin-Agents mitinstalliert werden, bleibt manuell zu prüfen.

**Berechtigungen einfach anpassen:** `/synapse:setup rechte` (Copilot im Vault: `/setup rechte`) starten und
den gewünschten Schreibmodus wählen. Für Inbox-Einsortieren muss er `einsortieren` sein. Danach die Änderungen
mit `brain policy apply` anwenden; die CLI zeigt den wirksamen Stand mit `brain policy show`. Der Modus
`einsortieren` erlaubt nur `brain move/set --apply` nach einem gezeigten Trockenlauf und ausdrücklicher Freigabe.
Rollen geben in Claude Code derzeit das Werkzeug `Bash` frei, damit sie `brain` ausführen können. Diese
Werkzeugfreigabe ist weiter als ein einzelner CLI-Befehl: Die Rollenbeschreibung ist keine technische
Shell-Sperre. Für brain-Aktionen erzwingt die CLI die Policy; andere Terminalbefehle unterliegen den
Client-Rechten und der jeweiligen Umgebung.

## IM-4-Wissenspool und privater Austausch: Architekturvorschlag

> **Nur zur Abstimmung – nicht implementiert:** IM-4-Wissenspool, Vermittlungsdienst, privater Eingang,
> dauerhafte Austauschübersicht, Teilen-Skill und automatische Übernahme sind noch nicht verfügbar.
> Auch der bestehende GitLab-Adapter ist lesend; keine dieser Funktionen wird hiermit eingerichtet.

```mermaid
flowchart LR
  A["Person A: persönliches 2brain"] -. "Poolvorschlag: Branch + MR" .-> POOL["IM-4-Wissenspool: GitLab main"]
  POOL -. "ausgewählt übernehmen" .-> B["Person B: persönliches 2brain"]
  A -. "privat: Vorschau + Bestätigung" .-> BROKER["Vermittlungsdienst: Zugriffsprüfung"]
  BROKER -. "nur für vorgesehenen Empfänger" .-> IN["Privater Eingang von B"]
  IN -. "prüfen, übernehmen oder ablehnen" .-> B
  IN -. "Status synchronisieren" .-> VIEW["Dauerhafte Übersicht im 2brain"]
  PLUGIN["Plugin-Repo"] --> FEEDBACK["Plugin-Feedback-MR"]
```

Die gestrichelten Pfeile sind **geplant**, nicht aktiv. Der Pool ist „öffentlich“ nur **innerhalb des tatsächlich
berechtigten IM-4-Leserkreises**, nicht öffentlich im Internet. Das Plugin-Repo für Code und Feedback ist davon
getrennt. Persönliche Vaults werden nicht automatisch veröffentlicht oder miteinander synchronisiert.

### Weg A: Wissen für die Abteilung

1. Ein zukünftiger Skill lässt eine Person Inhalt und **IM-4-Pool** als Ziel auswählen und zeigt Leserkreis,
   Inhalt und Quelle zur Bestätigung. Projektmitglieder und geerbte GitLab-Gruppenrechte vorher prüfen.
2. Der Vorschlag wird auf einem Branch **im gemeinsamen Wissensrepo** gepusht und als Merge Request gegen
   dessen `main` eingereicht. Ein Branch ist für die Prüfung, nicht für Vertraulichkeit gedacht.
3. Berechtigte prüfen und mergen. Andere Mitglieder können den veröffentlichten Inhalt lesen und eine
   Übernahme in ihr 2brain einzeln bestätigen; keine automatische Übernahme aller Inhalte.

### Weg B: Privat an eine Person

1. Ein späterer Teilen-Skill zeigt ausgewählte Dateien, Empfängeridentität und eine Vorschau. Die Person
   bestätigt ausdrücklich, bevor Inhalte das Gerät verlassen. Gesperrte Ordner, Tokens und nicht freigegebene
   Inhalte bleiben ausgeschlossen. Für jede weitere Person ist deren Berechtigung und Freigabe zu prüfen.
2. Ein **zentraler Vermittlungsdienst** könnte den Vorschlag entgegennehmen und einem privaten Eingang der
   empfangenden Person zuordnen. Damit wäre kein neues GitLab-Repo pro Austausch nötig. Der Agent unterstützt
   Auswahl und Vorschau; er ist selbst weder die sichere Ablage noch eine Zugriffskontrolle.
3. Die empfangende Person meldet sich an, sieht nur für sie autorisierte Vorschläge und wählt **ansehen,
   übernehmen oder ablehnen**. „Ablehnen“ bedeutet: keine Übernahme; der Inhalt war zum Prüfen bereits sichtbar.
   Ein späterer Import würde nur nach erneuter Bestätigung und gemäß der lokalen Policy erfolgen.
4. Der Dienst müsste die Zustellung und Statusänderungen zuverlässig speichern. Ob er einen bestehenden
   unternehmensfreigegebenen Dienst verwendet oder neu betrieben wird, ist offen.

### Dauerhafte Übersicht im 2brain – geplant

Eine persönliche Übersicht soll eingehende und ausgehende Vorschläge sowie Poolbeiträge nach Anmeldung
anzeigen: z. B. `offen`, `angesehen`, `übernommen`, `abgelehnt`, `abgelaufen` oder `fehlgeschlagen`.
Der Entwurf ist **keine implementierte Vault-Datei und kein Live-Dashboard**. Der spätere Dienst wäre die
verbindliche Quelle für Zustellung und Status; eine lokale, ausdrücklich freigegebene Kopie könnte die
Übersicht im 2brain dauerhaft verfügbar machen. Ohne Verbindung müsste sie ihren letzten Stand und mögliche
Veralterung anzeigen, statt einen aktuellen Status zu behaupten. Welche Metadaten oder Inhalte lokal
gespeichert werden, wie lange sie bleiben und wer sie auf dem Gerät sehen kann, muss vor Umsetzung geklärt werden.

### Identität, Sicherheit und offene Entscheidungen

| Bereich | Vorschlag / vor Umsetzung zu klären |
|---|---|
| Personenwahl | Aus einer ausdrücklich freigegebenen, verlässlichen IM-4-Mitgliederquelle; jede Person braucht eine eindeutige Konto-ID. |
| Aktuelles Dashboard | Zugewiesene TFS-Items und Anzeigenamen sind **keine vollständige Mitgliederliste und kein Identitäts- oder Berechtigungsnachweis**. |
| Privater Eingang | Server prüft angemeldete Absender und Empfänger bei jedem Zugriff und erzwingt Rechte pro Vorschlag; ein Agent oder versteckter UI-Knopf genügt nicht. |
| Dienstbetrieb | Betreiber, Hosting, zulässige Datenklassifizierung, Verschlüsselung, Schlüsselverwaltung, Protokollierung ohne Inhalte, Aufbewahrung, Löschung und organisatorische Freigaben klären. |
| Rollen / Änderungen | Statusübergänge, Rechte für Absender und Empfänger, Ablauf, Mehrfachempfänger, Wiederholungen und Fehlerbehandlung vorab festlegen und testen. |
| Widerruf | Künftigen Zugriff einschränken, soweit technisch möglich; bereits angesehene oder kopierte Inhalte lassen sich nicht zuverlässig zurückholen. |
| Pool | GitLab-Projekt- und geerbte Gruppenrechte prüfen; Branches, Ordner und Tags sind keine Leseschranken. |
| Spätere UI | Eine lokale oder zentrale Weboberfläche könnte die Abläufe bedienen; Authentifizierung und Autorisierung bleiben serverseitig durchzusetzen. |

Ein späterer Connector darf weder Zugangsdaten noch gesamte private Vaults ungefragt weitergeben. Vor einer
Implementierung sind die IT-, Datenschutz- und Informationsklassifizierungsregeln sowie der konkrete
Identitätsanbieter und die Berechtigungen abzustimmen. Diese Beschreibung stellt keine Zusage dar, dass ein
vorgeschlagener Dienst bereits existiert oder genehmigt ist.

## Idee

- **Der Vault ist die Wahrheit, der Agent bekommt ihn auf Abruf:** `brain search` → `brain read`, statt alles in
  den Kontext zu laden.
- **CLI vor MCP:** Werkzeuge sind Kommandozeilenbefehle. MCP (`brain mcp`) ist nur eine dünne Hülle für Copilot in VS Code.
- **Guardrails im Code, nicht nur im Prompt:** Eine Policy pro Person (außerhalb des Vaults) wird von der CLI
  durchgesetzt und zusätzlich in Claude-Code-Rechte übersetzt. Siehe [`docs/guardrails.md`](docs/guardrails.md).
- **Rollen ergänzen die Policy, ersetzen sie nicht:** Rollen wählen den engen Arbeitsablauf und die minimalen
  Werkzeuge; `brain` und `brain mcp` erzwingen weiterhin die persönlichen Guardrails bei jedem Zugriff.
- **Wiederholung wird Skript, Fehler wird Test.** Mehr in [`AGENTS.md`](AGENTS.md).

## Schnellstart (Kolleg:innen)

Du brauchst Zugriff auf dieses Repo und **entweder** GitHub Copilot in VS Code **oder** Claude Code.
[uv](https://docs.astral.sh/uv/) installiert das Setup bei Bedarf mit. Obsidian ist optional.

### Mit GitHub Copilot (VS Code)

**Empfohlen: als Plugin installieren, ohne das Repo zu klonen.**

1. Prüfen, dass die Einstellung `chat.plugins.enabled` aktiv ist.
2. Befehlspalette (`Ctrl+Shift+P`) → **Chat: Open Customizations** → **Browse**.
3. Das Plugin über die Repo-URL hinzufügen: `https://code.siemens.com/ai-docs-agents-hub/synapse.git`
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
git clone https://code.siemens.com/ai-docs-agents-hub/synapse.git
code synapse
```

Danach zeigt `/intro` dein 2brain in fünf Minuten, und `/hilfe` listet alle Befehle. Für die tägliche Arbeit öffnest
du den **Vault-Ordner** in VS Code.

Mit `/update` im synapse-Repo bzw. `/synapse:update` im Plugin kannst du später die Installation und
ihre Quelle prüfen und ein Update nach Bestätigung durchführen. Plugin, CLI und MCP-Server sind getrennte
Komponenten; ein Plugin-Update oder MCP-Neustart kann einen manuellen Schritt erfordern. Der Skill ändert
weder deinen Vault noch deine persönliche Policy.

Mit `/synapse:feedback` im Plugin beziehungsweise `/feedback` im synapse-Klon kannst du eine
konkrete Plugin-Verbesserung auf einem separaten Branch umsetzen und als GitLab-Merge-Request
einreichen. Vor der Weitergabe von Sitzungskontext werden die bereinigten Inhalte bestätigt;
private Vault-Daten und Zugangsdaten gehören nicht ins Projekt.

### Mit Claude Code

```text
/plugin marketplace add https://code.siemens.com/ai-docs-agents-hub/synapse.git
/plugin install synapse@synapse
```

Claude Code neu starten, dann:

```text
/synapse:setup
```

Das Setup installiert die CLI (`uv tool install`), legt deinen Vault an oder bindet einen bestehenden an, fragt die
Guardrails ab, bindet auf Wunsch Outlook/Teams an und erzeugt die Rechte. Danach Claude Code **im Vault-Ordner** starten.

Von Hand, ohne Agent:

```bash
uv tool install "synapse[m365,mcp,quellen] @ git+https://code.siemens.com/ai-docs-agents-hub/synapse.git"
brain setup vault ~/2brain --name Alex
brain policy init --vault ~/2brain --modus inbox
brain policy apply
brain doctor           # prüft Vault, Policy, MCP und Zugänge
code ~/2brain          # MCP-Server "brain" in .vscode/mcp.json starten, siehe docs/copilot.md
```

**Wissensquellen** (nur lesen, je einzeln freizugeben): GitLab (`brain gitlab`), Azure DevOps / TFS mit deinen
Work Items (`brain devops`) und Fluid Topics (`brain ft`), dieselben Funktionen auch als MCP-Tools für Copilot.
Für personenbezogene Listen fremder TFS-Work-Items sind explizit lokal freigegebene `AssignedTo`-Profile nötig:
`brain devops profile` zeigt diese Liste, `brain devops personen` sucht begrenzt in Projekt-Teams. Ein Profil ist
kein Login als diese Person; die API verwendet weiterhin das PAT des angemeldeten Users und dessen Berechtigungen.
Ein direkter Einzelabruf über `brain devops item <id>` folgt dagegen den TFS-Rechten des PAT und der
Quellfreigabe, nicht dieser Profil-Allowlist. Die Dashboard-Detailansicht prüft zusätzlich ihren IM-4-Scope.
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

Im lokalen synapse-Repository zunächst `uv sync --extra quellen`, dann ausschließlich die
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

Im Chat führt `/synapse:devops-dashboard` (Claude-Plugin) beziehungsweise
`/devops-dashboard` (Copilot im synapse-Klon) durch den Start. Alternativ mit
`uv run brain devops dashboard` starten, dann `http://127.0.0.1:8765/` (bewährte Ansicht) oder
`http://127.0.0.1:8765/neu/` (neue Oberfläche, siehe unten) öffnen. Optional:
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

#### Anhänge, Export und Fluid-Topics-Auswertung

Auf der Detailseite eines Items gibt es am Ende die Abschnitte **Angehängte Dateien** und **Export**.
Beides ist gesperrt, bis der Zielordner **lokal** in der `policy.toml` steht (nie im Repository):

```toml
[azdevops]
export_ordner = "02_Bereiche/Business/Siemens/AzureDevOps_Items"  # relativ zum Vault; leer = gesperrt
```

Danach `uv run brain policy apply`. Ohne `export_ordner` (oder ohne Abteilungsfreigabe) werden keine
Anhänge abgerufen und nichts geschrieben.

- **Anhänge laden** ruft die Anhänge erst nach Klick ab (nur von der konfigurierten Quelle, ohne
  Weiterleitungen). ZIP-Dateien werden mit Grenzen für Anzahl, Größe und Kompressionsverhältnis entpackt;
  Pfadumgehung, verschachtelte Archive und ausführbare Dateitypen werden gemeldet und nicht übernommen.
  Text- und Markdown-Dateien werden als `.md` abgelegt, PDF-Text wird mit `pypdf` extrahiert
  (`uv sync --extra pdf`; gescannte PDFs werden nicht per Texterkennung gelesen), Bilder bleiben Dateien.
  Nicht auslesbare Inhalte stehen mit Grund in der Ergebnisliste.
- **Als Markdown exportieren** schreibt `Export <ID>.md` nach der Vorlage `template.md` (Verortung/ID,
  Stand, Entscheidungen, To-dos, Terminologie, Fachliche Grundlagen, Offene Fragen) und Verweisen auf die
  Anhänge. Die Abschnitte sind im Dashboard **aus dem Azure-Item vorbefüllt** (Verortung mit Azure-URL,
  Bereich, Iteration und Additional Info; Stand aus Status, Zuweisung, Doku-Status, Tags; Entscheidungen aus
  dem Verlauf; Fachliche Grundlagen aus Beschreibung, Akzeptanzkriterien, Reproduktion) und vor dem Export
  frei bearbeitbar. Terminologie und Offene Fragen sind nicht ableitbar und stehen als fehlend darin; nichts
  wird erfunden. Die Azure-URL steht oben auf der Detailseite und im Export (`source_url`).
- Ablage: `<export_ordner>/<Typ>/<ID Titel>/Export <ID>.md` (Typ z. B. `Bug`, `Task`); der Pfad steht
  vor dem Klick im Dashboard. Die Ordner entstehen erst bei
  der ersten Aktion. Vorhandene Dateien werden nie überschrieben: Anhänge werden als „vorhanden“
  gemeldet, ein zweiter Export wird verweigert.
- Schreibende Aktionen sind POST-Formulare mit Token und Herkunftsprüfung (nur `127.0.0.1`/`localhost`).
- Auf der Kommandozeile und per MCP gibt es dieselbe Funktion: `brain devops attachments <id>`
  (nur Auflisten) und `brain devops export <id> [--mit-anhaengen] [--eingabe KEY=TEXT]` bzw. das
  MCP-Tool `devops_export` (nicht übergebene Abschnitte werden aus Azure vorbefüllt); für Claude Code immer
  mit Rückfrage. `brain devops ablage` bzw. `devops_ablage` listet die lokal exportierten Items (nur lesen).

Nach dem Export zeigt die Seite unten „Auswertung starten“ mit Kopier-Knöpfen. Hauptweg ist Copilot in VS Code
im Vault: `/devops-topics` eingeben. Ohne Pfad zeigt der Skill die lokal exportierten Items (ID, Titel,
Azure-URL) zur Auswahl; auch eine ID oder ein kopierter Pfad ist möglich. Der Prompt verwendet die
MCP-Tools für die Ablage, Fluid Topics und GitLab und liest relevante Quellinhalte.
Zusätzlich gibt es im Claude-Plugin `/synapse:devops-topics ["<Pfad>"]`. Einen Aufruf aus dem Dashboard heraus gibt es nicht.
`brain setup vault <Vaultpfad>` ergänzt den Prompt nur, wenn er noch fehlt. Zum Aktualisieren eines
vorhandenen Prompts zuerst `brain setup devops-prompt` aufrufen und den ausgegebenen Diff prüfen,
dann nach Bestätigung `brain setup devops-prompt --sha256 <Hash> --apply` ausführen.
Der Skill belegt seine Einschätzung mit genauen Quellen und zeigt die
vollständige überarbeitete Datei zur Freigabe. Erst nach ausdrücklichem OK aktualisiert er den
ursprünglichen Export; bei Ablehnung oder nicht lesbarer erforderlicher Quelle bricht er ab.
Anhänge und Azure-Items bleiben unverändert.

Für diese gezielte Änderung muss zusätzlich in der lokalen Policy unter `[azdevops]` ausdrücklich
`export_bearbeiten = true` gesetzt werden; mindestens Schreibmodus `einsortieren` und die
DevOps-Exportfreigabe sind erforderlich. Danach `brain policy apply` ausführen und den MCP-Server
neu starten. Standardmäßig ist diese Ausnahme ausgeschaltet. `devops_export_lesen` liefert den
SHA-256 der angezeigten Fassung; `devops_export_aktualisieren` bzw. `brain devops aktualisieren`
lehnt fehlende Bestätigung, geändertes Frontmatter und einen veralteten Hash ab.

**Optionale Windows-Automatisierung – selbst registrieren, noch nicht installiert/verifiziert:**
Zuerst den manuellen Start samt Schlüsselbundzugriff im eigenen Benutzerkonto testen und mit
Strg+C beenden. Dann in PowerShell, ohne Administratorrechte:

```powershell
$repo = (Get-Location).Path # im lokalen synapse-Repository ausführen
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
Ändern: `/synapse:setup rechte` oder `policy.toml` bearbeiten → `brain policy apply`.

## Die CLI

Viele Vault- und Policy-Befehle unterstützen `--json`; verfügbare Optionen zeigt `brain <befehl> --help`.
Exit-Codes: `0` ok, `1` nichts gefunden oder mehrdeutig, `2` Bedienfehler oder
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
| `brain setup vault <ordner> [--name N] [--dry-run]` | Vault aus der Vorlage; Vorschau ohne Schreiben | ohne `--dry-run` neue Dateien |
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

### Neue Dashboard-Oberfläche (`/neu/`)

`brain devops dashboard` liefert zwei Oberflächen aus demselben Server, mit denselben Prüfungen
(Policy, Abteilungs-Scope, CSRF, Host/Origin):

- `http://127.0.0.1:8765/` ist das **bewährte HTML-Dashboard** (unverändert).
- `http://127.0.0.1:8765/neu/` ist die **neue Oberfläche** (React, [Astryx](https://www.npmjs.com/package/@astryxdesign/core)):
  grauer Grund mit weißen Panels, Hell/Dunkel, Liste **nach Status gruppiert** mit Status-Chips,
  Details rechts, Anhänge laden, Export und Befehle zur Auswertung. Daten und Aktionen sind dieselben
  wie im alten Dashboard (`/api/items`, `/api/item/<id>`, `POST …/attachments|export` mit
  CSRF-Header).

Auf dem Arbeitsrechner braucht die neue Oberfläche **weder Node noch npm**: Das fertige Bundle liegt im
Paket unter `src/brain/dashboard_ui/` (generiert, nicht von Hand ändern). Sie läuft mit eigener
Content-Security-Policy (`script-src 'self'`, Inline-Styles für Astryx, Verbindung nur zum lokalen Server).

Weiterentwickeln (nur dafür braucht es Node):

```bash
cd prototype/react-dashboard
npm install
npm run dev                                # http://localhost:5173, mit Beispieldaten (src/mock.ts)
npx astryx theme build src/metaTheme.ts    # nur nach Änderungen am Theme
npm run build                              # schreibt nach src/brain/dashboard_ui/ – danach mit committen
node tools/shot.mjs screenshots            # Screenshots hell/dunkel × breit/schmal (Playwright-Firefox)
```

`src/metaTheme.ts` erweitert das neutrale Astryx-Theme (Meta-Business-Look); die erzeugten Dateien
`src/meta-business.*` gehören ins Repo. Screenshots: `prototype/react-dashboard/screenshots/`.
Die Python-Tests prüfen API, Auslieferung und CSP, aber nicht die React-Quellen.

## Datenschutz

Der Vault enthält persönliche Notizen und ggf. Daten über andere Menschen und bleibt lokal bzw. in einem privaten,
internen Repo. Mail- und Chat-Inhalte gehen beim Verarbeiten an das Sprachmodell. Nur gemäß
Informationsklassifizierung nutzen. Dieses Repo enthält keine persönlichen Daten, Tenant- oder Client-IDs.

## Roadmap

[`ROADMAP.md`](ROADMAP.md)

## Lizenz

[Apache-2.0](LICENSE)
