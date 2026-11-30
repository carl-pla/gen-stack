---
name: projekt
description: Setzt ein Software-Projekt mit der gen-stack-Agent-Baseline auf (AGENTS.md-Verfassung, Rollen/Subagents, Gate, Hooks, Rechte, STATE.md, Feature Maps, optional DESIGN.md) oder passt sie an ein bestehendes Repo an. Verwenden bei /gen-stack:projekt, "neues Projekt aufsetzen", "agent setup für dieses repo", "baseline übernehmen".
argument-hint: "[init | adopt | doctor]"
---

# Projekt-Baseline

Modus: $ARGUMENTS (leer: `init`, falls der Ordner leer ist, sonst `adopt`). Deutsch, knapp.
Grundlage sind die ADRs im Plugin-Root unter `docs/adr/`. Das Plugin-Root liegt zwei Ebenen über dieser SKILL.md.

## 0. CLI prüfen
`brain --version`. Fehlt die CLI: `uv tool install --force "<plugin-root>"` (ohne uv: `winget install astral-sh.uv`).

## init (neues Projekt)
1. Fragen (AskUserQuestion): Stack (`python | node | rust | go | andere`), hat es eine UI (dann `--ui`), Zielordner.
2. `brain project init "<ordner>" --stack <s> [--ui]`
3. `git init`, falls noch kein Repo existiert, dann `git config core.hooksPath .githooks`.
4. Gemeinsam ausfüllen, kurz und nur mit dem, was der User sagt:
   - `AGENTS.md`: Projektzweck in 1–2 Sätzen, projekt-spezifische Verbote
   - `STATE.md`: erste Aufgabe
   - bei UI: `/gen-stack:design`
5. `brain project doctor` muss nur ✓ zeigen.

## adopt (bestehendes Repo)
1. **Analysieren, nichts schreiben:** Subagent `explorer` beauftragen mit: Stack, Build-, Lint- und Test-Befehle
   (aus CI-Dateien, `package.json`-Scripts, `pyproject.toml`, Makefile), vorhandene Regeldateien (`AGENTS.md`,
   `CLAUDE.md`, `.cursorrules`, `.github/copilot-instructions.md`), Hauptfeatures mit Einstiegspunkten.
2. `brain project adopt "<repo>"` (Trockenlauf) zeigt, was fehlt.
3. **Vorschlag** in einer Tabelle (Datei | neu oder vorhanden | was hinein soll). Bestehende Regeldateien werden nie
   ersetzt, nur um fehlende Abschnitte ergänzt (Verfassung, Gate, Verbote).
   Gate-Befehle aus der Analyse statt der Standardwerte vorschlagen.
4. Nach OK: `brain project adopt "<repo>" --apply`. Danach die echten Gate-Befehle in `.gen-stack.json` eintragen,
   die bestehende `AGENTS.md` behutsam ergänzen und 1–3 Feature Maps für die Hauptfeatures anlegen
   (`docs/features/<feature>.md`).
5. `python scripts/gate.py --all` einmal laufen lassen. Ist es rot, ist das der Ist-Zustand: dem User zeigen,
   nicht still reparieren.
6. Git-Hooks nur nach Rückfrage aktivieren (`git config core.hooksPath .githooks`), weil sie vorhandene Hooks ersetzen.
7. `brain project doctor`.

## doctor
`brain project doctor` ausführen. Für jedes ✗ den Befehl nennen, der es behebt.

## Abschluss
- Claude Code im Projektordner neu starten, damit Rollen, Rechte und Hook greifen.
- Rollen ändern: `.agents/roles/<rolle>.md` bearbeiten, dann `brain roles apply`.
- Arbeiten mit `/gen-stack:loop <aufgabe>`, Bugs mit `/gen-stack:how`.
