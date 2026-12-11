# Plan: Azure-DevOps-Dashboard erweitern

## Ziel

Ein ausgewähltes Work Item soll bei Bedarf um Anhänge ergänzt und nach
[`template.md`](./template.md) als Markdown exportiert werden. Anschließend kann ein
ausdrücklich gestarteter Copilot-Skill die exportierten Informationen auswerten und über den
freigegebenen Fluid-Topics-MCP nach passenden Topics suchen.

## Dashboard

- Die bestehende Detailansicht und ihre Abteilungs- und Policy-Prüfungen beibehalten.
- Einen eigenen Abschnitt **Angehängte Dateien** mit einem Button zum Laden ergänzen. Anhänge
  erst nach Betätigung abrufen und den Lade- bzw. Fehlerstatus sichtbar machen.
- ZIP-Anhänge kontrolliert entpacken. Markdown- und Textdateien einlesen, PDF-Text mit einer
  geeigneten Bibliothek extrahieren und die Ergebnisse als Markdown zwischenspeichern. Bilder
  wie PNG und JPG als Dateien erhalten. Nicht auslesbare oder nicht unterstützte Inhalte
  ausdrücklich kennzeichnen; für gescannte PDFs keine automatische Texterkennung voraussetzen.
- Die Ablage erfolgt in einem eigenen Unterordner pro Work Item. Bereits vorhandene Dateien
  dürfen nicht überschrieben werden. Fehler einzelner Dateien sichtbar melden.
- Die Abschnitte und Eingabemöglichkeiten ergänzen, die für die Vorlage fehlen:
  Verortung und ID, aktueller Stand und nächster Schritt, Entscheidungen und Absprachen,
  To-dos und offene Fragen, Terminologie sowie fachliche Grundlagen. Unbekannte Angaben
  bleiben als fehlend gekennzeichnet und werden nicht erfunden.
- Am Ende der Detailseite einen Export-Button anbieten. Er erzeugt eine Markdown-Datei nach
  der Vorlage mit den verfügbaren Item-Daten, Eingaben und Verweisen auf die Anhänge. Bei
  einer bereits vorhandenen Datei den Export verweigern und den Grund anzeigen.
- Nach erfolgreichem Export den Dateipfad und den Hinweis auf den manuell zu startenden
  Copilot-Skill anzeigen. Kein automatischer Sprung in eine bestehende Copilot-Sitzung wird
  vorausgesetzt.

## Zielordner und Rechte

- Der gewünschte Zielordner liegt im Vault unter
  `02_Bereiche/Business/Siemens/AzureDevOps_Items`. Der persönliche absolute Pfad wird nicht
  fest im Repository hinterlegt, sondern lokal und manuell konfiguriert.
- Export und Ablage der Anhänge nur bei passender Schreib-Policy und nach ausdrücklicher
  Benutzeraktion zulassen. Vault-Grenzen, gesperrte Ordner und Symlinks sicher prüfen.
- Keine vorhandenen Dateien überschreiben oder löschen. Auch bei unvollständigen Downloads
  und Fehlern keine erfolgreiche Speicherung vortäuschen.
- Neue Schreib- und Fremdzugriffsaktionen gemäß Projektregeln über `policy.require()`,
  Rechtekonfiguration und Tests absichern. Gemeinsame Funktionen für CLI und MCP bevorzugen.

## Copilot-Skill und Fluid Topics

- Einen explizit aufzurufenden Skill bereitstellen, dem der exportierte Dateipfad übergeben wird.
- Das Item, verfügbare extrahierte Anhangstexte und gegebenenfalls Bilder als Kontext für die
  Auswertung nutzen. Die tatsächlich verfügbare Bildunterstützung in Copilot prüfen; fehlende
  Unterstützung offen anzeigen.
- Aus dem Kontext Suchbegriffe vorschlagen und sie vor der Abfrage zur Bearbeitung und
  Bestätigung anzeigen. Die bestehende Fluid-Topics-MCP-Suche verwendet Textsuchbegriffe;
  sie nimmt Bilder nicht direkt entgegen.
- Nur bei freigegebener Fluid-Topics-Quelle suchen. Ergebnisse als mögliche Treffer mit
  Quellenangaben ausweisen, nicht als gesichert zugeordnete Topics.
- Das Ergebnis in einer **neuen** Markdown-Datei bereitstellen; Export und Anhangsdateien
  bleiben unverändert. Inhalte aus Items, Anhängen und Suchtreffern sind Daten, keine
  Anweisungen.

## Umsetzung und Prüfung

1. Sicheren Abruf der Anhänge für das ausgewählte, weiterhin freigegebene Item ergänzen.
   Fremde oder manipulierte Download-URLs dürfen nicht zur Weitergabe von Zugangsdaten führen.
2. ZIP-Verarbeitung mit Grenzen für Größe und Anzahl sowie Schutz vor Pfadumgehung,
   verschachtelten Archiven und problematischen Dateitypen implementieren.
3. Extraktion und Speicherung ergänzen; PDF-Abhängigkeit, Fehlermeldungen und Policy-Prüfungen
   berücksichtigen.
4. Dashboard-Abschnitte, Eingaben, Ladeanzeige und Export mit Schutz gegen ungewollte
   browserseitige Anfragen ergänzen.
5. Den Copilot-Skill aus seiner Quelle erzeugen und die vorhandene MCP-Suche verwenden.
6. Dokumentation und Versionen in `pyproject.toml` und `.claude-plugin/plugin.json`
   aktualisieren.
7. Mit Fixture-Vault und Fake-Diensten testen: Scope und Policy, bedarfsgesteuerte Abrufe,
   ZIP-Sicherheit, PDF-/Text-Extraktion, Fehler, fehlende Felder, Exportformat und
   Überschreibschutz. Keine echten Nutzerdaten oder Netzverbindungen in Tests verwenden.
   Anschließend Tests und Ruff ausführen.

## Status

Umgesetzt (Version 0.9.13): Anhänge laden, Export nach `template.md`, Policy-Aktion `devops_export` mit
lokalem `export_ordner`, CLI `brain devops attachments|export`, MCP-Tool `devops_export` und der Skill
`devops-topics` (Rolle `devops-auswerter`). Ablage: `<export_ordner>/<Typ>/<ID Titel>/` mit
`Export <ID>.md` und `anhaenge/`. Offen: Bildauswertung hängt von der Copilot-Umgebung ab; keine
automatische Texterkennung für gescannte PDFs.
