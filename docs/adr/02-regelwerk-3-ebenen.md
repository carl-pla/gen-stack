# ADR-02: Regelwerk in drei Ebenen

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Ein einziges großes Regeldokument überlädt jeden Agent mit Regeln, die für seine Rolle irrelevant sind.

## Entscheidung
- `AGENTS.md` im Repo-Root: Verfassung, Verbote, Befehle, Definition of Done. Gilt für alle. `CLAUDE.md` ist nur `@AGENTS.md`.
- `.agents/roles/*.md`: eine Datei je Rolle mit Auftrag, erlaubten Tools, Modell, Ordner-Scope und Ausgabeformat. **Tool-neutrale Quelle.** `brain roles apply` erzeugt daraus `.claude/agents/*.md` (Claude Code) und `.github/agents/*.agent.md` (Copilot).
- Harte Guardrails: Permissions (`.claude/settings.json`), Hooks, Pre-Commit, Linter.

## Konsequenzen
Rollen werden nur in `.agents/roles/` bearbeitet. Die erzeugten Dateien tragen einen Generiert-Hinweis und werden bei `roles apply` ersetzt.

## Durchgesetzt durch
`brain roles apply`, `brain project doctor` (prüft, ob die erzeugten Dateien zur Quelle passen).
