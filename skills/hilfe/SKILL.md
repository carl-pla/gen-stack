---
name: hilfe
description: Kurze Übersicht aller gen-stack-Befehle (Skills, Agents und brain-CLI). Verwenden bei /gen-stack:hilfe, "help", "welche befehle gibt es", "was kannst du".
disable-model-invocation: true
---
<!-- generiert aus src/brain/skills/hilfe/SKILL.md: dort bearbeiten, nicht hier -->

# Hilfe

Genau diese Übersicht ausgeben (Befehlspräfix hier: `/gen-stack:`), darunter die Ausgabe von `brain policy show`.
Fehlt `brain`: Hinweis „Noch nicht eingerichtet → `/gen-stack:setup`“.

```
🧠 gen-stack

  Befehle im Chat
  setup [rechte|quellen|m365]  Einrichten, Guardrails, Wissensquellen, Outlook/Teams
  update                gen-stack und brain nach Bestätigung aktualisieren
  uebersicht            Grafik: IM-4-Pool und privater Austausch als Architekturvorschlag
  quellen-import        Quellen personalisieren und gezielt in 00_Inbox/ importieren
  devops-dashboard      Lokale Azure-DevOps-Arbeitsübersicht im Browser (Anhänge, Export)
  devops-topics <pfad>  Export eines Work Items auswerten, mögliche Fluid-Topics-Treffer suchen
  feedback              gen-stack-Verbesserung als Merge Request einreichen
  slidev [ordner]       Slidev-Präsentation in separatem Ordner aus 2brain-Notizen erstellen
  intro                 Kurze Tour durch dein 2brain
  hilfe                 Diese Übersicht
  Nur Claude Code:      brain · inbox-einsortieren · m365 · reflect
                        Agents: recherche · vault-pfleger
  Copilot im Vault:     /fragen · /inbox-einsortieren · /m365-abholen · /quellen-import

  brain-CLI (jeder Agent, jedes Terminal)
  brain doctor                      Einrichtung prüfen (Vault, Policy, MCP, Zugänge)
  brain search|read|related         lesen
  brain inbox add|import-quelle     neue Rohnotiz oder deduplizierter Quellenimport
  brain move|set [--apply]          einsortieren (ohne --apply nur Trockenlauf)
  brain m365 mail|teams …           Outlook/Teams lesen, … pull = in die Inbox
  brain gitlab|devops|ft …          Wissensquellen lesen (GitLab, Azure DevOps, Fluid Topics)
  brain policy show|init|apply      Guardrails anzeigen, ändern, anwenden
  brain secret set|status|delete    Zugangs-Tokens im Schlüsselbund (nie im Chat)
  brain setup vault <ordner> [--dry-run]  Vault-Struktur vorschauen oder ergänzen
  brain setup slidev <ordner>       separaten Slidev-Ordner anlegen
  brain mcp                         MCP-Server für Copilot/VS Code

  Software-Projekte: eigenes Plugin software-plugin
```

**Noch nicht verfügbar:** Gemeinsamer IM-4-Wissenspool, privater Vermittlungsdienst, Austauschübersicht
und Teilen-Skill sind ein Vorschlag; `/gen-stack:uebersicht` zeigt die Planung, sendet aber kein Wissen.
