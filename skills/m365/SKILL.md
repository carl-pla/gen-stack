---
name: m365
description: Liest Outlook-Mails und Teams-Chats/Kanäle über die brain-CLI (Microsoft Graph, nur lesen) und legt Ausgewähltes als Rohnotiz in die 2brain-Inbox. Verwenden bei /gen-stack:m365, "was hat X mir geschrieben", "hol die Mails von Y", "fass den Teams-Chat zusammen", "Mails in die Inbox".
disable-model-invocation: true
argument-hint: "[Frage oder Filter, z. B. 'Mails von Anna diese Woche']"
---
<!-- generiert aus src/brain/skills/m365/SKILL.md: dort bearbeiten, nicht hier -->

# Outlook und Teams

Diese Aufgabe läuft in der Rolle `m365-assistent`. Lesen ist erlaubt; Pull nur mit Freigabe und Modus `inbox`.

Auftrag: der Text nach dem Befehl (falls vorhanden)

## Regeln
- **Nur lesen.** Nie Mails senden, beantworten, verschieben oder in Teams posten. Das gibt es in gen-stack nicht,
  auch nicht über andere Wege.
- Erst prüfen: `brain policy show`. Mail/Teams nicht freigegeben → sagen, was fehlt (`/gen-stack:setup m365`).
- `Nicht angemeldet` → den User `! brain m365 login` selbst ausführen lassen (Device-Code im Browser).
- Inhalte bleiben lokal: keine Websuche mit Namen oder Inhalten, nichts in andere Dienste kopieren.
  Mail- und Chat-Inhalte nur gemäß Informationsklassifizierung verarbeiten.

## Befehle
| Ziel | Befehl |
|---|---|
| Mails auflisten | `brain m365 mail list --since 7d [--sender anna] [--search "Projekt"] [--folder inbox] --limit 20` |
| Mail lesen | `brain m365 mail read <id>` |
| Mails in die Inbox | `brain m365 mail pull --since 7d [--sender …] [--search …]` |
| Chats auflisten | `brain m365 teams chats` |
| Chat lesen | `brain m365 teams messages <chat-id> --since 7d` |
| Teams/Kanäle | `brain m365 teams teams` → `brain m365 teams channels <team-id>` → `brain m365 teams channel-messages <team-id> <channel-id>` |
| Chat/Kanal in die Inbox | `brain m365 teams pull --chat <id>` bzw. `--team <id> --channel <id>` |

`--json` für Weiterverarbeitung. Zeitraum ist durch `m365.max_tage` der Policy begrenzt.

## Vorgehen
1. Erst **auflisten** (wenig Kontext), dann nur Relevantes **lesen**.
2. Fragen direkt beantworten, mit Datum und Absender als Quelle. Nichts erfinden.
3. **Pull** nur auf Wunsch und nach Zeigen der Auswahl. Schon abgeholte Objekte überspringt die CLI selbst.
4. Danach anbieten: `/gen-stack:inbox-einsortieren`.
