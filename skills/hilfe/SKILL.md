---
name: hilfe
description: Kurze Übersicht aller gen-stack-Befehle (Skills, Agents und brain-CLI). Verwenden bei /gen-stack:hilfe, "help", "welche befehle gibt es", "was kannst du".
disable-model-invocation: true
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

  Agents: recherche · vault-pfleger
  Software-Projekte: eigenes Plugin software-plugin (/software-plugin:hilfe)

  brain-CLI
  brain search|read|related         lesen
  brain inbox add                   neue Rohnotiz
  brain move|set [--apply]          einsortieren (ohne --apply nur Trockenlauf)
  brain m365 mail|teams …           Outlook/Teams lesen, … pull = in die Inbox
  brain policy show|init|apply      Guardrails anzeigen, ändern, anwenden
  brain setup vault <ordner>        neuen Vault anlegen
  brain mcp                         MCP-Server für Copilot/VS Code
```
