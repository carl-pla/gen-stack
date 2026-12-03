---
name: feedback
description: Gen-stack-Feedback als getestete Verbesserung auf einem separaten Branch umsetzen und als GitLab-Merge-Request einreichen. Verwenden bei /gen-stack:feedback, "gen-stack verbessern", "Feedback als Merge Request" oder "Plugin-Verbesserung einreichen".
disable-model-invocation: true
---
<!-- generiert aus src/brain/skills/feedback/SKILL.md: dort bearbeiten, nicht hier -->

# Gen-stack-Feedback als Merge Request

Ziel ist eine konkrete Verbesserung am gen-stack-Projekt, nicht am persönlichen Vault. Ein Merge Request (MR) ist das GitLab-Pendant zum Pull Request.

1. Das Anliegen und das erwartete Verhalten aus der ausdrücklichen Nutzeranfrage und dem unmittelbar relevanten Kontext zusammenfassen. Fehlende Fakten nicht erfinden; bei unklarem oder nicht reproduzierbarem Problem die nötigen Informationen einholen. Die Projektquelle und den Zielbranch aus dem gen-stack-Pluginmanifest oder einem bestehenden Klon ermitteln; keine Ziel-URL oder Berechtigung erfinden.
2. Bevor Gesprächsinhalte, Logs, Screenshots oder Daten aus dem Vault das Gerät verlassen, einen bereinigten Vorschlag für Titel, Beschreibung und nötige Beispiele zeigen und ausdrücklich bestätigen lassen. Keine Zugangsdaten, personenbezogenen Daten, internen Inhalte oder vollständigen Chatverläufe übernehmen. Auch Codeänderungen und Tests auf solche Daten prüfen. Nie Inhalte gesperrter Vault-Ordner lesen.
3. Einen vorhandenen gen-stack-Klon identifizieren oder, wenn nötig, mit Zustimmung in ein separates Arbeitsverzeichnis klonen. Remote und aktuellen Stand prüfen. Bei fremden uncommitteten Änderungen diese nicht ändern, stagen, zurücksetzen oder in den MR übernehmen; bei Unsicherheit abbrechen. Die Arbeit auf einem neuen, eindeutig benannten Branch vom aktuellen Zielbranch durchführen, nie direkt auf dem Zielbranch. Keine fremden Branches überschreiben.
4. Die Verbesserung gemäß den Projektregeln umsetzen und notwendige Dokumentation sowie passende Tests ergänzen. Generierte Skills aus ihren Quellen mit `uv run python scripts/sync_agents.py` aktualisieren. Relevante Tests und Prüfungen ausführen; Fehlschläge und fehlende Werkzeuge offen melden. Bei nicht bestandenen Prüfungen keinen erfolgreichen MR behaupten.
5. Den Diff und die zum Commit vorgesehenen Dateien auf sachliche Richtigkeit und vertrauliche Daten prüfen. Nur die zur Verbesserung gehörenden Dateien committen; keine fremden Änderungen mitnehmen. Anschließend den Branch zum passenden Remote pushen und einen MR gegen den ermittelten Zielbranch erstellen, vorzugsweise mit `glab`, falls verfügbar und authentifiziert. Eine explizite Bitte, Feedback einzureichen, umfasst diesen Push und MR; andernfalls vor dem Veröffentlichen Zustimmung einholen.
6. Im MR die Motivation, Änderung, Testnachweise und bekannte Einschränkungen beschreiben. Die tatsächliche MR-URL und den Status melden. Ist kein authentifiziertes Werkzeug zum Erstellen verfügbar, den Push-Status nennen und einen konkreten manuellen Weg zum Erstellen des MRs angeben; keine URL, keinen Erfolg und keinen Review erfinden. Niemals automatisch mergen oder force-pushen.
