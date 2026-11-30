# ADR-09: Eigenständiges UI-System

Status: angenommen (2026-11-30) · Quelle: `docs/wissen/agent-architektur-quellen.md`

## Kontext
Generierte UIs sehen ohne Vorgaben gleich aus (AI-SaaS-Look).

## Entscheidung
Vor dem ersten UI-Code entsteht eine `DESIGN.md` mit Farben, Kontrasten, Typografie (ausdrucksstarke Überschrift plus Monospace für Werte und Status), Abständen und Motion-Regeln.
- Bausteine: kopierbare Primitives (shadcn/ui, Base UI, Radix, React Aria)
- Motion: sparsam (Motion Primitives, Magic UI)
- Daten-Dashboards: Mantine oder Ant Design
- Referenzen zum Sichten vorher: Refero, Godly, Mobbin, The Component Gallery

## Konsequenzen
Gilt nur für Projekte mit UI. Der Reviewer prüft UI-Änderungen gegen `DESIGN.md`.

## Durchgesetzt durch
Skill `design`, Template `DESIGN.md`.
