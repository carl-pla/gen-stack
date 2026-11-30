---
name: why
description: Ermittelt die Root Cause eines reproduzierten Bugs mit Datei und Zeile und schreibt .agents/evidence/<task>/why.md. Zweiter Schritt der Beweis-Pflicht, nur nach /gen-stack:how. Verwenden bei /gen-stack:why, "warum passiert das", "ursache finden".
argument-hint: "<task>"
---

# /why: Ursache (ADR 06)

Task: $ARGUMENTS

1. `.agents/evidence/<task>/repro.md` lesen. Fehlt sie: zuerst `/gen-stack:how`.
2. Hypothesen bilden (höchstens 3) und **jede mit einem Experiment prüfen**: Log-Ausgabe, gezielter Test,
   `git log -L`, `git bisect run <repro-befehl>`. Kein Urteil ohne Experiment.
3. Root Cause festhalten, nicht das Symptom. Frage dabei: Warum hat kein Test oder Check das verhindert?
4. `.agents/evidence/<task>/why.md`:
   ```
   # <task>: Ursache
   ## Root Cause
   <Datei:Zeile, 2–3 Sätze>
   ## Belege
   <Experimente und Ergebnisse>
   ## Warum nicht früher erkannt
   <fehlender Test, fehlende Typprüfung …>
   ## Fix-Vorschlag
   <kleinste Änderung + Regressionstest>
   ## Härter machen (ADR 01)
   <welcher Check verhindert die ganze Fehlerklasse>
   ```
5. Fix über `/gen-stack:loop` oder direkt, wenn er klein ist. Der Repro-Test wird zum Regressionstest.

Weiter nach dem Fix mit `/gen-stack:verify <task>`.
