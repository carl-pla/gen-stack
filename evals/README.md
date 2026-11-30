# Evals (ADR 14)

Micro-Benchmark für das Plugin. Jeder Fall ist `evals/<fall>/prompt.md` plus `graders/criteria.md` (LLM-Grader).
`claude plugin eval` vergleicht automatisch **mit und ohne Plugin** (Ablation). Das Delta zeigt, ob die Baseline
wirkt.

| Fall | prüft |
|---|---|
| `bug-beweispflicht` | how → why → fix → verify statt Sofort-Fix (ADR 06) |
| `cli-vor-mcp` | CLI statt MCP für lokale Werkzeuge (ADR 03) |
| `trust-curve` | stufenweise Skalierung, Worktrees, Messung (ADR 08) |
| `design-zuerst` | DESIGN.md vor UI-Code (ADR 09) |
| `paper-distiller` | Paper verdichten statt roh laden (ADR 12) |

## Laufen lassen

```bash
claude plugin eval . --runs 1 --no-publish          # schneller Durchlauf, ca. 10 Agent-Läufe
claude plugin eval . --no-publish --max-cost-usd 5  # Standard: 3 Läufe je Fall und Arm
```

Ergebnisse landen in `evals/results/<zeitstempel>/` (nicht versioniert). Eine Baseline, gegen die Änderungen
verglichen werden, wird als `evals/baseline.json` eingecheckt:
`claude plugin eval . --no-publish --json evals/baseline.json`.

## Regeln

- Jede Änderung an Rollen, Skills oder ADRs: Evals laufen lassen und gegen `baseline.json` vergleichen.
- Neuer Fehler im Alltag → neuer Fall hier (Gärtner-Prinzip, ADR 01). Ziel sind 10–15 Fälle aus echten Aufgaben.
- Der Research-Loop (ROADMAP Stufe 3) schlägt Änderungen nur mit Eval-Delta vor.
