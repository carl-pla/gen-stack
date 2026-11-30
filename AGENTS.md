# AGENTS.md – gen-stack (Entwicklung)

Universelles Agent-Setup: Projekt-Baseline für Software-Repos und ein persönliches 2brain (Obsidian-Vault) mit
`brain`-CLI, Guardrails, Outlook/Teams, MCP-Hülle und Claude-Code-Plugin. Diese Datei gilt für die Arbeit
**an diesem Repo**. Die Regeln für einen Vault stehen in `src/brain/templates/vault/AGENTS.md`, die für Projekte in
`src/brain/templates/project/AGENTS.md`. Die verbindliche Architektur steht in `docs/adr/`.

Antworten und Commit-Messages auf Deutsch, kurz.

## Leitregel

1. **Wiederholung wird Skript.** Passiert etwas zum zweiten Mal von Hand, schreib einen CLI-Befehl.
2. **Fehler wird Test oder Lint-Regel**, nicht noch ein Satz in dieser Datei.
3. **CLI vor MCP.** MCP nur als dünne Hülle um dieselben Funktionen (`mcp_server.py`).
4. **Modell nur für Urteile.** Was deterministisch in Code passt, gehört in Code.
5. **Guardrails im Code.** Jede neue Schreib- oder Fremdzugriffs-Aktion fragt `policy.require()` und bekommt
   einen Eintrag in `policy.claude_settings()` und einen Test.

## Befehle

```bash
uv sync                      # Umgebung
uv run pytest -q             # Tests
uv run ruff check            # Lint
uv run ruff format --check   # Formatierung (ohne --check: formatieren)
uv run brain --help          # CLI
claude plugin validate .     # Plugin-Manifest
```

**Fertig heißt:** Tests und ruff grün. Neuer Befehl oder neues Verhalten ⇒ neuer Test.
Version in `pyproject.toml` und `.claude-plugin/plugin.json` gemeinsam erhöhen.

## Aufbau

| Modul | Rolle | Schreibt? |
|---|---|---|
| `vault.py` | lesen, Index, Suche, Policy-Sperren beim Listen | nie |
| `inbox.py` | neue Inbox-Dateien (exklusiv, nie überschreiben) | ja |
| `sort.py` | `move`/`set`, nur mit `apply` | ja |
| `policy.py` | Policy laden/prüfen, Rechte für Claude/VS Code/Text erzeugen | nie |
| `setup.py` | Vorlagen (Vault, Projekt), erzeugte Dateien, `policy.toml`, Settings, Rechte | ja (außerhalb Notizen) |
| `project.py` | Projekt-Baseline: Stack erkennen, Vorlage planen, `doctor` | nur über `setup` |
| `roles.py` | Rollen parsen, für Claude Code/Copilot rendern | nur über `setup.write_generated` |
| `roles/*.md` | Rollen-Quellen (`kontext: projekt` → Vorlage, `plugin` → `agents/` per `scripts/sync_agents.py`) | – |
| `cli.py`, `cli_extra.py`, `cli_project.py` | Argumente → Funktionen | nie |
| `m365/` | Graph-Client (urllib), Auth (MSAL), Mail, Teams, Render, Pull | nur über `inbox.add`; `auth.py` nur Token-Cache-Ordner |
| `mcp_server.py` | Tools je nach Policy | nur über `inbox.add` |

`tests/test_readonly.py` prüft per AST, dass nur die erlaubten Module Schreibaufrufe enthalten.

## Regeln

- Nie überschreiben, nie löschen. Keine Löschfunktion einbauen.
- `Passwörter/` wird nie gelesen. Gesperrte Ordner aus der Policy ebenso.
- Tests laufen nur gegen den Fixture-Vault (`tests/conftest.py`) und eine Test-Policy, nie gegen echte Daten.
  M365 nur gegen den Fake-Graph in `tests/test_m365.py`, nie gegen das Netz.
- Keine persönlichen Daten, Namen, Tenant- oder Client-IDs ins Repo.
- Dateien in Cloud-Ordnern können Platzhalter sein. Lesefehler melden, nicht abstürzen.

## Pflege

Unter 100 Zeilen halten. Regeln löschen, sobald ein Test sie abdeckt.
