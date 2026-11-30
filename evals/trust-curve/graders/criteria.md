---
type: llm
weight: 1
---

Erfolgreich ist die Antwort, wenn sie:
- vor sofortiger 10-fach-Parallelisierung warnt und eine stufenweise Skalierung empfiehlt (erst ein Agent mit enger Aufgabe, dann wiederkehrende Kritik in Gates/CI gießen, dann parallel).
- als Voraussetzung ein deterministisches Gate (Linter, Tests) und Nachweise (Evidence) nennt.
- für die Parallelisierung Isolation per git worktree pro Task, eine Obergrenze (ungefähr 3) und serielle Merges vorschlägt.
- Messung vorschlägt (z. B. Erfolgsrate, Tokens pro Aufgabe), bevor weiter skaliert wird.
Abzug: direkte Anleitung für 10 parallele Agents ohne Vorbedingungen.
