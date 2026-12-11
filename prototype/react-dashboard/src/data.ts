// Beispieldaten (Platzhalter, keine echten Work Items)
export const SECTION_TITLES = [
  ['🫆 Verortung / ID', 'Topic-Verortung, SIPS-ID, Ablageort Zieldoku'],
  ['📍 Aktueller Stand / Nächster Schritt', 'Was ist fertig, was steht an, worauf warten wir?'],
  ['🤝 Entscheidungen, Absprachen, Anmerkungen', 'Ergebnisse mit Datum und Ansprechpartner'],
  ['✅ To-dos und offene Fragen', 'Aufgaben; bei Rückfragen Empfänger und Datum'],
  ['🔤 Terminologie', 'Begriffe und UI-Bezeichnungen'],
  ['🛠️ Fachliche Grundlagen', 'Auszüge aus der FSpec, eigene Zusammenfassung'],
  ['❓ Offene Fragen', 'Frage, angefragt bei, Datum und Antwort'],
] as const;

const mk = (id: number, titel: string, typ: string, status: string, doku: string, wer: string) => ({
  id: String(id), title: titel, typ, status, doku, zugewiesen: wer,
  changed: '2026-12-10T09:30:00Z', url: `https://example.test/${id}`,
  sections: [
    `Azure-Item: https://example.test/${id}\nID: ${id} · Typ: ${typ}`,
    `Status: ${status} · Doku-Status: ${doku}`,
    '', 'Prüfen, ob Tooltips notwendig: Ja / Nein', '', 'Auszug aus der FSpec …', '',
  ],
});

export const ITEMS = [
  mk(101, 'Neue Tooltips für Antriebsparametrierung', 'Task', 'Active', 'doku-in-bearbeitung', 'A. Beispiel'),
  mk(104, 'Hilfetext Inbetriebnahme-Assistent', 'Task', 'Active', 'doku-in-bearbeitung', 'B. Muster'),
  mk(103, 'Übersetzung Safety-Kapitel', 'Task', 'Blocked', 'Nicht gesetzt', 'A. Beispiel'),
  mk(102, 'Bug: Hilfe-Link im Diagnosedialog defekt', 'Bug', 'Resolved', 'doku-im-review', 'C. Probe'),
  mk(99, 'Release-Notes 2026.4', 'Task', 'Resolved', 'doku-in-uebersetzung', 'B. Muster'),
] as any[];
