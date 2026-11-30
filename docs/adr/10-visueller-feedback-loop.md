# ADR-10: Visueller Feedback-Loop

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Agents sehen nicht, was sie an der UI ändern. Bilder kosten aber viele Tokens.

## Entscheidung
Nach UI-Änderungen erzeugt Playwright gezielte Screenshots (betroffene Ansicht, nicht flächendeckend). Claude Code liest die PNGs über das Read-Tool.
Inline-Anzeige im Terminal (Ghostty/Kitty-Grafikprotokoll) ist optional. Ghostty läuft nach aktuellem Wissensstand nicht nativ unter Windows. Vorsicht bei tmux und SSH.

## Konsequenzen
Screenshots kommen als Verify-Beweis nach `.agents/evidence/`, nur bei UI-Tasks.

## Durchgesetzt durch
Skill `verify` (UI-Variante).
