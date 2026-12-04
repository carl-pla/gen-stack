---
name: uebersicht
description: Zeigt die grafische gen-stack-Übersicht zu Workflow, Vault-Struktur und geplanter Zusammenarbeit. Verwenden bei {{CMD}}uebersicht oder "gen-stack Architektur zeigen".
disable-model-invocation: true
ziele: plugin, repo
---

# Grafische gen-stack-Übersicht

1. Biete die lokale Seite `{{ROOT}}/docs/uebersicht.html` als Datei-Link zum Öffnen im Browser an.
   Sie ist statisch, benötigt keinen Server und lädt keine externen Ressourcen.
2. Weise darauf hin, dass das gemeinsame Wissensrepo und sein Konnektor ein **Architekturvorschlag** sind,
   keine bereits implementierten Funktionen. Der Zugriff auf geplante Repos hängt von GitLab-Rechten ab.
3. Kann der Client die Datei nicht öffnen oder ist sie in der Installation nicht verfügbar, den Pfad und
   die entsprechenden Diagramme in `{{ROOT}}/README.md` nennen. Einen erfolgreichen Start nicht behaupten.
