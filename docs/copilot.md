# GitHub Copilot in VS Code

gen-stack funktioniert auch ohne Claude Code: Der Vault bringt alles mit, was Copilot (Agent Mode) braucht.

| Datei im Vault | Wofür |
|---|---|
| `AGENTS.md` | Regeln für alle Agents (Copilot liest sie mit `chat.useAgentsMdFile`) |
| `.github/copilot-instructions.md` | Kurzfassung + Abschnitt „Deine Rechte“ (von `brain policy apply` erzeugt) |
| `.github/prompts/*.prompt.md` | `/fragen`, `/inbox-einsortieren`, `/m365-abholen` im Copilot-Chat |
| `.vscode/mcp.json` | MCP-Server `brain` (von `brain policy apply` erzeugt, nicht im Git) |
| `.vscode/settings.json` | `chat.tools.autoApprove: false`: jeder Tool-Aufruf braucht ein OK |

## Einrichten

1. `brain` installieren und `brain policy apply` ausführen (siehe README).
2. Vault-Ordner in VS Code öffnen. In `.vscode/mcp.json` auf **Start** über dem Server `brain` klicken
   (oder Befehl „MCP: List Servers“).
3. Copilot-Chat im **Agent**-Modus öffnen. Die Tools `search`, `read`, `related`, `rights` und je nach Policy
   `inbox_add`, `m365_mail_list`, `m365_mail_read`, `m365_teams_chats`, `m365_teams_messages` stehen bereit.
4. Für Outlook/Teams vorher einmal im Terminal `brain m365 login`.

## Beispiele

- „Was steht in meinem Vault zu Projekt X? Nenn die Quellen.“
- „Welche Mails von Anna aus dieser Woche betreffen das Budget?“
- `/m365-abholen` → Auswahl bestätigen → `/inbox-einsortieren`

## Rechte

Der MCP-Server liest die Policy beim Start und bietet gesperrte Tools gar nicht an. Jeder Aufruf prüft die Policy
erneut: Entzogene Rechte wirken sofort. Neu erteilte Rechte (neue Tools) erst nach einem Neustart des Servers in VS Code.
