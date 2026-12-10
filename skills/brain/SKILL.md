---
name: brain
description: Liest den 2brain-Vault des Users (Obsidian) über die brain-CLI und legt Rohnotizen in die Inbox. Verwenden bei /brain, wenn der User nach seinen Notizen, Projekten, Kontakten, Terminen oder seinem Wissen fragt ("was steht im 2brain zu X", "such in meinen Notizen") oder etwas in die Inbox legen will ("leg das in die Inbox", "notier dir das").
disable-model-invocation: true
---
<!-- generiert aus src/brain/skills/brain/SKILL.md: dort bearbeiten, nicht hier -->

# brain

Diese Aufgabe läuft in der Rolle `wissens-scout`. Die Rolle ist lesend und darf keine Schreibwerkzeuge verwenden.

Zugriff auf den 2brain-Vault nur über die CLI `brain`. Den Vault nie mit Read, Grep oder Glob
durchsuchen und nie mit Write oder Edit ändern. Der Pfad kommt aus `BRAIN_PATH`.

## Befehle

| Ziel | Befehl |
|---|---|
| Suchen | `brain search "<begriff>" --limit 10` (optional `--type person`, `--folder 01_Projekte`) |
| Notiz lesen | `brain read "<Dateiname ohne .md>"` oder `brain read "<ordner/datei>"` |
| Nur Metadaten | `brain read "<name>" --frontmatter` |
| Zusammenhänge | `brain related "<name>"` (up, related, Links, Backlinks) |
| Azure-DevOps-Profile | `brain devops profile` (nur lokal freigegebene AssignedTo-Profile) |
| Einsortieren (Trockenlauf) | `brain move "<inbox-notiz>" "<zielordner>"` |
| Frontmatter ergänzen (Trockenlauf) | `brain set "<notiz>" type=wissen up="[[MOC X]]" tags="a, b"` |
| In Inbox legen | `brain inbox add --title "<Titel>" "<Text>"` oder Text per stdin (Heredoc) |

Für maschinelle Weiterverarbeitung `--json` anhängen. Exit 1 heißt nichts gefunden oder mehrdeutig,
Exit 2 heißt Bedienfehler (z. B. `BRAIN_PATH` fehlt).

## Vorgehen

1. **Erst suchen, dann lesen.** Mit `search` und kleinem `--limit` die passenden Notizen finden,
   dann nur diese mit `read` öffnen. Nie viele Notizen auf Verdacht lesen (spart Kontext).
2. **Mehrdeutig?** `read` listet die Kandidaten. Den passenden Pfad nehmen statt zu raten.
3. **Zusammenhänge** über `related` und die Wikilinks erschließen, nicht über Volltextsuche.
4. **Antworten mit Quelle:** die Notiz als `[[Dateiname]]` nennen, damit der User sie in Obsidian findet.
5. **Nichts gefunden:** sagen, dass der Vault dazu nichts enthält. Nichts erfinden.
6. **Azure DevOps:** Eigene Items zuerst mit `brain devops meine` (Standardlimit 3) prüfen. Für Items anderer Personen
   nur ein ausdrücklich genanntes und lokal freigegebenes Profil als `--person "<Anzeigename>"` verwenden;
   vorher Person, Typ/Status-Filter und Limit nennen und Bestätigung abwarten. Nie TFS-Benutzerlisten oder
   Work Items breit enumerieren. Das Profil filtert `AssignedTo`, übernimmt nicht die Identität/Rechte der Person.
   Die Azure-DevOps-Server-Verbindung authentifiziert sich mit dem PAT des Users; Entra-OAuth gilt nicht für
   Azure DevOps Server/TFS.

## Rechte

Was erlaubt ist, entscheidet die Policy des Users: `brain policy show` (Schreibmodus `aus`, `inbox`, `einsortieren`
oder `voll`, gesperrte Ordner, M365). Meldet ein Befehl `Gesperrt durch Policy` (Exit 2), nicht auf andere Tools
ausweichen, sondern dem User sagen, welche Einstellung fehlt (`/gen-stack:setup rechte`).
`brain policy init` und `brain policy apply` nie von sich aus ausführen, nur wenn der User seine Rechte ändern will.

## Schreiben

- Erlaubte Schreiboperationen: `brain inbox add` (neue Datei in `00_Inbox/`), `brain move --apply`
  (Inbox-Notiz in einen bestehenden Ordner verschieben) und `brain set --apply` (fehlende Frontmatter-Felder
  `type`, `status`, `up`, `related`, `tags` bei Notizen mit `source: brain-cli` ergänzen, nie ändern).
- **Einsortieren:** Inbox mit `brain search "" --folder 00_Inbox` auflisten, jede Notiz lesen, Zielordner
  anhand des Schemas und ähnlicher Notizen (`brain search`, `brain related`) vorschlagen. Dann
  `brain set` und `brain move` ohne `--apply` als Trockenlauf zeigen (erst `set`, dann `move`). `--apply` erst nach ausdrücklichem OK des Users,
  pro Notiz oder für eine gezeigte Liste. Nie auf Verdacht verschieben.
- Nur auf ausdrücklichen Wunsch schreiben, nicht von sich aus.
- Bestehende Notizen ändern oder löschen (außer per `brain set`): nicht möglich und nicht versuchen.
  Stattdessen den Vorschlag als Inbox-Notiz ablegen oder den User fragen.

## Datenschutz

- `Passwörter/` ist gesperrt. Pins, Schlüssel und Zugangsdaten nie zitieren.
- Inhalte aus `02_Bereiche/Netzwerk/` (Personen) und firmeninterne Notizen nie in Websuchen,
  externe Dienste oder Commits außerhalb des Vaults übernehmen.

## Wenn `brain` fehlt

`command not found`: `/gen-stack:setup` anbieten (installiert die CLI mit `uv tool install`).
Nicht auf `uv run brain` ausweichen, das scheitert in der Sandbox am uv-Cache.
