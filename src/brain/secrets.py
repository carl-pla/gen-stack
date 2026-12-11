"""Zugangs-Tokens für Quellen (GitLab, Azure DevOps, …): nie im Repo, nie im Vault, nie im Chat.

Reihenfolge beim Lesen: Umgebungsvariable `BRAIN_<NAME>_TOKEN` (für CI und Sonderfälle), dann der
Schlüsselbund des Betriebssystems über `keyring` (Windows: Anmeldeinformationsverwaltung,
macOS: Keychain, Linux: Secret Service). Werte werden nie ausgegeben; `status` meldet nur,
*wo* ein Token liegt.
"""

from __future__ import annotations

import os
import re

from brain.vault import BrainError

SERVICE = "synapse"
LEGACY_SERVICE = "gen-stack"  # alter Produktname, nur lesen
NAME = re.compile(r"^[a-z][a-z0-9-]{1,30}$")


def env_var(name: str) -> str:
    return f"BRAIN_{name.upper().replace('-', '_')}_TOKEN"


def _check(name: str) -> str:
    if not NAME.match(name):
        raise BrainError(f"Ungültiger Name {name!r} (klein, a-z, 0-9, -)", 2)
    return name


def _keyring():
    """keyring-Modul oder None (Extra `quellen` nicht installiert)."""
    try:
        import keyring
    except ImportError:
        return None
    return keyring


def get(name: str) -> str | None:
    name = _check(name)
    if value := os.environ.get(env_var(name)):
        return value
    kr = _keyring()
    if kr is None:
        return None
    try:
        return kr.get_password(SERVICE, name) or kr.get_password(LEGACY_SERVICE, name) or None
    except Exception:  # Backend nicht verfügbar (z. B. Linux ohne Secret Service)
        return None


def require(name: str) -> str:
    value = get(name)
    if not value:
        raise BrainError(
            f"Kein Token für {name!r}. Selbst im Terminal setzen: brain secret set {name}", 2
        )
    return value


def set_(name: str, value: str) -> None:
    name = _check(name)
    if not value.strip():
        raise BrainError("Leerer Token, nichts gespeichert", 2)
    kr = _keyring()
    if kr is None:
        raise BrainError(
            "Schlüsselbund nicht verfügbar (Paket keyring fehlt). Installieren: "
            "uv tool install --force '<synapse>[quellen]', ersatzweise Umgebungsvariable "
            f"{env_var(name)} setzen",
            2,
        )
    try:
        kr.set_password(SERVICE, name, value.strip())
    except Exception as e:
        raise BrainError(f"Schlüsselbund: {e}. Ersatzweise {env_var(name)} setzen", 2) from e


def delete(name: str) -> bool:
    name = _check(name)
    kr = _keyring()
    if kr is None:
        return False
    try:
        kr.delete_password(SERVICE, name)
    except Exception:
        return False
    return True


def where(name: str) -> str | None:
    """'env', 'schlüsselbund' oder None. Gibt nie den Wert zurück."""
    name = _check(name)
    if os.environ.get(env_var(name)):
        return "env"
    kr = _keyring()
    if kr is not None:
        try:
            if kr.get_password(SERVICE, name) or kr.get_password(LEGACY_SERVICE, name):
                return "schlüsselbund"
        except Exception:
            return None
    return None
