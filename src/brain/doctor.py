"""`brain doctor`: prüft die Einrichtung, nur lesend.

Jeder Fehler kommt mit einem konkreten nächsten Schritt.

Gedacht für den Abschluss des Setups (beide Clients) und für die Fehlersuche.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from brain import policy as pol
from brain.vault import BrainError

OK, FEHLER, INFO = "ok", "fehler", "info"
SYMBOL = {OK: "✓", FEHLER: "✗", INFO: "•"}


@dataclass(frozen=True)
class Check:
    status: str
    text: str
    hinweis: str = ""


def _has(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def _json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def check_install() -> list[Check]:
    out = []
    if shutil.which("brain"):
        out.append(Check(OK, "brain ist im PATH"))
    else:
        out.append(Check(FEHLER, "brain ist nicht im PATH (MCP-Server startet so nicht)",
                         "uv tool update-shell, danach neues Terminal"))  # fmt: skip
    if _has("mcp"):
        out.append(Check(OK, "MCP-Paket installiert"))
    else:
        out.append(Check(FEHLER, "MCP-Paket fehlt (Copilot kann brain nicht nutzen)",
                         "uv tool install --force '<gen-stack>[m365,mcp,quellen]'"))  # fmt: skip
    if _has("keyring"):
        out.append(Check(OK, "Schlüsselbund verfügbar (für Zugangs-Tokens)"))
    else:
        out.append(Check(INFO, "Schlüsselbund-Paket fehlt, Tokens nur über Umgebungsvariablen",
                         "Extra [quellen] installieren"))  # fmt: skip
    return out


def check_policy(policy: pol.Policy) -> list[Check]:
    if policy.quelle is None:
        return [Check(FEHLER, "Keine policy.toml gefunden (es gelten sichere Defaults)",
                      "brain policy init --vault <pfad>")]  # fmt: skip
    out = [Check(OK, f"Policy: {policy.quelle} (Schreibmodus {policy.modus})")]
    if not policy.vault:
        out.append(
            Check(FEHLER, "Policy hat keinen Vault-Pfad", "brain policy init --edit --vault <pfad>")
        )
    return out


def check_vault(policy: pol.Policy) -> list[Check]:
    if not policy.vault:
        return []
    root = Path(policy.vault).expanduser()
    if not root.is_dir():
        return [Check(FEHLER, f"Vault fehlt: {root}", "brain setup vault <pfad>")]
    out = [Check(OK, f"Vault: {root}")]
    for name in ("AGENTS.md", "00_Inbox"):
        if not (root / name).exists():
            out.append(Check(FEHLER, f"{name} fehlt im Vault", f'brain setup vault "{root}"'))
    mcp = _json(root / ".vscode" / "mcp.json")
    if mcp and "brain" in (mcp.get("servers") or {}):
        out.append(Check(OK, "Copilot: MCP-Server brain in .vscode/mcp.json"))
    else:
        out.append(
            Check(FEHLER, "Copilot: .vscode/mcp.json ohne Server brain", "brain policy apply")
        )
    if (root / ".claude" / "settings.local.json").is_file():
        out.append(Check(OK, "Claude Code: Rechte in .claude/settings.local.json"))
    else:
        out.append(Check(INFO, "Claude Code: keine .claude/settings.local.json im Vault",
                         "brain policy apply (bei --global ist das normal)"))  # fmt: skip
    return out


def check_m365(policy: pol.Policy) -> list[Check]:
    if not policy.m365.aktiv:
        return [Check(INFO, "Outlook/Teams: aus")]
    out = []
    if not (policy.m365.tenant_id and policy.m365.client_id):
        out.append(Check(FEHLER, "Outlook/Teams: Tenant- oder Client-ID fehlt",
                         "brain policy init --edit --tenant-id … --client-id …"))  # fmt: skip
    if not _has("msal"):
        out.append(Check(FEHLER, "Outlook/Teams: Paket msal fehlt", "Extra [m365] installieren"))
    if not out:
        out.append(Check(OK, "Outlook/Teams: konfiguriert (Login testen: brain m365 whoami)"))
    return out


def check_quellen(policy: pol.Policy, online: bool = True) -> list[Check]:
    from brain import quellen, secrets

    out = []
    for name, label in pol.QUELLE_NAMEN.items():
        cfg: pol.Quelle = getattr(policy, name)
        if not cfg.aktiv:
            continue
        if not cfg.url:
            out.append(
                Check(
                    FEHLER,
                    f"{label}: url fehlt",
                    f"brain policy init --edit --{pol.QUELLE_CLI[name]}-url …",
                )
            )
            continue
        needs_token = name != "fluidtopics"
        if needs_token and not secrets.where(name):
            out.append(Check(FEHLER, f"{label}: kein Token",
                             f"selbst im Terminal: brain secret set {name}"))  # fmt: skip
            continue
        if not online:
            out.append(Check(INFO, f"{label}: konfiguriert (Verbindung nicht geprüft)"))
            continue
        try:
            c = quellen.client(name, policy)
            if name == "fluidtopics":
                c.suche("test", limit=1)
                detail = "Suche funktioniert"
            else:
                detail = "angemeldet" if any(c.ich().values()) else "verbunden"
            out.append(Check(OK, f"{label}: {detail} ({cfg.url})"))
        except BrainError as e:
            out.append(Check(FEHLER, f"{label}: {e}", "URL und Token prüfen"))
    return out


def run(policy: pol.Policy | None = None, online: bool = True) -> list[Check]:
    try:
        policy = policy or pol.load()
    except BrainError as e:
        return [*check_install(), Check(FEHLER, str(e), "policy.toml korrigieren")]
    return [*check_install(), *check_policy(policy), *check_vault(policy), *check_m365(policy),
            *check_quellen(policy, online)]  # fmt: skip


def format_text(checks: list[Check]) -> str:
    lines = []
    for c in checks:
        lines.append(f"{SYMBOL[c.status]} {c.text}")
        if c.hinweis and c.status != OK:
            lines.append(f"    → {c.hinweis}")
    return "\n".join(lines)
