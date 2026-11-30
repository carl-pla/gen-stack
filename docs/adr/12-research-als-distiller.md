# ADR-12: Research als Distiller

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Paper im Coding-Loop kosten viele Tokens bei wenig Nutzen.

## Entscheidung
Paper, RFCs und Dokus werden nie direkt im Coding-Loop gelesen. Ein Distiller-Agent (günstiges Modell, z. B. Haiku) verdichtet sie asynchron zu einer `DOMAIN_SPEC.md` mit höchstens 2 Seiten: Algorithmen, Formeln, Edge Cases, Entscheidungen.
Später (Stufe 3) holt ein geplanter CI-Job neue arXiv-Paper, filtert sie gegen diese ADRs und testet Hypothesen gegen die Eval-Baseline. Das Ergebnis ist ein Merge Request, der nie automatisch gemergt wird.

## Konsequenzen
Coding-Agents lesen nur die Spec. Der Distiller schreibt nur die Spec.

## Durchgesetzt durch
Rolle `distiller`, ROADMAP Stufe 3.
