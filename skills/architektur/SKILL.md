---
name: architektur
description: Beantwortet Architekturfragen zu Agent-Setups anhand der gen-stack-Baseline (ADRs). Themen sind CLI vs. MCP, Kontext und State auslagern, Determinismus durch Code, Subagents und Parallelisierung mit Worktrees, Governance und Freigaben, UI-System, Paper-Research, Frameworks wie LangChain oder LangGraph, Evals. Verwenden bei /gen-stack:architektur, "soll ich MCP oder CLI", "wie viele agents parallel", "brauche ich langchain", "wie lagere ich kontext aus".
argument-hint: "<frage>"
---

# Architektur-Fragen

Frage: $ARGUMENTS

1. `docs/adr/README.md` im Plugin-Root lesen (zwei Ebenen über dieser SKILL.md). Danach **nur** die passenden
   ADRs lesen, nicht alle.
2. Im aktuellen Projekt zusätzlich `docs/adr/` lesen, falls vorhanden. Projekt-ADRs gehen der Baseline vor.
3. Antworten:
   - **Empfehlung** in 1–3 Sätzen, mit ADR-Nummer
   - **Warum**: Begründung aus der ADR, angewandt auf die konkrete Situation
   - **Konkret**: der nächste Schritt (Befehl, Datei, Skill)
   - **Wann anders**: die Bedingung, unter der die ADR eine Ausnahme vorsieht
4. Deckt keine ADR die Frage ab: das klar sagen, eine Empfehlung mit Begründung geben und anbieten, eine neue ADR
   im Projekt anzulegen (`docs/adr/NN-titel.md`).

Der Rohtext unter `docs/wissen/agent-architektur-quellen.md` ist Hintergrund mit ungeprüften Quellenangaben.
Bei Widerspruch gilt die ADR.
