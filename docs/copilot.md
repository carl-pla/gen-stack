# GitHub Copilot in VS Code

synapse funktioniert auch ohne Claude Code: Der Vault bringt alles mit, was Copilot (Agent Mode) braucht.

| Datei im Vault | Wofür |
|---|---|
| `AGENTS.md` | Regeln für alle Agents (Copilot liest sie mit `chat.useAgentsMdFile`) |
| `.github/copilot-instructions.md` | Kurzfassung + Abschnitt „Deine Rechte“ (von `brain policy apply` erzeugt) |
| `.github/prompts/*.prompt.md` | `/fragen`, `/inbox-einsortieren`, `/m365-abholen` im Copilot-Chat |
| `.vscode/mcp.json` | MCP-Server `brain` (von `brain policy apply` erzeugt, nicht im Git) |
| `.vscode/settings.json` | `chat.tools.autoApprove: false`: jeder Tool-Aufruf braucht ein OK |
| `.github/prompts/*.prompt.md` | Bestehende Befehle können mit `agent: <rolle>` an eine feste Rolle gebunden werden |

## Einrichten

**Geführt über das Plugin (empfohlen, kein Klonen nötig):** `chat.plugins.enabled` aktivieren, Befehlspalette
(`Ctrl+Shift+P`) → **Chat: Open Customizations** → **Browse**, die Repo-URL
`https://code.siemens.com/ai-docs-agents-hub/synapse.git` hinzufügen und das Plugin installieren. Ein separat in
Claude Code installiertes Plugin gilt nicht automatisch für Copilot. Dann im Copilot-Chat (Agent-Modus) `/setup`
eingeben. Copilot installiert `brain`, legt den Vault an, fragt die Guardrails ab, schreibt `.vscode/mcp.json` und
prüft alles mit `brain doctor`. Danach gibt `/intro` eine kurze Tour.

**Geführt über einen Klon:** synapse klonen, den Ordner in VS Code öffnen und `/setup` eingeben. Der Skill liegt
in `.github/skills/setup/` des Repos.

**Von Hand:**

1. `brain` installieren und `brain policy apply` ausführen (siehe README).
2. Vault-Ordner in VS Code öffnen. In `.vscode/mcp.json` auf **Start** über dem Server `brain` klicken
   (oder Befehl „MCP: List Servers“).
3. Copilot-Chat im **Agent**-Modus öffnen. Die Tools `search`, `read`, `related`, `rights` und je nach Policy
   `inbox_add`, `inbox_add_quelle`, `m365_mail_list`, `m365_mail_read`, `m365_teams_chats`, `m365_teams_messages` stehen bereit.
4. Für Outlook/Teams vorher einmal im Terminal `brain m365 login`.
5. Freigegebene Wissensquellen bringen eigene Tools mit: `gitlab_projekte`, `gitlab_issues`, `gitlab_issue`,
   `gitlab_mrs`, `gitlab_datei`, `gitlab_suche`, `gitlab_commits`, `devops_profile`, `devops_personen`,
   `devops_meine`, `devops_item`, `ft_suche`, `ft_inhalt`. Tokens setzt du vorher selbst:
   `brain secret set gitlab|azdevops|fluidtopics`. `devops_profile` zeigt nur lokal explizit freigegebene
   `AssignedTo`-Profile; `devops_personen` sucht begrenzt in den Teams des konfigurierten Projekts. Fremde Work
   Items nur nach Nennung und Bestätigung des konkreten Profils und eines engen Filters abfragen. Das Profil
   übernimmt keine Identität; TFS-Zugriff erfolgt mit dem PAT des Users. Entra-OAuth ist für Azure DevOps
   Server/TFS nicht verfügbar.
   Ist `export_ordner` lokal gesetzt, bietet der Server zusätzlich `devops_export` (nur neue Dateien, nur auf
   ausdrückliche Bitte); die Auswertung eines Exports startet `/devops-topics <Pfad>` im Repo.
6. Für den gezielten Import steht `/quellen-import` bereit, für Präsentationen in einem separaten Ordner `/slidev`.

## Beispiele

- „Was steht in meinem Vault zu Projekt X? Nenn die Quellen.“
- „Welche Mails von Anna aus dieser Woche betreffen das Budget?“
- `/m365-abholen` → Auswahl bestätigen → `/inbox-einsortieren`

## Rechte

Der MCP-Server liest die Policy beim Start und bietet gesperrte Tools gar nicht an. Jeder Aufruf prüft die Policy
erneut: Entzogene Rechte wirken sofort. Neu erteilte Rechte (neue Tools) erst nach einem Neustart des Servers in VS Code.
