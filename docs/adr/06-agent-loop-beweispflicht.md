# ADR-06: Fester Agent-Loop und Beweis-Pflicht

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Agents behaupten Erfolg, ohne ihn zu belegen. Ein fester Ablauf macht Ergebnisse prüfbar.

## Entscheidung
Loop: Kontext lesen (nur lesen) → Plan (Dateien, Tests) → Ändern → **deterministisches Gate** (Linter, Typen, Tests, kein LLM-Urteil) → bei Fehler höchstens 3 Selbstkorrekturen mit der exakten Fehlermeldung → Commit oder Eskalation an den Menschen.

Bugs: `/how` (reproduzieren, Failure Evidence) → `/why` (Root Cause) → Fix → `/verify` (dieselbe Reproduktion, jetzt grün). Ohne Verify-Beweis gilt der Task als **BLOCKED**.

## Konsequenzen
Evidence liegt in `.agents/evidence/<task>/` (`repro.md`, `verify.md`), ab Stufe 1b in SQLite. Merges ohne Verify-Beweis werden blockiert.

## Durchgesetzt durch
Skills `loop`, `how`, `why`, `verify`. Hook: `.agents/gate.py` vor `git commit` und `git merge`.
