---
name: inbox-einsortieren
description: Sortiert Rohnotizen aus 00_Inbox/ des 2brain-Vaults ein, im Rahmen der Guardrails (Policy). Schlägt Zielordner und Frontmatter vor, zeigt Trockenläufe und führt erst nach OK aus. Verwenden bei /gen-stack:inbox-einsortieren, "inbox einsortieren", "einsortieren", "inbox verarbeiten".
disable-model-invocation: true
---
<!-- generiert aus src/brain/skills/inbox-einsortieren/SKILL.md: dort bearbeiten, nicht hier -->

# Inbox einsortieren

Diese Aufgabe läuft in der Rolle `inbox-kurator`. `--apply` ist erst nach Trockenlauf und Freigabe erlaubt.

Regeln und `## Eigene Zuordnungen` stehen in `AGENTS.md` im Vault: zuerst `brain read AGENTS`.

## 1. Rechte klären
`brain policy show --json` → `schreiben.modus`:
- `aus` oder `inbox`: Einsortieren ist gesperrt. Nur einen **Vorschlag** als Liste machen (Notiz → Ordner, Felder)
  und sagen, dass dafür `einsortieren` nötig ist (`/gen-stack:setup rechte`).
- `einsortieren`: `brain set` + `brain move`, erst Trockenlauf, `--apply` nach OK.
- `voll`: zusätzlich bestehende Notizen ergänzen (Backlinks, Gesprächsnotizen), jede Änderung braucht OK.

## 2. Eingang sammeln
`brain search "" --folder 00_Inbox` listet die Inbox. Jede Notiz mit `brain read` lesen (README überspringen).
Nichts da → kurz melden und aufhören.
Liegt eine Notiz `Vorschlag YYYY-MM-DD` vom Auto-Lauf dort: zuerst sie prüfen, die Befehle daraus als Trockenlauf zeigen und nach OK
mit `--apply` ausführen; danach die Vorschlagsnotiz selbst einsortieren oder archivieren lassen (nicht löschen).

## 3. Zuordnen
Erst `## Eigene Zuordnungen` aus AGENTS.md, dann:

| Inhalt | Ziel |
|---|---|
| Person | `02_Bereiche/Netzwerk/Personen/` (type `person`) |
| Team, Firma, Institution | `02_Bereiche/Netzwerk/Organisationen/` (type `organisation`) |
| Gespräch | `02_Bereiche/Netzwerk/Gespräche/` (type `gespraech`) |
| Vorhaben mit Ende | `01_Projekte/` (type `projekt`) · Idee: `01_Projekte/_Ideen/` (type `idee`) |
| Dauerhafter Bereich | `02_Bereiche/<Bereich>/` (type `bereich`) |
| Zeitloses Wissen | `03_Wissen/<Unterordner>/` (type `wissen`) |
| Mail/Teams-Rohnotiz (`Quelle: Outlook`/`Teams`) | Inhalt extrahieren: Person, Projekt, To-do → passende Notiz; Rohnotiz danach nach `00_Inbox/archiv/` (Ordner muss existieren) |

Vorher mit `brain search` prüfen, ob Person oder Thema schon existiert (auch Schreibvarianten). Gibt es sie schon:
Ergänzung nur vorschlagen (bzw. in `voll` nach OK eintragen), keine Dublette anlegen.
`brain move` legt keine Ordner an. Fehlt einer, dem User sagen.

## 4. Trockenlauf zeigen, dann ausführen
Pro Notiz: `brain set "<notiz>" type=… status=aktiv up="[[MOC …]]" tags="…"`, dann `brain move "<notiz>" "<ordner>"`.
Alle Trockenläufe als Liste zeigen. Nach OK dieselben Befehle mit `--apply` (erst `set`, dann `move`).

## 5. Prüfen und berichten
Ist Dateizugriff erlaubt: im Vault `python scripts/vault_checks.py --all`. Bericht: was wohin, offene Fragen
(Unklares wörtlich zitieren, nicht raten), Vorschläge, die wegen der Rechte nicht ausgeführt wurden.

## Auto-Lauf (geplant)
Beauftragt eine Routine ausdrücklich den „Auto-Lauf", gibt es keine Freigabe: Schritte 1–3 normal, Schritt 4 nur als Trockenlauf,
nie `--apply`. Das Ergebnis ist **eine** Notiz `brain inbox add --title "Vorschlag YYYY-MM-DD"` mit Liste Notiz → Ziel, Feldern und
`## Offene Fragen`. Leere Inbox: nichts tun. Keine Websuche, keine Netzwerk-/Siemens-Inhalte im Bericht. Die Ausführung folgt erst
durch `/gen-stack:inbox-einsortieren` mit OK.
