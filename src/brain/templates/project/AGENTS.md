# AGENTS.md: {{PROJEKT}}

Verfassung für alle Agents in diesem Repo (Ebene 1 von 3, ADR 02). Rollen stehen in `.agents/roles/`,
harte Guardrails in `.claude/settings.json`, `.githooks/` und `.agents/gate.py`.
Aufgesetzt mit gen-stack am {{DATUM}}. Stack: {{STACK}}.

## Leitregeln
1. **Erst lesen, dann planen, dann ändern.** Fester Loop: Kontext → Plan → Ändern → Gate → höchstens 3
   Korrekturen → Commit oder Eskalation (`/gen-stack:loop`).
2. **Das Gate entscheidet, nicht das Modell.** `python .agents/gate.py --all` muss grün sein.
3. **Bugs nur mit Beweis.** `/gen-stack:how` → `/gen-stack:why` → Fix → `/gen-stack:verify`. Ohne
   `.agents/evidence/<task>/verify.md` gilt der Task als BLOCKED.
4. **Fehler wird Check.** Macht ein Agent einen Fehler zweimal, wird daraus ein Test, eine Lint-Regel oder ein
   Hook, nicht noch ein Satz hier (ADR 01).
5. **CLI vor MCP.** Große Ausgaben vor dem Kontext filtern (`rg`, `--json`, `| tail -40`).
6. **Zustand gehört in Dateien.** Nach jedem Teilschritt `STATE.md` aktualisieren.

## Befehle
Gate (aus `.gen-stack.json`):
{{GATE_LISTE}}

**Fertig heißt:** Gate grün, `STATE.md` aktuell, bei Bugs Verify-Beweis vorhanden, Reviewer ohne blockierende Funde.

## Verbote
- Kein Push, Merge auf `main`, Deploy, Publish und keine Rechteänderung ohne ausdrückliche Freigabe (ADR 07).
- Keine Secrets lesen oder schreiben (`.env`, Schlüssel, Tokens).
- Tests nicht löschen oder abschwächen, Linter-Regeln nicht abschalten, um grün zu werden.
- Nichts löschen, was nicht im Plan steht.

## Karten
- `STATE.md`: aktueller Plan, verifizierte Fakten, Blocker
- `docs/features/`: Feature Maps (wo lebt was, wie wird es geprüft)
- `docs/topologie.md`: Datenflüsse und Vertrauensgrenzen
- `docs/adr/`: Entscheidungen dieses Projekts (die Baseline liegt im gen-stack-Plugin unter `docs/adr/`)
- `DESIGN.md`: verbindliches UI-System (nur bei UI-Projekten)

## Pflege
Unter 80 Zeilen halten. Regeln löschen, sobald ein Check sie abdeckt.
