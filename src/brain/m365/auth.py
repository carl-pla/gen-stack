"""Anmeldung per Device Code (MSAL) mit eigener Entra-App-Registrierung.

Token-Cache verschlüsselt über msal-extensions (Windows DPAPI, macOS Keychain, Linux libsecret).
Für Tests: Umgebungsvariable SYNAPSE_GRAPH_TOKEN überspringt MSAL.
"""

from __future__ import annotations

import os
import sys

from brain import policy as pol
from brain.vault import BrainError

ENV_TOKEN = "SYNAPSE_GRAPH_TOKEN"
LEGACY_ENV_TOKEN = "GENSTACK_GRAPH_TOKEN"  # alter Produktname
CACHE_FILE = "m365_token_cache.bin"
SCOPES = {
    "mail": ["Mail.Read"],
    "teams": [
        "Chat.Read",
        "Team.ReadBasic.All",
        "Channel.ReadBasic.All",
        "ChannelMessage.Read.All",
    ],
}
BASE_SCOPES = ["User.Read"]
HELP_APP = (
    "Keine App-Registrierung konfiguriert. tenant_id und client_id in der Policy eintragen "
    "(brain policy init … --tenant-id … --client-id …). Antrag: docs/m365-app-registrierung.md"
)


def scopes(policy: pol.Policy) -> list[str]:
    out = list(BASE_SCOPES)
    for kind in ("mail", "teams"):
        if policy.allows(f"m365_{kind}"):
            out += SCOPES[kind]
    return out


def _app(policy: pol.Policy):
    if not (policy.m365.tenant_id and policy.m365.client_id):
        raise BrainError(HELP_APP, 2)
    try:
        import msal
        from msal_extensions import PersistedTokenCache, build_encrypted_persistence
    except ImportError as e:
        raise BrainError(
            "M365-Pakete fehlen. Installieren: uv tool install --force '<synapse>[m365]'", 2
        ) from e
    cache_path = pol.config_dir() / CACHE_FILE
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        cache = PersistedTokenCache(build_encrypted_persistence(str(cache_path)))
    except Exception as e:  # z. B. kein Keyring unter Linux
        raise BrainError(f"Verschlüsselter Token-Cache nicht verfügbar ({e})", 2) from e
    authority = f"https://login.microsoftonline.com/{policy.m365.tenant_id}"
    return msal.PublicClientApplication(
        policy.m365.client_id, authority=authority, token_cache=cache
    )


def login(policy: pol.Policy) -> dict:
    if not policy.m365.aktiv:
        raise BrainError("M365 ist in der Policy nicht aktiv ([m365] aktiv = true)", 2)
    app = _app(policy)
    flow = app.initiate_device_flow(scopes=scopes(policy))
    if "user_code" not in flow:
        raise BrainError(f"Device-Code-Login nicht möglich: {flow.get('error_description', flow)}")
    print(flow["message"], file=sys.stderr, flush=True)
    result = app.acquire_token_by_device_flow(flow)
    if "access_token" not in result:
        raise BrainError(f"Login fehlgeschlagen: {result.get('error_description', result)}")
    return result.get("id_token_claims", {})


def token(policy: pol.Policy) -> str:
    if env := os.environ.get(ENV_TOKEN) or os.environ.get(LEGACY_ENV_TOKEN):
        return env
    app = _app(policy)
    accounts = app.get_accounts()
    result = app.acquire_token_silent(scopes(policy), account=accounts[0]) if accounts else None
    if not result or "access_token" not in result:
        raise BrainError("Nicht angemeldet oder Anmeldung abgelaufen → brain m365 login", 2)
    return result["access_token"]


def logout(policy: pol.Policy) -> int:
    app = _app(policy)
    accounts = app.get_accounts()
    for account in accounts:
        app.remove_account(account)
    return len(accounts)
