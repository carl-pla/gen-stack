// Beispieldaten (Platzhalter, keine echten Work Items)
export const items = [
  {id: 101, titel: 'Neue Tooltips für Antriebsparametrierung', status: 'Active', doku: 'doku-in-bearbeitung', url: 'https://example.test/101'},
  {id: 102, titel: 'Bug: Hilfe-Link im Diagnosedialog defekt', status: 'Resolved', doku: 'doku-im-review', url: 'https://example.test/102'},
  {id: 103, titel: 'Übersetzung Safety-Kapitel', status: 'Blocked', doku: 'Nicht gesetzt', url: ''},
];
export const sections = [
  ['🫆 Verortung / ID', 'Topic-Verortung, SIPS-ID, Ablageort Zieldoku', 'Azure-Item: https://example.test/101\nID: 101 · Typ: Task'],
  ['📍 Aktueller Stand / Nächster Schritt', 'Was ist fertig, was steht an, worauf warten wir?', 'Status: Active · Doku-Status: doku-in-bearbeitung'],
  ['🤝 Entscheidungen, Absprachen, Anmerkungen', 'Ergebnisse mit Datum und Ansprechpartner', ''],
  ['✅ To-dos und offene Fragen', 'Aufgaben; bei Rückfragen Empfänger und Datum', 'Prüfen, ob Tooltips notwendig: Ja / Nein'],
  ['🔤 Terminologie', 'Begriffe und UI-Bezeichnungen', ''],
  ['🛠️ Fachliche Grundlagen', 'Auszüge aus der FSpec, eigene Zusammenfassung', 'Tooltips für 12 Parameter ergänzen.'],
  ['❓ Offene Fragen', 'Frage, angefragt bei, Datum und Antwort', ''],
];
