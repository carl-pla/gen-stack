---
mode: agent
agent: wissens-scout
description: Frage an den 2brain-Vault beantworten (nur lesen)
---
Beantworte die Frage aus meinem Vault: ${input:frage}

1. Mit dem Tool `search` (oder `brain search "<begriff>" --limit 10`) passende Notizen finden, Synonyme probieren.
2. Nur die Treffer mit `read` öffnen, Zusammenhänge mit `related` (eine Ebene).
3. Antwort auf Deutsch, knapp, direkte Antwort zuerst. Quellen als `[[Dateiname]]`.
4. Trenne Notizinhalt und eigene Schlussfolgerung („Vermutung:“). Steht nichts im Vault, sag das. Nichts erfinden.
5. Nichts schreiben. Neue Infos höchstens als Vorschlag für `inbox_add` anbieten.
