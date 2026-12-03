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
