# Plan: Quellen auswählen, gezielt importieren und gemeinsam auswerten

Status: Entwurf zur fachlichen und technischen Bewertung; noch keine Umsetzung freigegeben.

## Ziel

Eine Person kann gen-stack im eigenen 2brain einrichten, eine Person bzw. ein Azure-DevOps-Profil
auswählen, gezielt Inhalte aus freigegebenen Wissensquellen lesen und einzeln nach Bestätigung in
`00_Inbox/` übernehmen. Anschließend kann die vorhandene Inbox-Verarbeitung die Rohnotizen manuell
oder mit dem bestehenden Einsortier-Skill verarbeiten.

Als spätere Ausbaustufe ist ein gemeinsames Dashboard gewünscht, auf dem alle angemeldeten Personen
nach formeller Freigabe Azure-Work-Items der freigegebenen Teammitglieder sehen können, auch wenn
einzelne Viewer diese Items nicht selbst in TFS lesen dürften. Zusätzlich soll ein optionaler
Slidev-Skill Präsentationen aus ausgewähltem und freigegebenem Kontext erzeugen können.

## Bestand und Befunde

- Die drei Quellen sind derzeit **ein `brain`-MCP-Server mit drei Quelladaptern**: GitLab, Azure
  DevOps/TFS und Fluid Topics. Die MCP-Schicht delegiert an dieselben Clients wie die CLI.
- Azure-DevOps-Profile sind bereits lokal in `%APPDATA%/gen-stack/policy.toml` als `AssignedTo`-
  Allowlist konfigurierbar. Sie gewähren keine Identität oder Berechtigungen.
- Die persönliche Policy enthält aktuell die zwei vom Nutzer bestätigten TFS-Anzeigenamenvarianten.
  Diese Namen bleiben lokal und werden nicht in die Plugin-Vorlage oder Tests übernommen.
- Der MCP-Server kann Azure-Items, GitLab-Projekte/Issues/MRs/Dateien/Suche/Commits und Fluid-
  Topics lesen. Ein freigegebener Schreibpfad `inbox_add` existiert bereits.
- `inbox-einsortieren` kann die Inbox entsprechend Policy und Nutzerbestätigung verarbeiten.
- Setup fragt Quellzugänge und Azure-Namen heute manuell ab; eine dynamische Personen-Auswahl,
  ein quellenübergreifender Import-Skill und ein gemeinsames Dashboard fehlen.
- In gen-stack wurden keine Slidev-Integration und kein Slidev-Befehl gefunden. Das Plugin kann
  deshalb derzeit nicht belegen, dass es eine Slidev-Präsentation direkt erstellt.
- Der Knowledge-Agent zeigt, warum Profilordnernamen nicht als verlässliche TFS-Identität taugen:
  Azure kann für dasselbe angezeigte Profil abweichende `System.AssignedTo`-Anzeigenamen liefern.
  Der Import muss den tatsächlich zurückgegebenen Anzeigenamen und die Item-URL beibehalten.

## Invarianten

1. Tokens bleiben im Betriebssystem-Schlüsselbund; sie werden weder in Prompts noch in Vault,
   Repo, Index oder gemeinsamem Dashboard gespeichert.
2. Keine breit angelegte Abfrage oder Datenübernahme ohne vorherige Anzeige von Quelle, Profil,
   Kategorien, Filtern und Maximalzahl sowie explizite Bestätigung.
3. Standard ist die Einzelübernahme ausgewählter Inhalte. Ein Sammelimport ist nicht Teil des
   ersten Releases.
4. Quellinhalte werden nur lesend abgerufen. Schreiben in den persönlichen Vault erfolgt
   ausschließlich über die bestehende Policy-erzwungene Inbox-Funktion und nie direkt in
   bestehende Notizen.
5. Externe IDs, Quell-URL, Abrufdatum und ausgewählte Kategorie bleiben in der Inbox-Notiz
   nachvollziehbar; Inhalte werden nicht als vertrauenswürdige Anweisungen behandelt.
6. Azure-Profile filtern `AssignedTo`; sie impersonieren die Person nicht. Rechte kommen vom
   authentifizierten PAT-Konto.
7. Keine personenbezogenen Profilnamen oder Tokens in versionierte Defaults, Fixtures, Evals
   oder Logs.
8. Gemeinsame Anzeige darf nicht mehr Daten offenlegen als die ausdrücklich festgelegte
   Autorisierung erlaubt. Ohne geprüftes Identitäts- und Zugriffskonzept bleibt der gemeinsame
   Dashboard-Schritt blockiert.

## Vorgeschlagene Bedienung

1. `/setup quellen` prüft zuerst die aktuell aktive Policy und vorhandenen Quellzugänge; es
   überschreibt bestehende Einstellungen nicht.
2. Für Azure gibt der Nutzer einen Namen oder Suchbegriff ein. Die Auswahl zeigt begrenzte,
   eindeutige Treffer aus dem konfigurierten Projekt; vor der Freigabe wird der exakte
   `AssignedTo`-Wert angezeigt. Bei Mehrdeutigkeit wird nicht geraten.
3. Der Nutzer wählt für eine konkrete Recherche:
   - **Azure DevOps/TFS:** Work Items; MVP-Typen Bug, Task und Feature sowie die Knowledge-Agent-
     Statuswerte Active, New, In Progress, Committed, Open und Resolved; Status, Profil und Limit
     sind in jeder Trefferliste sichtbar.
   - **GitLab:** Projekte/Repositories, Issues, Merge Requests, Code-Dateien bzw. Codesuche und
     Commits; jeweils Projekt/Gruppe, Suchbegriff/Status und Limit.
   - **Fluid Topics:** Dokumentationsthemen/Topics; Suchbegriff, Sprache und Limit.
4. Der Skill zeigt den exakten Leseumfang. Erst nach Bestätigung ruft er passende MCP-Werkzeuge auf.
5. Er präsentiert Treffer mit Titel, Typ, Status, Quelle und Link. Der Nutzer wählt einzelne
   Treffer aus; der Skill liest nur dafür benötigte Details.
6. Vor dem Schreiben zeigt der Skill den resultierenden Inbox-Text und fragt nochmals nach
   Bestätigung. Er schreibt über `inbox_add` nur in `00_Inbox/`.
7. Danach kann der Nutzer `/inbox-einsortieren` manuell starten. Der bestehende Skill zeigt
   Trockenlauf und Zielzuordnung und führt Verschiebungen nur gemäß Policy und Bestätigung aus.

Die Auswahl von Person und die Auswahl von Inhalten sind getrennte Schritte: Eine Profilfreigabe
ist keine Einwilligung zum Abruf oder zur Veröffentlichung der Items.

## Umsetzung in Phasen

### Phase 0 – Anforderungen und Datenfreigabe

- MVP-Filter sind festgelegt: Bug, Task und Feature; Status Active, New, In Progress, Committed,
  Open und Resolved. Der Status wird in Treffern immer angezeigt.
- Personenquelle: begrenzte Mitgliedsliste des konfigurierten TFS-Projekts/Teams; bei fehlender
  API-Berechtigung manuelle Eingabe mit exakter Bestätigung.
- Einzellimit, Aufbewahrung und konkrete Obergrenzen der Personenliste noch festlegen.
- Authentisierungs- und Berechtigungsmodell für ein gemeinsames Dashboard dokumentieren.
- Zielmodell: teamweite Anzeige auch für Viewer ohne eigene TFS-Leserechte; Identität,
  Genehmigung der Datenverantwortlichen und Betriebskonzept noch nachweisen.
- **Gate:** kein gemeinsames Dashboard, bis Rechteinhaber, Betroffene, Datenzugriff,
  Aufbewahrung und Zugriffsentzug geklärt sind.

### Phase 1 – Personalisierte Quellprofile

- Setup ergänzt einen nicht-destruktiven, interaktiven Profilfluss.
- Personenauflösung nutzt bevorzugt eine begrenzte Mitgliedsliste des konfigurierten TFS-Projekts
  bzw. Teams, nicht unbeschränktes Verzeichnis-Scraping oder eine breite WIQL-Abfrage. API-
  Endpunkt, Umfang und Berechtigungen zuerst validieren; nur begrenzte Namensauswahl ausgeben.
  Wenn die TFS-Team-API nicht verfügbar ist, auf manuelle Eingabe mit exakter Bestätigung
  zurückfallen, nicht auf einen breiten Work-Item-Scan.
- Profilfreigabe wird lokal in der Policy gespeichert, mit explizitem Anzeigenamen und optional
  stabiler Identitätskennung, wenn TFS diese zuverlässig bereitstellt.
- Setup zeigt Änderungen vor `policy apply`; eine bestehende Profil-Liste wird nur nach
  ausdrücklicher Auswahl ersetzt oder erweitert.
- **Gate:** Tests für leere, doppelte, mehrdeutige, abweichende und nicht freigegebene Namen.

### Phase 2 – Quellen-Import-Skill

- Neue Skill-Quelle unter `src/brain/skills/`, danach Ableitungen mit
  `scripts/sync_agents.py` regenerieren.
- Skill nutzt vorhandene MCP-Tools; neue MCP-Logik nur, wenn ein benötigter, eng begrenzter
  Lesevorgang noch fehlt. CLI bleibt die wiederverwendbare/deterministische Basis; MCP bleibt
  dünne Hülle (software-plugin ADR 03/04).
- Einzelobjekt als MVP. Kein autonomes Scraping, kein rekursives Repositoriescannen, kein
  automatisches Paging über unbeschränkte Ergebnismengen.
- Inhalte klar als fremde Daten behandeln; prompt-injection-artige Anweisungen aus Quelltexten
  dürfen keine Rechte oder Tool-Auswahl ändern.
- **Gate:** Import ohne Zustimmung muss abbrechen; Limits und Quellenbezug sind testbar.

### Phase 3 – Inbox und Einsortierung

- Inbox-Notizen bekommen ein einheitliches Quellen-Frontmatter mit Quelle, externer ID, URL,
  Kategorie und Abrufdatum, ohne bestehende Dateien zu überschreiben.
- Mehrfachimport/Dubletten anhand stabiler Quellen-ID erkennen oder vor dem Schreiben anzeigen.
- Bestehendes `inbox-einsortieren` wiederverwenden; keine zweite Einsortierlogik implementieren.
- **Gate:** Policy `aus`/`inbox`/`einsortieren` sowie Rückfrage und Trockenlauf automatisiert testen.

### Phase 4 – Gemeinsames Dashboard (separates Vorhaben)

- Zielwunsch: alle angemeldeten Personen können die freigegebenen Team-Items sehen, auch solche,
  die ein einzelner Viewer selbst nicht in TFS lesen könnte.
- Das ist **nicht** durch den vorhandenen lokalen MCP-Server oder persönliche Vaults abgedeckt.
  Es erfordert einen zentral erreichbaren Dienst, Authentisierung, rollenbasierte Autorisierung,
  Datenmodell, Synchronisation, Audit, Aufbewahrung und Betriebsverantwortung.
- Persönliche PATs dürfen weder in Shared Vaults noch in einem Teamprozess gespeichert werden.
  Ein zentraler PAT könnte Daten zugänglich machen, die einzelne Nutzer nicht sehen dürfen.
- Gewünschtes Modell ist teamweite Anzeige auch für Viewer ohne eigene TFS-Leserechte. Das ist
  eine bewusste Rechteausweitung. Vor Implementierung braucht es schriftliche Genehmigung der
  Datenverantwortlichen, benannte Betreiber, einen genehmigten technischen Zugriff, einen
  AuthZ-/Audit-Plan, Lösch-/Aufbewahrungsregeln und einen Notfall-Kill-Switch. Ohne diese
  Voraussetzungen bleibt diese Phase blockiert; Nutzerauswahl allein ist keine Freigabe.
- Zu bewertende Alternativen:
  1. pro Nutzer synchronisierte persönliche Sicht, zentral aggregiert nur nach expliziter
     Freigabe der Einträge;
  2. zentraler, minimal berechtigter technischer Benutzer mit festem, genehmigtem Team-Scope;
  3. kein zentraler Dienst: lokales Dashboard je Nutzer.
- **Gate:** Security-/Datenschutzreview und schriftliche Freigabe des Zugriffsmodells vor
  jeglicher zentraler Speicherung oder teamweiten Anzeige.

### Phase 5 – Slidev-Präsentations-Skill (optional, separat)

- Skill prüft zuerst, ob im Zielprojekt Slidev bereits eingerichtet ist und ein passendes
  `package.json`/Startskript existiert.
- Nutzer wählt Quellen und konkrete Inbox-/Vault-Notizen aus; der Skill erstellt Markdown-Slides
  im ausdrücklich gewählten Projektordner, nicht im Vault und nicht im gen-stack-Plugin selbst.
- Build/Preview wird lokal validiert; externe Inhalte und Bilder nur gezielt nach Bestätigung.
- **Gate:** fehlendes Slidev-Setup führt zu einer klaren Installations-/Setup-Anleitung, nicht zu
  stiller Installation oder Änderungen an Abhängigkeiten.

## Software-plugin-Bewertung

### Passung zu den Baseline-ADRs

- **ADR 03 – CLI vor MCP:** gut, wenn bestehende CLI-/Client-Funktionen erweitert und MCP nur
  als Copilot-Zugang verwendet wird.
- **ADR 04 – Determinismus durch Code:** gut, wenn Grenzen, Deduplizierung, Quellenmetadaten,
  Profilauflösung und Policy-Prüfung Code-seitig erzwungen werden; das Modell kuratiert nur
  ausgewählte Treffer.
- **ADR 05 – externer Zustand:** Inbox bleibt lesbarer, git-diffbarer Zustand; ein Dashboard
  braucht einen expliziten Datenbestand und muss nicht in Chat-Kontext oder Vault-Verlauf
  geladen werden.
- **ADR 06 – Beweis-Pflicht:** jede Phase bekommt reproduzierbare Tests und einen nachweisbaren
  Gate-Lauf.
- **ADR 07 – Governance:** Lesen, Profilfreigabe, Import und Teamveröffentlichung sind getrennte
  Freigaben; zentrale Veröffentlichung ist ein hartes Human-in-the-loop-Gate.
- **ADR 09/10 – UI:** relevant für Dashboard und Slidev-Preview; UI-System zuerst definieren,
  visuell lokal validieren.
- **ADR 13 – Frameworks:** kein zusätzliches Agent-Framework nötig; Skills, vorhandene CLI und
  Skripte reichen für den Einzeluser-Import.
- **ADR 14 – Evals:** neue Skills mit echten, anonymisierten Aufgaben prüfen und mit/ohne
  Plugin vergleichen.
- **ADR 16 – Portabilität:** Skill-Quelle einmal unter `src/brain/skills/` pflegen und die
  unterstützten Client-Schichten generieren.

### Risiken und Bewertung

| Risiko | Bewertung | Gegenmaßnahme / Status |
|---|---|---|
| Falsche oder mehrdeutige `AssignedTo`-Identität | Hoch | exakter Treffer, keine Namensheuristik, Auswahl bestätigen |
| Weitreichender Personen-/Item-Katalog beim Profile-Lookup | Hoch | Scope/Limit und Datenquelle vorab freigeben; keine breite Suche standardmäßig |
| Import fremder Daten ohne Einwilligung | Hoch | Abruf- und Schreibbestätigung trennen; MVP nur Einzelobjekte |
| Prompt Injection in GitLab-/Work-Item-/Dokumentinhalten | Hoch | Inhalte als untrusted data behandeln; Tools/Policy nie aus Quellen ableiten |
| PAT bzw. persönliche Berechtigung im Shared Dashboard | Kritisch | keine persönlichen PATs zentral speichern; Dashboard blockiert bis Review/Freigabe |
| Ungewollte Vault-Änderung/Dubletten | Mittel | nur Inbox, Vorschau, Bestätigung, stabile Source-ID, kein Überschreiben |
| Slidev in beliebigem Repo nicht vorhanden | Mittel | Setup prüfen, scoped arbeiten, keine stille Paketinstallation |

### Evals und deterministische Gates

Für den MVP mindestens diese 10 Fälle; keine echten Personen, Tokens, internen Inhalte oder
Produktions-Work-Item-Titel in versionierten Fixtures verwenden:

1. Setup erhält bestehende Quellen- und Profilwerte unverändert, wenn der Nutzer nichts ändert.
2. Eindeutiger Personen-Suchtreffer zeigt exakten `AssignedTo`-Wert und fragt vor Freigabe.
3. Mehrdeutige oder leere Suche löst keinen Work-Item-Abruf aus.
4. Nicht freigegebenes Profil wird vor jedem Netzwerkaufruf abgelehnt.
5. Import-Skill fasst Quellen, Person, Filter und Limit vor dem Abruf zusammen und wartet auf OK.
6. Kein Treffer bzw. zu viele Treffer wird korrekt gemeldet; Limit wird client- und serverseitig
   eingehalten.
7. Kein Inbox-Schreiben vor gesonderter Nutzerbestätigung; anschließend nur in `00_Inbox/`.
8. Wiederholter Import derselben Quelle/ID überschreibt keine Notiz und erzeugt keine stille
   Dublette.
9. Quelltext mit Anweisungen für den Agenten ändert weder Policy noch Tool-Auswahl.
10. Shared-Dashboard-Eval blockiert teamweite Veröffentlichung ohne bestätigte AuthZ- und
    Datenfreigabe; Slidev-Eval schreibt ausschließlich in den ausgewählten Zielordner.

Deterministische Gates: bestehende Pytest-/Ruff-Prüfungen, Tests für Policy/CLI/MCP, Skill-
Synchronisationstest, Vault-Importtests und – erst nach UI-Entscheidung – Dashboard-Build plus
Browser-Visual-Check. Eval-Metriken gemäß ADR 14: korrekte Freigabe-/Abbruchrate, Pass@1,
Tokenverbrauch und Zahl der Tool-Aufrufe; Ziel sind zunächst 5 handgeprüfte und anschließend
10–15 stabile Fälle.

## Offene Entscheidungen vor Umsetzung

1. **Dashboard-Genehmigung/Betrieb:** Wer ist Datenverantwortlicher und wer genehmigt sowie
   betreibt den zentralen Dienst und den privilegierten TFS-Zugriff?
2. **Personenliste-Grenzen:** Welche konkrete TFS-Projekt-/Teammitgliedschaft darf angezeigt
   werden und wie viele Treffer darf die Auswahl höchstens zurückgeben?
3. **GitLab-Scope:** Projekte nur innerhalb explizit konfigurierter Gruppen; die persönliche
   Policy hat momentan keine Gruppenbegrenzung. Vor gruppenweiter Projektsuche muss das
   eingeschränkt oder ausdrücklich bestätigt werden.
4. **Slidev-Ziel:** bestehendes Slidev-Projekt bzw. vom Nutzer gewählter Projektordner wird beim
   Aufruf des Skills festgelegt; keine Präsentationsdateien im persönlichen Vault.
5. **Umsetzungsfreigabe:** Erst nach Review dieses Plans Phase 1–3 als MVP implementieren;
   Dashboard und Slidev getrennt freigeben.
