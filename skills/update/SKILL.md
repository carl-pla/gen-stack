---
name: update
description: Prüft und aktualisiert gen-stack und die brain-CLI nach Bestätigung, ohne persönliche Policy oder Vault zu verändern. Verwenden bei /gen-stack:update, "gen-stack aktualisieren", "brain update", "neueste gen-stack Version".
disable-model-invocation: true
---
<!-- generiert aus src/brain/skills/update/SKILL.md: dort bearbeiten, nicht hier -->

# gen-stack aktualisieren

Dieser Skill wird ausdrücklich gestartet. Er läuft nicht automatisch im Hintergrund. Behandle Plugin,
`brain`-CLI und laufenden MCP-Server als getrennte Komponenten.

## 1. Installation und Quelle feststellen

- `brain --version`, `uv --version` und `uv tool list` prüfen. Fehlt ein Befehl, den Fehler melden und
  `/gen-stack:setup` anbieten. Keine Pakete installieren oder Einstellungen ändern.
- Die Herkunft der CLI anhand des `gen-stack`-Eintrags in der uv-Tool-Installation und ihrer
  Installationsmetadaten feststellen. Bei Bedarf `uv tool dir` verwenden. Nur Herkunft, Pfad,
  Versionsnummer und ob die Installation editierbar ist ausgeben; nie Tokens oder URLs mit
  Zugangsdaten ausgeben. Herkunft unklar: anhalten und den Nutzer fragen.
- Falls die CLI editierbar aus einem Git-Checkout installiert ist: dort Branch und Arbeitsbaum mit
  `git status --short --branch` und Commit mit `git rev-parse HEAD` prüfen. Bei uncommitteten
  Änderungen oder einem anderen Branch als `main` nichts aktualisieren; Zustand melden und um
  Entscheidung bitten. Nie Änderungen zurücksetzen, stashen oder den Branch wechseln.
- Die installierte Plugin-Version getrennt von der CLI-Version betrachten. Identische Versionsnummern
  beweisen nicht, dass die gleichen Commits verwendet werden: Bei Git-Quellen den Quell-Commit
  vergleichen, falls er feststellbar ist.

## 2. Update vorschlagen

- Die neueste Version nur aus der bereits verwendeten, vertrauenswürdigen Quelle bestimmen. Für
  einen Git-Checkout den Commit des konfigurierten Remote-`main` mit `git ls-remote --heads <remote>
  main` vergleichen. `ls-remote` verändert den Checkout nicht. Bei einer fest angepinnten Version,
  anderem Branch oder unbekannter Quelle keine Umstellung erraten; Nutzerentscheidung einholen.
- Aktuellen Stand, verfügbaren Stand, Installationsart und geplante Schritte nennen. Wenn die
  verfügbare Version nicht zuverlässig ermittelt werden kann, das ausdrücklich sagen; kein Update
  als erfolgreich behaupten.
- Vor jedem Update die ausdrückliche Bestätigung einholen. Ein Abbruch lässt Installation, Policy,
  Vault und Plugin unverändert.

## 3. Nach Bestätigung aktualisieren

- Bei einer normalen uv-Tool-Installation aus der gewünschten Quelle `uv tool upgrade gen-stack`
  ausführen. Besteht eine Versions- oder Git-Ref-Pin, erst nach gesonderter Entscheidung ändern.
- Bei einem sauberen editierbaren Checkout auf `main` nach Bestätigung dort
  `git pull --ff-only <remote> main` ausführen. Schlägt das fehl, Fehlermeldung zeigen und stoppen.
  Keine Konflikte automatisch lösen. Änderungen im Checkout können sofort wirksam werden; die
  installierte Paket-Metadatenversion kann trotzdem veraltet sein. In diesem Fall eine separate
  Bestätigung zum Neuinstallieren der editierbaren CLI einholen und die bisher verwendeten Extras
  beibehalten; niemals ungefragt auf eine andere Installationsart oder Quelle wechseln.
- Das Copilot- oder Claude-Plugin ist getrennt installiert. Falls der Client eine verlässliche
  Update-Funktion bereitstellt, diese nur nach Bestätigung ausführen; ansonsten den Nutzer auf
  dessen Plugin-Verwaltung und die nötigen manuellen Update-/Neustartschritte hinweisen. Nicht
  behaupten, das Plugin sei aktualisiert, solange dies nicht geprüft ist.
- Niemals `brain policy init`, `brain policy apply`, `brain setup vault` oder `brain secret` für
  dieses Update ausführen. Persönliche Policy, Tokens und Vault bleiben unverändert.

## 4. Ergebnis prüfen

- Nach erfolgreichem Update `brain --version` und, wo möglich, den tatsächlich verwendeten
  Quell-Commit prüfen. Abweichungen zwischen Paketmetadaten und Code ausdrücklich melden.
- Den laufenden `brain`-MCP-Server nur über eine verfügbare Client-Funktion neu starten. Ist dies
  nicht möglich, dem Nutzer in VS Code `MCP: List Servers` → `brain` → **Restart** nennen.
- Ergebnis getrennt für CLI, Plugin und MCP berichten: aktualisiert, nicht erforderlich, manuell
  erforderlich oder fehlgeschlagen. Keine Work Items oder anderen Quelldaten für die Prüfung abrufen.
