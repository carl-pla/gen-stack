# Evidence Bundles

Beweis-Pflicht (ADR 06). Je Task ein Ordner `.agents/evidence/<task>/`:

- `repro.md`: von `/gen-stack:how`. Befehl, Ausgabe (gekürzt), erwartetes vs. tatsächliches Verhalten, ggf. Screenshot.
- `why.md`: von `/gen-stack:why`. Root Cause mit Datei und Zeile.
- `verify.md`: von `/gen-stack:verify`. Derselbe Befehl, jetzt grün, plus Gate-Ausgabe.

`.agents/gate.py` blockiert `git merge`, solange ein Ordner `repro.md` ohne `verify.md` enthält.
