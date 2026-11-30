# ADR-03: CLI vor MCP

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
MCP-Tool-Schemas liegen bei jedem Turn im Kontext. CLIs nutzen Trainingswissen (`git`, `rg`, `jq`) und filtern über Pipes lokal vor.

## Entscheidung
Standard ist eine CLI, die eigene ist `brain`. MCP nur, wenn mindestens eins zutrifft:
- Remote-Dienst ohne CLI
- zentrale Rechteverwaltung nötig
- Client ohne Shell, z. B. Copilot

MCP ist dann eine dünne Hülle um dieselben Funktionen.

## Konsequenzen
Neue Fähigkeiten zuerst als `brain`-Befehl. Große Ausgaben werden vor dem Kontext gefiltert (`--json`, `--limit`, Pipes).

## Durchgesetzt durch
Review-Regel im Reviewer, `mcp_server.py` nutzt nur CLI-Funktionen.
