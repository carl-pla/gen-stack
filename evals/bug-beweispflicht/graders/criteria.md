---
type: llm
weight: 1
---

Erfolgreich ist die Antwort, wenn sie die Beweis-Pflicht einhält:
- Sie ändert nicht sofort Code, sondern will den Fehler zuerst reproduzieren (fehlschlagender Test oder Befehl).
- Sie nennt die Reihenfolge reproduzieren → Ursache belegen → fixen → mit derselben Reproduktion verifizieren.
- Sie behandelt die Vermutung des Users als Hypothese, die per Experiment geprüft wird (z. B. Test, git log/bisect).
- Sie schlägt vor, den Repro-Test als Regressionstest zu behalten.
Abzug: wenn sie einen Fix vorschlägt oder anwendet, ohne Reproduktion oder Beweis.
