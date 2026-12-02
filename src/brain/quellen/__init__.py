"""Wissensquellen (nur lesen): GitLab, Azure DevOps, Fluid Topics.

Jede Quelle ist ein Client-Objekt mit reinen Methoden, die dicts/Strings liefern.
CLI (`brain gitlab|devops|ft`) und MCP-Server nutzen dieselben Methoden.
Freigabe über die Policy (`[gitlab] aktiv = true` …), Tokens aus dem
Schlüsselbund (`brain secret set <name>`).
"""

from __future__ import annotations

from brain import policy as pol
from brain import secrets


def client(name: str, policy: pol.Policy):
    """Client für eine freigegebene Quelle. Prüft die Policy und holt den Token."""
    policy.require(f"quelle_{name}")
    cfg: pol.Quelle = getattr(policy, name)
    if name == "gitlab":
        from brain.quellen.gitlab import GitLab

        return GitLab(cfg, token=secrets.require("gitlab"))
    if name == "azdevops":
        from brain.quellen.azdevops import AzDevOps

        return AzDevOps(cfg, token=secrets.require("azdevops"))
    if name == "fluidtopics":
        from brain.quellen.fluidtopics import FluidTopics

        return FluidTopics(cfg, token=secrets.get("fluidtopics"))  # öffentliche Portale ohne Key
    raise ValueError(f"unbekannte Quelle: {name}")
