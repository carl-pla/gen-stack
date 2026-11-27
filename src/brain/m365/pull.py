"""Mails und Chats als Rohnotizen in die Inbox legen. Schreibt nur über `inbox.add`.

Schon abgeholte Objekte (Marker `<!-- m365:<id> -->` in Inbox oder Archiv) werden übersprungen.
"""

from __future__ import annotations

import re
from pathlib import Path

from brain import inbox, vault
from brain import policy as pol
from brain.m365 import mail, render, teams
from brain.m365.graph import Graph

MARKER_RE = re.compile(r"<!-- m365:(.+?) -->")


def known_ids(root: Path) -> set[str]:
    ids: set[str] = set()
    folder = root / inbox.INBOX_DIR
    if not folder.is_dir():
        return ids
    for path in folder.rglob("*.md"):
        try:
            ids.update(MARKER_RE.findall(vault.read_text(root, path)))
        except vault.BrainError:
            continue
    return ids


def pull_mails(root: Path, graph: Graph, policy: pol.Policy, **filters) -> list[str]:
    policy.require("m365_mail_pull")
    seen = known_ids(root)
    created = []
    for m in mail.list_messages(graph, **filters):
        if m["id"] in seen:
            continue
        full = mail.get_message(graph, m["id"])
        title = f"Mail {full.get('subject') or 'ohne Betreff'}"
        created.append(vault.rel(root, inbox.add(root, render.mail_markdown(full), title=title)))
    return created


def pull_chat(root: Path, graph: Graph, policy: pol.Policy, chat_id: str, days: int) -> str | None:
    policy.require("m365_teams_pull")
    messages = teams.chat_messages(graph, chat_id, days=days)
    if not messages:
        return None
    last = messages[-1].get("id", "")
    ref = f"chat:{chat_id}:{last}"
    if ref in known_ids(root):
        return None
    chat = graph.get(f"me/chats/{chat_id}", {"$expand": "members"})
    title = render.chat_title(chat)
    text = render.chat_markdown(title, messages, "Teams-Chat", ref)
    return vault.rel(root, inbox.add(root, text, title=f"Teams {title}"))


def pull_channel(
    root: Path, graph: Graph, policy: pol.Policy, team_id: str, channel_id: str, days: int
) -> str | None:
    policy.require("m365_teams_pull")
    messages = teams.channel_messages(graph, team_id, channel_id, days=days)
    if not messages:
        return None
    ref = f"channel:{channel_id}:{messages[-1].get('id', '')}"
    if ref in known_ids(root):
        return None
    channel = graph.get(f"teams/{team_id}/channels/{channel_id}", {"$select": "displayName"})
    title = channel.get("displayName") or "Kanal"
    text = render.chat_markdown(title, messages, "Teams-Kanal", ref)
    return vault.rel(root, inbox.add(root, text, title=f"Teams Kanal {title}"))
