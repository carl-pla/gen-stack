---
name: slidev
description: Richtet Slidev in einem separaten Projektordner (außerhalb des 2brain-Vaults) ein und erstellt Präsentationsfolien aus gezielt ausgewählten 2brain-Notizen. Verwenden bei /gen-stack:slidev, "slidev präsentation", "folien erstellen", "präsentation aus 2brain".
disable-model-invocation: true
argument-hint: "[zielordner]"
---
<!-- generiert aus src/brain/skills/slidev/SKILL.md: dort bearbeiten, nicht hier -->

# Slidev-Präsentation aus dem 2brain erstellen

Diese Aufgabe läuft in der Rolle `praesentations-autor`. Vault-Reads bleiben auf `search/read`; Schreiben erfolgt nur im bestätigten Slidev-Ordner außerhalb des Vaults.

Präsentationen liegen **immer in einem separaten Projektordner außerhalb des 2brain-Vaults**, damit
`node_modules` und Build-Artefakte den Obsidian-Vault nicht belasten.

## 1. Zielordner und Setup prüfen
- Zielordner vom User bestätigen lassen (z. B. `~/praesentationen/<thema>`, niemals im Vault und nicht im gen-stack-Repo).
- Prüfen, ob im Zielordner bereits ein Slidev-Projekt existiert (`package.json` mit `@slidev/cli` und `slides.md`).
- Prüfen, ob `node --version` und `npm --version` verfügbar sind (Node.js >= 18 empfohlen).
- **Keine stille Paketinstallation:** Fehlt Node.js oder Slidev, dem User die Optionen zeigen und Bestätigung einholen:
  1. **gen-stack-Vorlage anlegen (schnell, überschreibt nichts):**
     `brain setup slidev "<zielordner>" --titel "<Titel>"`
     Danach im Zielordner (nach OK): `npm install` und `npm run dev`.
  2. **Offizielle Slidev-Starter-Vorlage** (Quelle: `https://de.sli.dev/guide/install.html#starter-vorlage`):
     `npm init slidev@latest` (oder `pnpm create slidev` / `yarn create slidev`) im gewünschten Elternordner.

## 2. Inhalte gezielt aus dem 2brain auswählen
- Thema, Zielgruppe, Folienanzahl und gewünschte Notizen erfragen.
- Nur die genannten Notizen über `brain search` / `brain read` (oder MCP `search`/`read`) lesen.
  Gesperrte Ordner (`Passwörter/` usw.) bleiben unberührt; keine Tokens, Zugangsdaten oder nicht freigegebene
  personenbezogene Daten auf Folien übernehmen.
- Zuerst eine **Gliederung** (Folientitel + Kernpunkte) zeigen und bestätigen lassen.

## 3. Folien schreiben und lokal prüfen
- Erst nach Bestätigung `slides.md` im gewählten separaten Slidev-Ordner erzeugen oder ergänzen.
- Bestehende Dateien nicht ungefragt überschreiben; bei bestehenden Decks Änderungen vorher abstimmen.
- Lokale Prüfung im Zielordner (nur nach OK):
  - Vorschau: `npm run dev` (öffnet `http://localhost:3030/`)
  - Statischer Build: `npm run build` (prüft fehlerfreien Bau nach `dist/`)
  - PDF-Export (optional): `npm run export`
- Kurz berichten: Zielpfad, erstellte Folienanzahl, verwendete 2brain-Quellen und Startbefehl.
