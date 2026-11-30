# Spiegelung code.siemens → GitHub

**Primär** ist `https://code.siemens.com/carl.placek/gen-stack`. Dort wird entwickelt, dort läuft CI.
`github.com/carl-pla/gen_stack` (Unterstrich!) ist ein reiner Spiegel, dort wird nie direkt gepusht.

## Vor dem Einrichten klären
- **Freigabe:** Darf der Code nach außen gespiegelt werden (Open-Source- bzw. Export-Richtlinien)? Das Repo
  enthält keine Tenant- oder Client-IDs und keine personenbezogenen Daten (Regel in `AGENTS.md`), trotzdem vorher klären.
- Der GitHub-Repo enthält noch den alten Stand (brain-CLI-Vorstufe). Der erste Mirror-Lauf schlägt fehl, wenn die
  Historien auseinanderlaufen. Den alten Stand vorher archivieren, z. B. als Branch `archiv-alt` oder als
  eigenes Repo `gen_stack-alt`.

## Einrichten (einmalig, GitLab-UI)
1. GitHub: Fine-grained Personal Access Token nur für `carl-pla/gen_stack`, Berechtigung *Contents: Read and write*.
2. GitLab: *Settings → Repository → Mirroring repositories*
   - URL: `https://github.com/carl-pla/gen_stack.git`
   - Richtung: **Push**
   - Authentifizierung: Benutzername `carl-pla`, Passwort = Token
   - *Mirror only protected branches* aktivieren (nur `main`)
3. *Update now* klicken, danach auf GitHub prüfen.

Es entsteht keine doppelte Pflege: Jeder Push auf `main` in GitLab landet automatisch auf GitHub.
Installation für andere aus dem Spiegel: `/plugin marketplace add carl-pla/gen_stack`, dann `/plugin install gen-stack@gen-stack`.
