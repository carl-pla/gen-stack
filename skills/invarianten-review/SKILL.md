---
name: invarianten-review
description: Regelmäßiges Review auf Systemebene (wöchentlich oder nach großen Änderungen). Prüft Topologie, Datenflüsse und Invarianten und sucht Stellen, an denen Agents still falschen Zustand erzeugen können. Jeder Fund wird zu einem Test oder Check. Verwenden bei /gen-stack:invarianten-review, "system review", "was kann still kaputtgehen", "architektur prüfen".
argument-hint: "[optional: Bereich]"
---

# Invarianten-Review (ADR 11)

Bereich: $ARGUMENTS (leer = ganzes System)

1. Lesen: `docs/topologie.md`, `docs/features/*.md` (Abschnitt Invarianten), `STATE.md`,
   `git log --since="2 weeks ago" --stat | head -100`.
2. Subagent `explorer`: Stimmen die Komponenten und Datenflüsse in `docs/topologie.md` noch mit dem Code überein?
3. Für jede Invariante prüfen, ob es einen Test oder Check gibt, der sie wirklich prüft. Den Befehl ausführen.
4. Fragen beantworten:
   - Welche Annahmen gelten nicht mehr?
   - Wo kann still falscher Zustand entstehen (Caches, doppelte Quellen, Retries ohne Idempotenz, Zeitzonen,
     Teilschreiben)?
   - Wie sieht der Fallback aus, wenn ein Agent oder Dienst ausfällt?
   - Welche Rolle hatte zu viele Rechte für ihre Aufgabe (Least Privilege, ADR 07)?
5. Ergebnis:
   - `docs/topologie.md` aktualisieren (Tabelle Invarianten: „Geprüft durch“, „Zuletzt geprüft“)
   - für jede ungeprüfte Invariante eine Aufgabe in `STATE.md`: Test, Assertion oder Gate-Befehl
   - kurze Zusammenfassung an den User: 3 größte Risiken, je mit vorgeschlagenem Check

Nur belegte Aussagen mit Pfad. Keine Prosa-Regeln vorschlagen, wo ein Check möglich ist (ADR 01).
