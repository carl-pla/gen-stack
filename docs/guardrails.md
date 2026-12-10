# Guardrails: was der Agent darf

Eine Datei regelt alles: `policy.toml`, **außerhalb des Vaults**, damit der Agent seine eigenen Regeln nicht umschreibt.

| System | Ort |
|---|---|
| Windows | `%APPDATA%\gen-stack\policy.toml` |
| macOS/Linux | `~/.config/gen-stack/policy.toml` |
| Override | Umgebungsvariable `BRAIN_POLICY` |

Anlegen per `/gen-stack:setup` oder `brain policy init …`, ändern per `/gen-stack:setup rechte`,
`brain policy init --edit …` oder von Hand. **Danach immer `brain policy apply`** und Claude Code neu starten.

## Beispiel

```toml
vault = "C:/Users/<id>/2brain"
sandbox = "auto"            # auto | an | aus  (Claude-Code-Sandbox; auto = an außer unter Windows)

[lesen]
gesperrt = ["Passwörter", "02_Bereiche/Privat", "05_Journal"]   # Passwörter ist immer gesperrt

[schreiben]
modus = "inbox"             # aus | inbox | einsortieren | voll
rueckfrage = true           # move/set und Bearbeiten nur nach Rückfrage

[web]
erlaubt = false

[m365]
aktiv = false
tenant_id = ""
client_id = ""
mail = "lesen"              # aus | lesen
teams = "lesen"             # aus | lesen
max_tage = 30
senden = false              # reserviert, nicht implementiert
```

## Schreibmodi

| Modus | Darf | Gesperrt |
|---|---|---|
| `aus` | lesen (`brain search/read/related`), M365 lesen | jede Änderung |
| `inbox` | + neue Notizen in `00_Inbox/` (`brain inbox add`, `brain m365 … pull`) | Verschieben, Bearbeiten |
| `einsortieren` | + Inbox-Notizen verschieben, fehlende Frontmatter-Felder ergänzen (`brain move/set --apply`) | bestehende Notizen bearbeiten |
| `voll` | + bestehende Notizen mit den Datei-Tools bearbeiten (Rückfrage, `vault_checks` nach jeder Änderung) | löschen |

**Löschen ist in keinem Modus möglich.** Die CLI kennt keinen Löschbefehl, verschiebt nur aus der Inbox und
überschreibt nie bestehende Dateien.

## Drei Schichten

1. **Im Code (hart).** `brain` und `brain mcp` lesen die Policy bei jedem Aufruf. Gesperrte Ordner werden weder
   gelistet noch gelesen; verbotene Schreibaktionen enden mit Exit 2 und `Gesperrt durch Policy`. Gilt für jeden
   Client: Claude Code, Copilot, Skripte. Abgesichert durch `tests/test_policy.py` und `tests/test_readonly.py`.
2. **In Claude Code (erzeugt).** `brain policy apply` schreibt `permissions` (allow/ask/deny), `env.BRAIN_PATH` und
   ggf. die Sandbox nach `<vault>/.claude/settings.local.json` (mit `--global` nach `~/.claude/settings.json`).
   Fremde Regeln (z. B. Firmen-Vorgaben) bleiben erhalten, vorher wird ein Backup angelegt.
   - Datei-Tools im Vault: `deny Edit(<vault>/**)` (in `voll`: `ask`), gesperrte Ordner zusätzlich `deny Read(…)`.
   - `deny Edit(<policy.toml>)` und `ask` für `brain policy init/apply`: Rechte ändern geht nie ohne den User.
   - Ohne Web-Freigabe: `deny WebFetch`, `deny WebSearch`.
3. **In den Instruktionen (Text).** `AGENTS.md` und `.github/copilot-instructions.md` im Vault bekommen den
   Abschnitt „Deine Rechte“. Er dient der Orientierung, durchgesetzt wird in 1 und 2.

## VS Code / Copilot

Copilot liest keine Claude-Settings. Dort schützen Schicht 1 (der MCP-Server bietet gesperrte Tools gar nicht an
und prüft bei jedem Aufruf erneut) und die Vault-Einstellung `chat.tools.autoApprove: false` (jeder Tool-Aufruf
braucht eine Bestätigung). Siehe `docs/copilot.md`.

Rollen sind eine zusätzliche Ablaufgrenze: Der Promptkopf `agent: <rolle>` bzw. die Claude-Code-Pluginrolle wählt
den passenden Arbeitsablauf, aber keine Rolle erweitert die persönliche Policy. Gesperrte Tools oder
Schreibmodi werden weiterhin nur durch die Policy und den MCP-Server bzw. die CLI zugelassen.

## Grenzen

- Die Sandbox der Claude-Code-CLI gibt es nur auf macOS, Linux und WSL. Unter Windows bleibt sie aus (`sandbox = "auto"`),
  dort schützen die Rechte-Regeln und die CLI.
- Shell-Befehle außerhalb von `brain` (z. B. `echo > Datei`) fängt nur die Sandbox oder die Rückfrage von Claude Code ab.
  Deshalb keine pauschalen `Bash(*)`-Freigaben eintragen.
