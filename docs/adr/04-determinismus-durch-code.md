# ADR-04: Determinismus durch Code

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
LLM-Urteile sind nicht reproduzierbar. Was ein Skript prüfen kann, ist mit Skript billiger und verlässlicher.

## Entscheidung
- Prüfen, Formatieren, Validieren, Umbenennen, Zählen und Suchen macht Code, nicht das Modell.
- Das Modell urteilt, plant und schreibt.
- Python für Orchestrierung, CLI und Gates (stdlib zuerst, `argparse`, `sqlite3`).
- Rust nur über fertige Werkzeuge (`rg`, `ast-grep`, tree-sitter). Eigene Rust-Binaries erst, wenn Startzeit oder Sicherheit es messbar erfordern.

## Konsequenzen
Wiederholt sich eine Handlung, wird sie zum `brain`-Befehl oder Skript (Leitregel 1).

## Durchgesetzt durch
Gate-Skript `.agents/gate.py` im Projekt, Tests.
