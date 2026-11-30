# ADR-08: Trust Curve und native Orchestrierung

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Zu früh parallelisierte Agents vervielfachen Fehler statt Durchsatz.

## Entscheidung
Skalierung in Stufen:
1. Ein Agent, eine enge Aufgabe, manuelle Prüfung.
2. Wiederkehrende Kritik wird zu Gates und Checks.
3. Erst dann parallel: Worktree pro Task, höchstens 3 gleichzeitig, Merges seriell mit `--no-ff`, Worktree danach entfernen.

Orchestriert wird **mit Claude Code nativ** (Subagents, Worktree-Isolation, Hooks). Ein eigener Orchestrator (Python, asyncio) kommt frühestens, wenn das nativ nachweislich nicht reicht.

## Konsequenzen
Kein eigener Agent-Pool im MVP. Die Rollen sind auf saubere Übergaben ausgelegt, damit Parallelität später ohne Umbau möglich ist.

## Durchgesetzt durch
ROADMAP Stufe 2, Evals (ADR 14) als Nachweis vor dem Skalieren.
