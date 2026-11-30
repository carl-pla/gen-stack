# ADR-01: Enforcement-Trichter (Gärtner-Prinzip)

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Regeln in Prosa werden von Agents vergessen oder umgangen. Je härter eine Regel durchgesetzt wird, desto verlässlicher gilt sie.

## Entscheidung
Regeln stehen auf einer von fünf Ebenen, von weich nach hart:
5. Style Guide / `AGENTS.md`
4. Skills (on demand)
3. Review-Regeln (Reviewer-Agent, Review-Checklisten)
2. Linter, Typprüfung, Tests, CI
1. Architektur: Typen und Modulgrenzen, die falsche Zustände unmöglich machen

Macht ein Agent einen Fehler, wird nicht nur der Code korrigiert. Die Regel wandert mindestens eine Ebene härter.

## Konsequenzen
Jede Korrektur erzeugt Arbeit am Harness (Test, Lint-Regel, Skill). `AGENTS.md` bleibt kurz, weil Regeln daraus verschwinden, sobald ein Check sie abdeckt.

## Durchgesetzt durch
Skill `reflect` (schlägt die Eskalation vor), Leitregel 2 in `AGENTS.md`.
