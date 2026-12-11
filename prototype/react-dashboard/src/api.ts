// Anbindung an den lokalen Python-Server (src/brain/devops_dashboard.py).
// Im Vite-Dev-Server (npm run dev) gibt es ihn nicht; dort liefert mock.ts Beispieldaten.
import {mockDetail, mockOverview, mockPost} from './mock';

export type StatusClass = 'active' | 'blocked' | 'done' | 'other';

export interface Item extends Record<string, unknown> {
  id: number;
  title: string;
  status: string;
  statusClass: StatusClass;
  doku: string;
  assignee: string;
  url: string;
}

export interface Overview {
  csrf: string;
  department: string;
  updated: string;
  items: Item[];
}

export interface Section {
  key: string;
  title: string;
  hint: string;
  value: string;
}

export interface FileResult {
  name: string;
  status: string;
  detail: string;
  path: string;
}

export interface Detail {
  id: number;
  title: string;
  type: string;
  status: string;
  statusClass: StatusClass;
  doku: string;
  assignee: string;
  tags: string;
  url: string;
  canExport: boolean;
  target: string;
  files: FileResult[] | null;
  sections: Section[];
  standardTodos: string[];
  originals: {label: string; source: string; text: string}[];
  history: string | null;
  additional: {label: string; field: string; value: string}[] | null;
  notice: string;
  exportPath: string;
  commands: {id: string; label: string; text: string}[];
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body.error ?? `Anfrage fehlgeschlagen (${response.status}).`);
  }
  return body as T;
}

// Nur der Vite-Dev-Server (ohne Python-Backend) darf auf Beispieldaten ausweichen.
const useMock = import.meta.env.DEV;

export const loadOverview = (): Promise<Overview> =>
  useMock ? Promise.resolve(mockOverview()) : request('/api/items');

export const loadDetail = (id: number): Promise<Detail> =>
  useMock ? Promise.resolve(mockDetail(id)) : request(`/api/item/${id}`);

export const runAction = (
  id: number,
  action: 'attachments' | 'export',
  csrf: string,
  sections: Record<string, string>,
): Promise<Detail> =>
  useMock
    ? Promise.resolve(mockPost(id, action, sections))
    : request(`/api/item/${id}/${action}`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf},
        body: JSON.stringify({sections}),
      });
