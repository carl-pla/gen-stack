# Feature Maps

Eine Datei je Feature. Sagt Agents sofort, wo etwas lebt und wie es geprüft wird, statt das Repo zu
durchsuchen (ADR 05). Neue Map: diese Vorlage kopieren nach `docs/features/<feature>.md`.

```markdown
# <Feature>

<1–2 Sätze: was es für Nutzer:innen tut>

## Einstiegspunkte
- `pfad/datei.py:funktion` – <Rolle>
- API: `GET /…`

## Daten
- <Tabellen, Dateien, externe Dienste>

## Prüfen
- Test: `<befehl>`
- E2E/Screenshot: `<befehl>`

## Invarianten
- <was immer gelten muss, z. B. "Summe der Posten = Rechnungsbetrag">

## Bekannte Fallen
-
```
