---
name: reflect
description: Wertet die aktuelle Sitzung aus. Neue Fakten und Learnings landen im Rahmen der Guardrails im 2brain (meist als Inbox-Notiz), dazu Vorschläge, welche Regel besser ein Skript, Test oder eine Policy-Einstellung wäre. Verwenden bei /gen-stack:reflect, am Ende einer Sitzung oder nachdem der User Claude korrigiert hat.
disable-model-invocation: true
argument-hint: "[optional: Fokus]"
---
<!-- generiert aus src/brain/skills/reflect/SKILL.md: dort bearbeiten, nicht hier -->

# Reflect

Fokus (optional): der Text nach dem Befehl. Läuft nur im Hauptgespräch (ein Subagent sieht den Verlauf nicht).

## 1. Sammeln
| Kategorie | Merkmal |
|---|---|
| Fakten | neue oder korrigierte Infos zu Personen, Terminen, Projekten |
| Korrekturen | der User hat Claude korrigiert |
| Präferenzen | wie der User arbeiten will |
| Prozess | etwas ging schief (falsche Annahme, Tool-Fehler, Guardrail hat geblockt) |

Mit `brain search` prüfen, was schon im Vault steht. Nur übernehmen, was der User gesagt oder bestätigt hat.

## 2. Festhalten (je nach `brain policy show`)
- Modus `inbox` oder höher: **eine** Inbox-Notiz `brain inbox add --title "Reflect YYYY-MM-DD" …` mit Fakten
  und Learnings (`- **[Kategorie]** Was passiert ist → Was künftig anders`). Einsortieren später.
- Modus `voll`: Learnings nach OK in `99_Meta/System/Learnings.md` unter `## YYYY-MM-DD`.
- Modus `aus`: nur im Chat zusammenfassen.

## 3. Verbessern (nur vorschlagen)
Eskalationsleiter: Satz in AGENTS.md → Skript → Test/Check (`scripts/vault_checks.py`) → Policy-Einstellung.
Hat eine Guardrail zu oft gestört oder zu wenig geschützt: konkrete Änderung an `policy.toml` vorschlagen
(der User setzt sie mit `/gen-stack:setup rechte` um).
