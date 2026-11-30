# DESIGN.md: {{PROJEKT}}

Verbindliches UI-System (ADR 09). **Erst ausfüllen, dann UI-Code.** Agents halten sich daran, der Reviewer
prüft dagegen. Ausfüllen mit `/gen-stack:design`.

## Charakter
<!-- 3 Adjektive und 1 Anti-Ziel, z. B. "ruhig, präzise, technisch, nicht verspielt" -->

## Farben (Tokens)
| Token | Hell | Dunkel | Verwendung |
|---|---|---|---|
| `--bg` | | | Hintergrund |
| `--fg` | | | Text |
| `--muted` | | | Sekundärtext |
| `--accent` | | | eine Akzentfarbe, sparsam |
| `--danger` / `--ok` | | | Status |

Kontrast: Text mindestens 4.5:1, große Schrift mindestens 3:1.

## Typografie
- Überschriften: <ausdrucksstarke Schrift>
- Fließtext: <gut lesbare Schrift>
- Werte, Status, Code: <Monospace>
- Skala: z. B. 12 / 14 / 16 / 20 / 28 / 40

## Abstände und Raster
- Basis: 4 px. Erlaubt: 4, 8, 12, 16, 24, 32, 48, 64
- Radius: <z. B. 6 px>, überall gleich
- Maximale Textbreite: ca. 70 Zeichen

## Bausteine
- Primitives: <shadcn/ui | Base UI | Radix | React Aria>, als kopierter Quellcode im Repo
- Daten-Ansichten: <Mantine | Ant Design>, nur falls nötig
- Motion: höchstens 1–2 gezielte Effekte (Motion Primitives, Magic UI). Standard: keine Animation.

## Referenzen
<!-- 3–5 Links aus Refero, Godly, Mobbin, The Component Gallery mit je einem Satz, was übernommen wird -->

## Nicht tun
- Kein Verlauf-Hintergrund, kein Glassmorphism, keine Emoji-Icons als Standard
- Keine zweite Akzentfarbe, keine neue Schrift ohne Eintrag hier
