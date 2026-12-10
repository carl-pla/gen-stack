---
mode: agent
agent: m365-assistent
description: Outlook-Mails und Teams-Nachrichten in die Inbox holen (nur lesen)
---
Hole relevante Mails und Teams-Nachrichten in meine Inbox. Zeitraum/Filter: ${input:filter:z. B. "7 Tage, nur Projekt X"}

1. `brain policy show`: Sind Mail/Teams freigegeben und darf in die Inbox geschrieben werden? Sonst aufhören und sagen, was fehlt.
2. Erst ansehen: `brain m365 mail list --since 7d` bzw. `brain m365 teams chats` / `brain m365 teams messages <chat>`.
3. Mir die Auswahl zeigen (Betreff, Absender, Datum). Nach OK: `brain m365 mail pull …` bzw. `brain m365 teams pull …`.
4. Nie Mails senden oder in Teams posten. Keine Inhalte in andere Dienste kopieren.
5. Danach anbieten, die Inbox einzusortieren (`/inbox-einsortieren`).
