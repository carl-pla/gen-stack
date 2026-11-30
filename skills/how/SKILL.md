---
name: how
description: Reproduziert einen Bug, bevor irgendetwas geändert wird, und legt ein Failure Evidence Bundle an (.agents/evidence/<task>/repro.md). Erster Schritt der Beweis-Pflicht (how → why → fix → verify). Verwenden bei /gen-stack:how, "bug", "fehler", "geht nicht", "funktioniert nicht mehr".
argument-hint: "<fehlerbeschreibung>"
---

# /how: reproduzieren (ADR 06)

Fehler: $ARGUMENTS

**Kein Fix in diesem Schritt.** Ziel ist eine laufende, wiederholbare Reproduktion.

1. Task-Kürzel festlegen, z. B. `bug-login-timeout`. Ordner `.agents/evidence/<task>/`.
2. Kleinste Reproduktion finden, in dieser Reihenfolge:
   1. ein fehlschlagender Test (bevorzugt, er wird später zum Regressionstest)
   2. ein Befehl oder Skript
   3. bei UI: Playwright-Schritt mit Screenshot der betroffenen Ansicht
3. Ausführen und zeigen, dass der Fehler auftritt. Ausgabe auf das Relevante kürzen (`| tail -40`).
4. `.agents/evidence/<task>/repro.md` schreiben:
   ```
   # <task>: Reproduktion
   Datum: … · Commit: <git rev-parse --short HEAD>
   ## Befehl
   ## Erwartet
   ## Tatsächlich (gekürzte Ausgabe)
   ## Umgebung (nur was relevant ist)
   ```
5. `STATE.md`: Aufgabe = `<task>`, Status = reproduziert.

Lässt sich der Fehler nicht reproduzieren: das genau so festhalten, mit den Versuchen, und den User nach mehr
Informationen fragen. Nicht auf Verdacht fixen.

Weiter mit `/gen-stack:why <task>`.
