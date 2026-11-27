# Microsoft 365: App-Registrierung (Text für den IT-Antrag)

gen-stack liest Outlook-Mails und Teams-Nachrichten **im Namen der angemeldeten Person** (delegierte Rechte) über
Microsoft Graph. Dafür braucht es eine eigene App-Registrierung in Entra ID. Eine Registrierung reicht für alle
Kolleg:innen; jede Person meldet sich selbst an und sieht nur ihre eigenen Daten.

> Bitte keine fremden First-Party-Client-IDs (z. B. Graph Explorer, Azure CLI) in Skripten verwenden.
> Das umgeht die Freigabeprozesse und verstößt in der Regel gegen die Richtlinien.

## Antrag (zum Kopieren)

**Zweck:** Lokales Werkzeug für Mitarbeitende, das eigene Mails und Teams-Nachrichten lesend abruft und als Notizen
in einem lokalen Wissensspeicher (Obsidian-Vault) ablegt. Kein Server, keine Speicherung bei Dritten, keine
Schreib- oder Senderechte.

| Einstellung | Wert |
|---|---|
| Kontotyp | Nur Konten in diesem Organisationsverzeichnis (Single Tenant) |
| Plattform | Mobile- und Desktopanwendungen (Public Client) |
| Redirect-URI | `http://localhost` |
| „Allow public client flows“ | **Ja** (Device-Code-Login) |
| Client-Secret / Zertifikat | **keins** (Public Client) |

**Delegierte Berechtigungen (Microsoft Graph):**

| Berechtigung | Wofür | Admin-Consent |
|---|---|---|
| `User.Read` | Anmeldung, Name anzeigen | nein |
| `Mail.Read` | eigene Mails lesen | nein* |
| `Chat.Read` | eigene Teams-Chats lesen | nein* |
| `Team.ReadBasic.All` | Liste der eigenen Teams | nein* |
| `Channel.ReadBasic.All` | Kanäle der eigenen Teams | nein* |
| `ChannelMessage.Read.All` | Kanalnachrichten lesen | **ja** |
| `offline_access` | Anmeldung erneuern ohne neuen Login | nein |

\* Viele Organisationen erlauben keine Benutzer-Zustimmung und verlangen für alle Rechte einen Admin-Consent.
Ohne `ChannelMessage.Read.All` funktionieren Mail und Chats trotzdem, nur Kanalnachrichten nicht
(dann in der Policy `teams` nur für Chats nutzen bzw. Kanäle weglassen).

## Nach der Freigabe

Von der IT kommen **Tenant-ID** und **Client-ID** (Application ID). Beides ist kein Geheimnis.

```bash
brain policy init --edit --m365 --tenant-id <TENANT-ID> --client-id <CLIENT-ID> --mail lesen --teams lesen
brain policy apply
brain m365 login      # Code im Browser eingeben
brain m365 whoami
```

Der Token-Cache liegt verschlüsselt im gen-stack-Konfigordner (Windows DPAPI, macOS Keychain, Linux libsecret),
nie im Vault. Abmelden: `brain m365 logout`.

## Datenschutz

- Nur lesen. Senden, Antworten, Verschieben oder Posten ist nicht implementiert.
- `brain m365 … pull` legt Inhalte als Markdown in `00_Inbox/` ab. Das Inbox-Archiv ist per `.gitignore` ausgeschlossen.
  Den Vault nur in private, interne Repos synchronisieren.
- E-Mail-Adressen werden beim Rendern entfernt, Safelinks aufgelöst und Tracking-Parameter gelöscht.
- Inhalte gehen beim Verarbeiten an das genutzte Sprachmodell. Nur gemäß Informationsklassifizierung verwenden.
