---
name: loop
description: Arbeitet eine Aufgabe im festen Agent-Loop ab (Kontext → Plan → Ändern → deterministisches Gate → höchstens 3 Korrekturen → Commit oder Eskalation) mit den Rollen explorer, planner, implementer und reviewer. Verwenden bei /gen-stack:loop, "setz das um", Features und Refactorings in Projekten mit .gen-stack.json (kind project).
argument-hint: "<aufgabe>"
---

# Agent-Loop (ADR 06)

Aufgabe: $ARGUMENTS

Voraussetzung: `.gen-stack.json` mit `"kind": "project"`. Fehlt sie, zuerst `/gen-stack:projekt` anbieten.
Ist die Aufgabe ein Bug, nicht hier weiter, sondern mit `/gen-stack:how` beginnen.

1. **Kontext** (Subagent `explorer`): betroffene Stellen, Tests, Lücken. Nur die Kurzfassung behalten.
2. **Plan** (Subagent `planner`): Ziel, Dateien, Schritte, Gate, Risiken, „Freigabe nötig?“.
   Plan dem User zeigen. Bei „Freigabe nötig: ja“ oder mehr als ca. 8 Schritten: auf OK warten.
3. **Ändern** (Subagent `implementer`): bekommt den Plan wörtlich. Der Implementer lässt
   `python .agents/gate.py --all` laufen und korrigiert höchstens dreimal.
4. **Gate prüfen:** Das Ergebnis von `.agents/gate.py` zählt, nicht die Zusammenfassung des Implementers.
   Rot nach 3 Versuchen: stoppen, `STATE.md` aktualisieren, dem User die letzte Gate-Ausgabe zeigen.
5. **Review** (Subagent `reviewer`): bei „ändern“ zurück zu 3 (zählt als Versuch). Bei „freigeben“ weiter.
6. **Checkpoint:** `STATE.md` aktualisieren. Neue Erkenntnisse über Features in `docs/features/`.
7. **Commit** vorschlagen (Message auf Deutsch, kurz). Der Git-Hook lässt das Gate erneut laufen.
   Push oder Merge nur nach ausdrücklicher Freigabe.
8. **Härter machen:** Schlägt der Reviewer unter „Härter machen“ etwas vor, als nächste Aufgabe in `STATE.md` notieren.

Regeln: Subagents bekommen nur, was sie brauchen (Plan, Pfade), nicht den ganzen Verlauf. Große Ausgaben filtern.
Erst wenn dieser Loop zuverlässig grün liefert, parallelisieren (ADR 08).
