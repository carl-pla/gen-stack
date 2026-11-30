# ADR-14: Evals als Grundlage für Änderungen

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Ohne Messung lässt sich nicht sagen, ob eine Änderung am Setup (Prompt, Rolle, Paper-Idee) hilft.

## Entscheidung
Ein Micro-Benchmark aus echten Aufgaben (Start mit 5, Ziel 10–15) in `evals/` für `claude plugin eval`. Gemessen werden:
- Erfolgsrate (Pass@1)
- Tokens und Kosten pro Aufgabe
- Durchläufe bis zum grünen Gate

Der Vergleich mit und ohne Plugin läuft automatisch (Ablation).

## Konsequenzen
Jede Änderung an Rollen, Skills oder Templates wird gegen die Baseline (`evals/results/`) verglichen. Der Research-Loop (ADR 12) darf nur mit Messung vorschlagen.

## Durchgesetzt durch
`evals/`, CI-Job (manuell auslösbar).
