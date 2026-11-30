---
name: hilfe
description: Kurze Übersicht aller gen-stack-Befehle (Skills, Agents und brain-CLI). Verwenden bei /gen-stack:hilfe, "help", "welche befehle gibt es", "was kannst du".
---

# Hilfe

Genau diese Übersicht ausgeben, darunter die Ausgabe von `brain policy show` (fehlt `brain`: Hinweis
„Noch nicht eingerichtet → `/gen-stack:setup`“).

```
🧠 gen-stack

  Skills
  /gen-stack:setup [rechte|m365]   Einrichten, Guardrails ändern, Outlook/Teams anbinden
  /gen-stack:brain                 Im 2brain suchen, lesen, in die Inbox legen
  /gen-stack:inbox-einsortieren    Inbox einsortieren (Trockenlauf, dann nach OK)
  /gen-stack:m365 [Frage]          Outlook-Mails und Teams lesen, in die Inbox holen
  /gen-stack:reflect               Sitzung auswerten, Learnings festhalten
  /gen-stack:hilfe                 Diese Übersicht

  Software-Projekte
  /gen-stack:projekt [init|adopt|doctor]  Agent-Baseline aufsetzen oder übernehmen
  /gen-stack:loop <aufgabe>        Fester Loop: Kontext → Plan → Ändern → Gate → Review
  /gen-stack:how · why · verify    Bugs nur mit Beweis: reproduzieren, Ursache, belegen
  /gen-stack:design                DESIGN.md vor dem ersten UI-Code
  /gen-stack:invarianten-review    Systemüberblick, was kann still kaputtgehen
  /gen-stack:architektur <frage>   Antwort aus den Architekturentscheidungen (ADRs)

  Agents: explorer · planner · implementer · reviewer (im Projekt, aus .agents/roles/)
          distiller · recherche · vault-pfleger (im Plugin)

  brain-CLI
  brain search|read|related         lesen
  brain inbox add                   neue Rohnotiz
  brain move|set [--apply]          einsortieren (ohne --apply nur Trockenlauf)
  brain m365 mail|teams …           Outlook/Teams lesen, … pull = in die Inbox
  brain policy show|init|apply      Guardrails anzeigen, ändern, anwenden
  brain setup vault <ordner>        neuen Vault anlegen
  brain mcp                         MCP-Server für Copilot/VS Code
  brain project init|adopt|doctor   Projekt-Baseline (adopt ohne --apply = Trockenlauf)
  brain roles apply|list            Rollen → .claude/agents/ und .github/agents/
```
