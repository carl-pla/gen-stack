# DESIGN.md – Dashboard-UI (lokal, `devops_dashboard.py`)

**Charakter:** klar, ruhig, präzise. **Anti-Ziel:** verspielt, bunt, laut.
**Art:** datenreiches Dashboard, reines Python/HTML (kein React, daher kein Astryx). Hell und dunkel
automatisch per `prefers-color-scheme`.

## Tokens
Alle Werte stehen als CSS-Variablen in `TOKENS` (`devops_dashboard.py`). Keine freien Farben im
übrigen CSS. Schrift: Systemschrift (CSP erlaubt keine Fremdquellen), Monospace für IDs und Werte.

| Paar | hell | dunkel | Kontrast hell / dunkel |
|---|---|---|---|
| Text auf Fläche | #17262b / #fff | #e6eef0 / #182226 | 15.6 / 13.8 |
| Gedämpfter Text | #4a5f66 / #fff | #a3b5ba / #182226 | 6.7 / 7.6 |
| Link | #00598f / #fff | #7cc4f2 / #182226 | 7.4 / 8.5 |
| Akzent (Knopf) | #fff / #006262 | #0b1a1c / #4fd0d0 | 7.2 / 9.6 |
| Status done | #145a32 / #e6f5eb | #8fe0b0 / #12301f | 7.3 / 9.2 |
| Status active | #004b83 / #e2f1fc | #9ad2f7 / #11293d | 7.8 / 9.2 |
| Status blocked | #8a1c17 / #ffebe8 | #ffb4ae / #3a1816 | 8.1 / 9.4 |
| Status other | #50400b / #fbf3d9 | #f0d98a / #34290b | 9.1 / 10.2 |

## Regeln
- Text mindestens 4.5:1. Status nie nur über Farbe: immer Text im Badge.
- Motion: keine, außer ein dezenter Hover (Rahmenfarbe, 120 ms); `prefers-reduced-motion` aus.
- Detailseite folgt der Markdown-Vorlage des Exports (`devops_export.SECTIONS`), nicht einer eigenen Struktur.

## React-Variante (Prototyp, `prototype/react-dashboard`)
**Richtung D: enterprise-dicht.** Charakter: sachlich, dicht, schnell scanbar; Anti-Ziel: dekorativ.
Astryx-Theme `neutral`, immer dunkel, Akzent Petrol `#4fd0d0` (Text `#0b1a1c` darauf, 9.6:1; Akzent
auf Fläche `#182226` 8.7:1). Layout: Astryx-Vorlage Incident Console (Liste nach TFS-Status gruppiert,
Details rechts, Breite ziehbar). Rechts stehen die sieben Abschnitte der Markdown-Vorlage. Animation: nur
die von Astryx mitgebrachte (Pulsieren entfällt, kein Eigenbau).
