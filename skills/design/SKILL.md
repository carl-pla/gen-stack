---
name: design
description: Legt vor dem ersten UI-Code ein eigenständiges UI-System in DESIGN.md fest (Farben, Kontraste, Typografie, Abstände, Bausteine, Motion, Referenzen), damit die Oberfläche nicht nach Standard-AI-SaaS aussieht. Verwenden bei /gen-stack:design, "ui bauen", "frontend", "dashboard", "design system", "wie soll es aussehen".
argument-hint: "[optional: Produkt / Stimmung]"
---

# DESIGN.md festlegen (ADR 09)

Kontext: $ARGUMENTS

1. `DESIGN.md` lesen. Fehlt sie: `brain project adopt . --ui --apply` legt die Vorlage an (überschreibt nichts).
2. Fragen (AskUserQuestion, höchstens 4):
   - Charakter: 3 Adjektive und 1 Anti-Ziel
   - Art der Oberfläche: Marketing, App oder datenreiches Dashboard. Für Dashboards Mantine oder Ant Design vorschlagen.
   - Hell, dunkel oder beides
   - gibt es Markenfarben oder Schriften
3. **2 deutlich verschiedene Richtungen** vorschlagen, je mit Farbtokens, Schriftpaar (Überschrift plus
   Monospace für Werte) und einem Satz zur Wirkung. Als Referenz zum Sichten Refero, Godly, Mobbin oder
   The Component Gallery nennen. Keine Bilder massenhaft laden.
4. Gewählte Richtung in `DESIGN.md` eintragen. Kontraste nachrechnen (Text mindestens 4.5:1) und das
   Ergebnis in die Tabelle schreiben.
5. Tokens als Code anlegen, z. B. CSS-Variablen oder Tailwind-Theme, damit UI-Code sie nutzen muss statt
   Werte zu erfinden. Primitives (shadcn/ui, Base UI, Radix) als kopierten Quellcode einbinden.
6. Vorschlag zum Härter-Machen: Lint-Regel gegen freie Farbwerte und Pixelmaße außerhalb der Tokens
   (z. B. stylelint `color-no-hex` außerhalb der Token-Datei).

Motion: Standard ist keine Animation. Höchstens 1–2 gezielte Effekte, in `DESIGN.md` benannt.
