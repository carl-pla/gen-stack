// Beispieldaten nur für `npm run dev` (Platzhalter, keine echten Work Items).
import type {Detail, Item, Overview} from './api';

const SECTIONS: [string, string, string][] = [
  ['verortung', '🫆 Verortung / ID', 'Topic-Verortung, SIPS-ID, Ablageort Zieldoku'],
  ['stand', '📍 Aktueller Stand / Nächster Schritt', 'Was ist fertig, was steht an, worauf warten wir?'],
  ['entscheidungen', '🤝 Entscheidungen, Absprachen, Anmerkungen', 'Ergebnisse mit Datum und Ansprechpartner'],
  ['todos', '✅ To-dos und offene Fragen', 'Aufgaben; bei Rückfragen Empfänger und Datum'],
  ['terminologie', '🔤 Terminologie', 'Begriffe und UI-Bezeichnungen'],
  ['grundlagen', '🛠️ Fachliche Grundlagen', 'Auszüge aus der FSpec, eigene Zusammenfassung'],
  ['fragen', '❓ Offene Fragen', 'Frage, angefragt bei, Datum und Antwort'],
];

const item = (id: number, title: string, status: string, statusClass: Item['statusClass'], doku: string, assignee: string): Item => ({
  id, title, status, statusClass, doku, assignee, url: `https://example.test/${id}`,
});

const ITEMS: Item[] = [
  item(101, 'Neue Tooltips für Antriebsparametrierung', 'Active', 'active', 'In Bearbeitung', 'A. Beispiel'),
  item(104, 'Hilfetext Inbetriebnahme-Assistent', 'Active', 'active', 'In Bearbeitung', 'B. Muster'),
  item(103, 'Übersetzung Safety-Kapitel', 'Blocked', 'blocked', 'Nicht gesetzt', 'A. Beispiel'),
  item(102, 'Bug: Hilfe-Link im Diagnosedialog defekt', 'Resolved', 'done', 'Im Review', 'C. Probe'),
  item(99, 'Release-Notes 2026.4', 'Resolved', 'done', 'In Übersetzung', 'B. Muster'),
];

export const mockOverview = (): Overview => ({
  csrf: 'mock',
  department: 'DI AUT SP SYS IM 4',
  updated: '11.12.2026 09:30',
  items: ITEMS,
});

export function mockDetail(id: number): Detail {
  const found = ITEMS.find(i => i.id === id) ?? ITEMS[0];
  return {
    id: found.id, title: found.title, type: 'Task', status: found.status,
    statusClass: found.statusClass, doku: found.doku, assignee: found.assignee,
    tags: 'doku-in-bearbeitung', url: found.url, canExport: true,
    target: `AzureDevOps_Items/Task/Export ${found.id}.md`, files: null,
    sections: SECTIONS.map(([key, title, hint]) => ({
      key, title, hint,
      value: key === 'verortung' ? `Azure-Item: ${found.url}\nID: ${found.id} · Typ: Task` : '',
    })),
    standardTodos: ['Prüfen, ob Tooltips notwendig: Ja / Nein', 'Text in Onlinehilfe erstellt'],
    originals: [{label: 'Beschreibung', source: 'System.Description', text: 'Beispieltext.'}],
    history: 'Beispiel-Ereignis', additional: [], notice: '', exportPath: '', commands: [],
  };
}

export function mockPost(id: number, action: 'attachments' | 'export', sections: Record<string, string>): Detail {
  const base = mockDetail(id);
  base.sections = base.sections.map(s => ({...s, value: sections[s.key] ?? s.value}));
  if (action === 'attachments') {
    base.files = [{name: 'beispiel.png', status: 'gespeichert', detail: '', path: 'anhaenge/beispiel.png'}];
    base.notice = '1 Anhangsdatei(en) verarbeitet, 0 mit Hinweis oder Fehler. (Beispiel)';
  } else {
    base.exportPath = base.target;
    base.notice = `Export gespeichert: ${base.target}. (Beispiel, nichts geschrieben)`;
    base.commands = [{id: 'cmd-copilot', label: 'Copilot in VS Code: Befehl', text: '/devops-topics'}];
  }
  return base;
}
