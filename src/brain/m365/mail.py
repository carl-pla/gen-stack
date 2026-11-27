"""Outlook-Mail lesen (Graph /me/messages)."""

from __future__ import annotations

import datetime as dt

from brain.m365.graph import PAGE_SIZE, Graph

LIST_FIELDS = "id,subject,from,receivedDateTime,bodyPreview,webLink"
READ_FIELDS = f"{LIST_FIELDS},toRecipients,body"


def since_iso(days: int, now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now(dt.UTC)
    return (now - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def list_messages(
    graph: Graph,
    *,
    days: int,
    sender: str | None = None,
    folder: str | None = None,
    search: str | None = None,
    limit: int = 20,
) -> list[dict]:
    path = f"me/mailFolders/{folder}/messages" if folder else "me/messages"
    params: dict[str, str | int] = {"$select": LIST_FIELDS, "$top": min(limit, PAGE_SIZE)}
    cutoff = since_iso(days)
    if search:
        params["$search"] = f'"{search}"'  # $search verträgt kein $filter/$orderby → Datum lokal
    else:
        params["$filter"] = f"receivedDateTime ge {cutoff}"
        params["$orderby"] = "receivedDateTime desc"
    out = []
    for m in graph.paged(path, params, limit=None if sender or search else limit):
        if (m.get("receivedDateTime") or "") < cutoff:
            if search:
                continue
            break
        if sender:
            addr = (m.get("from") or {}).get("emailAddress") or {}
            hay = f"{addr.get('name', '')} {addr.get('address', '')}".lower()
            if sender.lower() not in hay:
                continue
        out.append(m)
        if len(out) >= limit:
            break
    return out


def get_message(graph: Graph, message_id: str) -> dict:
    return graph.get(f"me/messages/{message_id}", {"$select": READ_FIELDS})
