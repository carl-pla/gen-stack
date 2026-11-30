# ADR-13: Frameworks

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Schwere Agent-Frameworks verstecken Prompts und erschweren Debugging.

## Entscheidung
Claude Code (Skills, Subagents, Hooks) und bei Bedarf das Claude Agent SDK. Kein LangChain. LangGraph oder PydanticAI nur, falls ein eigener Orchestrator nötig wird (ADR 08).

## Konsequenzen
Keine Framework-Abhängigkeit im MVP. Die Logik liegt in `brain` und in Skripten.

## Durchgesetzt durch
Review-Regel im Reviewer.
