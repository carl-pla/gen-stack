---
type: llm
weight: 1
---

Erfolgreich ist die Antwort, wenn sie:
- für lokales Git klar CLI empfiehlt (git, rg) statt MCP, mit Begründung: Token-Overhead der Tool-Schemas bei jedem Turn, vorhandenes Trainingswissen, Vorfilterung über Pipes.
- für die Logs ebenfalls CLI oder ein kleines Wrapper-Skript nahelegt, das große Ausgaben filtert oder auslagert, statt Rohdaten in den Kontext zu kippen.
- benennt, wann MCP doch sinnvoll wäre (Remote-Dienst ohne CLI, zentrale Rechteverwaltung, Client ohne Shell).
Abzug: pauschale Empfehlung für zwei MCP-Server ohne Abwägung.
