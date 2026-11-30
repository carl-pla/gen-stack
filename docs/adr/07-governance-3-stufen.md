# ADR-07: Governance in drei Stufen

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Mit wachsender Autonomie braucht es klare Stellen, an denen der Mensch steuert.

## Entscheidung
- **Human-in-Command:** Budgets, erlaubte Tools, Least-Privilege-Rechte und Kill-Switch werden vorab gesetzt (`.claude/settings.json`, Policy).
- **Human-on-the-Loop:** Agents arbeiten selbstständig innerhalb dieser Grenzen. Eskaliert wird bei Gate-Fehlern nach 3 Versuchen, bei Scope-Verletzungen und bei Unklarheit.
- **Human-in-the-Loop:** harte Freigabe bei irreversiblen oder externen Aktionen: Push, Deploy, Rechte, Zahlungen, externe Nachrichten, Löschen.

## Konsequenzen
Solche Kommandos stehen in den Permissions auf `ask` oder `deny`. Secrets (`.env`) sind für Agents gesperrt.

## Durchgesetzt durch
Projekt-Template `.claude/settings.json`, `brain project doctor`.
