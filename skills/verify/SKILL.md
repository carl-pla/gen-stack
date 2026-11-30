---
name: verify
description: Belegt einen Fix, indem dieselbe Reproduktion aus /gen-stack:how erneut läuft und jetzt grün ist, plus Gate-Ausgabe. Schreibt .agents/evidence/<task>/verify.md. Ohne diesen Beweis bleibt der Task BLOCKED und git merge wird blockiert. Verwenden bei /gen-stack:verify, "ist es behoben", "prüf den fix".
argument-hint: "<task>"
---

# /verify: Beweis (ADR 06, ADR 10)

Task: $ARGUMENTS

1. `.agents/evidence/<task>/repro.md` lesen und **exakt denselben** Befehl, Test oder Playwright-Schritt erneut
   ausführen. Nichts an der Reproduktion anpassen, damit sie grün wird.
2. `python scripts/gate.py --all` ausführen.
3. Bei UI: denselben Screenshot erneut erzeugen und vorher und nachher vergleichen (PNG mit Read ansehen).
   Nur die betroffene Ansicht, keine Serien.
4. Beides grün: `.agents/evidence/<task>/verify.md` schreiben:
   ```
   # <task>: Verifikation
   Datum: … · Commit: <git rev-parse --short HEAD>
   ## Reproduktion erneut
   <Befehl + gekürzte Ausgabe, jetzt grün>
   ## Gate
   <Ausgabe von scripts/gate.py>
   ## Regressionstest
   <Pfad des Tests, der den Fehler künftig fängt>
   ```
5. Eines rot: **kein** verify.md. Task bleibt BLOCKED, zurück zu `/gen-stack:why`.
6. `STATE.md`: Status = verifiziert oder BLOCKED, mit Grund.

Eine Zusammenfassung ersetzt keinen Beweis. Nur echte Ausgaben zitieren.
