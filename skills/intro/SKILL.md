---
name: intro
description: Kurze Einführung in dein 2brain nach dem Setup. Erklärt Aufbau (PARA), deine Guardrails, die verfügbaren Werkzeuge (CLI und MCP) und zeigt drei Beispielfragen zum Ausprobieren. Verwenden bei /gen-stack:intro, "wie funktioniert das", "zeig mir mein 2brain", "einführung".
disable-model-invocation: true
---
<!-- generiert aus src/brain/skills/intro/SKILL.md: dort bearbeiten, nicht hier -->

# Intro: dein 2brain in fünf Minuten

Deutsch, freundlich, kurze Abschnitte. Nichts ändern, nur lesen und erklären. Am Ende fragen, ob der User etwas
direkt ausprobieren will.

Fehlt `brain` (`command not found`) oder meldet `brain doctor` keinen Vault: sagen, dass erst /gen-stack:setup nötig
ist, und aufhören.

## 1. Was ist das?
Zwei Sätze: Das 2brain ist ein Obsidian-Ordner mit Markdown-Notizen, der dir gehört. Agents (Claude Code,
Copilot) lesen ihn über die CLI `brain` bzw. den MCP-Server `brain`, nie direkt, und schreiben nur, was deine
Guardrails erlauben.

## 2. Aufbau (PARA)
Die Ordner so erklären, ein Satz je Ordner:
- `00_Inbox/`: Eingang. Neues landet hier als Rohnotiz, du oder der Agent sortiert später ein.
- `01_Projekte/`: Vorhaben mit Ziel und Ende.
- `02_Bereiche/`: dauerhafte Verantwortung (Team, Netzwerk, Themen).
- `03_Wissen/`: Nachschlagewissen.
- `04_Archiv/`: Erledigtes.
- `05_Journal/`: Tagebuch und Tagesnotizen.
- `99_Meta/`: Vorlagen, MOCs (Übersichtsseiten), Dashboards.

## 3. Deine Guardrails
`brain policy show` ausführen und in 3–5 Stichpunkten zusammenfassen: Schreibmodus, Rückfrage, gesperrte Ordner,
Websuche, Outlook/Teams. Ein Satz, wie man sie ändert: /gen-stack:setup rechte.

## 4. Werkzeuge
- **CLI** (für jeden Agent im Terminal): `brain search`, `brain read`, `brain related`, `brain inbox add`,
  `brain move|set` (nur Trockenlauf ohne `--apply`), `brain m365 …`, `brain doctor`.
- **MCP-Server `brain`** (Copilot in VS Code): dieselben Funktionen als Tools (`search`, `read`, `related`,
  `rights`, je nach Rechten `inbox_add`, M365-Tools und Quellen-Tools). Jeder Aufruf prüft deine Policy.
- **Wissensquellen** (nur die freigegebenen, siehe Rechte): `brain gitlab …` / `gitlab_*`,
  `brain devops meine|item` / `devops_*`, `brain ft suche|inhalt` / `ft_*`.
- **Befehle im Chat:** /gen-stack:hilfe zeigt alle.

## 5. Ausprobieren
Drei Beispiele anbieten, passend zu den Bereichen aus `AGENTS.md` (`brain read AGENTS` zeigt „Über mich“):
- „Was steht in meinem 2brain zu <Thema>?“
- „Leg eine Notiz in die Inbox: <Idee>.“
- „Welche Projekte habe ich gerade?“
- Mit Quellen z. B.: „Was sind meine offenen Work Items?“ oder „Was sagt die Doku zu <Thema>?“
Fragen, ob der User eines davon jetzt ausprobieren möchte.
