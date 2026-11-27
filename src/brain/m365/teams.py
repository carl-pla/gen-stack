"""Teams lesen: Chats, Teams, Kanäle, Nachrichten."""

from __future__ import annotations

from brain.m365.graph import PAGE_SIZE, Graph
from brain.m365.mail import since_iso


def list_chats(graph: Graph, limit: int = 20) -> list[dict]:
    params: dict[str, str | int] = {
        "$expand": "members",
        "$top": min(limit, PAGE_SIZE),
        "$orderby": "lastMessagePreview/createdDateTime desc",
    }
    return list(graph.paged("me/chats", params, limit=limit))


def _recent(graph: Graph, path: str, days: int, limit: int) -> list[dict]:
    cutoff = since_iso(days)
    out = []
    for msg in graph.paged(path, {"$top": min(limit, PAGE_SIZE)}):
        if (msg.get("createdDateTime") or "") < cutoff:
            break  # Graph liefert neueste zuerst
        out.append(msg)
        if len(out) >= limit:
            break
    return list(reversed(out))  # chronologisch


def chat_messages(graph: Graph, chat_id: str, *, days: int, limit: int = 50) -> list[dict]:
    return _recent(graph, f"me/chats/{chat_id}/messages", days, limit)


def list_teams(graph: Graph) -> list[dict]:
    return list(graph.paged("me/joinedTeams", {"$select": "id,displayName"}))


def list_channels(graph: Graph, team_id: str) -> list[dict]:
    return list(graph.paged(f"teams/{team_id}/channels", {"$select": "id,displayName"}))


def channel_messages(
    graph: Graph, team_id: str, channel_id: str, *, days: int, limit: int = 50
) -> list[dict]:
    return _recent(graph, f"teams/{team_id}/channels/{channel_id}/messages", days, limit)
