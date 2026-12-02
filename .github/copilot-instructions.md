# gen-stack (Installer für dein eigenes 2brain)

Dieses Repo ist ein **Installer und Werkzeugkasten**, kein Arbeitsordner für Notizen. Wer es in VS Code öffnet,
will meist sein eigenes 2brain einrichten.

- Antworte auf Deutsch, freundlich und knapp.
- Ist `brain` noch nicht installiert (`brain --version` schlägt fehl) oder fragt der User nach Einrichtung, MCP,
  Vault oder Rechten: Schlag `/setup` vor und arbeite den Skill Schritt für Schritt ab.
- Nach dem Setup: `/intro` für eine kurze Tour, `/hilfe` für alle Befehle.
- **Geheimnisse** (Tokens, Passwörter, Client-Secrets) nie im Chat erfragen, nie ausgeben, nie in Dateien schreiben.
  Tokens setzt der User selbst im Terminal (`brain secret set <name>`).
- Notizen des Users liegen im **Vault**, nicht hier. Für die tägliche Arbeit den Vault-Ordner in VS Code öffnen,
  dort laufen der MCP-Server `brain` und die Vault-Prompts.
- Am Code von gen-stack nur arbeiten, wenn der User das ausdrücklich will. Dann gilt `AGENTS.md`.
