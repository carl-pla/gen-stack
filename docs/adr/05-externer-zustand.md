# ADR-05: Externer Zustand (Kontext = Register)

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Lange Chat-Historien und rohe Tool-Ausgaben verdrängen Wichtiges und senken die Genauigkeit, auch bei großen Fenstern.

## Entscheidung
Hybrid:
- **Markdown** (lesbar, git-diffbar): `STATE.md` mit aktuellem Plan, verifizierten Fakten und offenen Blockern, plus Feature Maps in `docs/features/*.md` (Einstiegspunkte, Test-Befehl, Invarianten).
- **SQLite** über `brain` (Stufe 1b): Tasks, Evidence Bundles, Artefakte. Pointer-/Handle-Pattern: große Ausgaben bekommen eine `artifact_id`, in den Kontext kommt nur eine Kurzfassung mit Abfragebefehl.
- Agents bekommen kein rohes SQL, nur `brain`-Befehle.

## Konsequenzen
Nach jedem Teilschritt `STATE.md` aktualisieren, damit ein frischer Agent dort weitermachen kann. Subagents bekommen sauberen Kontext und geben Ergebnisse als Dateien oder Einträge zurück.

## Durchgesetzt durch
Skill `loop` (Schritt Checkpoint), `brain project doctor` (prüft, ob `STATE.md` existiert).
