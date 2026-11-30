# ADR-11: Überblick ohne Mikromanagement

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Bei vielen Agents versteht man das System nicht mehr über Codezeilen.

## Entscheidung
- `docs/topologie.md`: Domänen, Datenflüsse, Schnittstellen, Vertrauensgrenzen, Eskalationspunkte.
- Telemetrie statt Roh-Logs: Claude Code kann OpenTelemetry exportieren (Kosten, Tokens, Dauer). Auswertung in Stufe 2.
- Regelmäßiges Invarianten-Review: Welche Annahmen gelten noch, wo kann still falscher Zustand entstehen, wie sieht der Fallback aus?

## Konsequenzen
Wöchentlich oder nach großen Änderungen läuft der Skill `invarianten-review`. Seine Funde werden zu Tests (ADR 01).

## Durchgesetzt durch
Skill `invarianten-review`, Template `docs/topologie.md`.
