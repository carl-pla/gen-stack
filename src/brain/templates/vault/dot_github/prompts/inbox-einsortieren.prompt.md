---
mode: agent
agent: inbox-kurator
description: Rohnotizen aus 00_Inbox/ einsortieren (Trockenlauf, dann nach OK)
---
Sortiere meine Inbox nach den Regeln in `AGENTS.md` ein.

1. `brain policy show` ausführen: Ist Einsortieren erlaubt? Wenn nicht, sagen, welche Einstellung fehlt, und aufhören.
2. Inbox auflisten: `brain search "" --folder 00_Inbox`. Jede Notiz mit `brain read` lesen.
3. Pro Notiz Zielordner und Frontmatter vorschlagen (ähnliche Notizen über `brain search` / `brain related` finden,
   `## Eigene Zuordnungen` in AGENTS.md beachten).
4. Als Trockenlauf zeigen: erst `brain set "<notiz>" type=… up="[[…]]"`, dann `brain move "<notiz>" "<ordner>"`.
5. Erst nach meinem OK dieselben Befehle mit `--apply`. Nie auf Verdacht verschieben, nie löschen.
6. Ergänzungen an bestehenden Notizen (Backlinks, Gesprächsnotizen) nur als Liste vorschlagen, außer der Modus ist `voll`.
7. Auto-Lauf (nur wenn ausdrücklich beauftragt): nur Trockenlauf, nie `--apply`; alles als eine Notiz `Vorschlag YYYY-MM-DD`
   per `brain inbox add` ablegen. Eine vorhandene Vorschlagsnotiz zuerst prüfen und nach meinem OK ausführen.
