"""MCP-Server: Tools richten sich nach der Policy."""

from __future__ import annotations

import asyncio

import pytest

from brain import mcp_server
from brain import policy as pol


def test_tools_follow_policy():
    off = mcp_server.tools(pol.from_dict({"schreiben": {"modus": "aus"}}))
    assert set(off) == {"search", "read", "related", "rights"}
    full = mcp_server.tools(
        pol.from_dict({"schreiben": {"modus": "inbox"}, "m365": {"aktiv": True}})
    )
    assert {"inbox_add", "m365_mail_list", "m365_mail_read", "m365_teams_chats",
            "m365_teams_messages"} <= set(full)  # fmt: skip
    assert not any("send" in name for name in full)


def test_tools_work_on_vault(vault):
    t = mcp_server.tools(pol.from_dict({"schreiben": {"modus": "inbox"}}))
    assert t["search"]("Visum", limit=3)
    assert t["read"]("Projekt Alpha")["path"] == "01_Projekte/Projekt Alpha.md"
    added = t["inbox_add"]("Von Copilot", title="MCP Test")
    assert (vault / added["path"]).exists()


def test_inbox_add_still_checks_policy_at_call_time(vault, set_policy):
    t = mcp_server.tools(pol.from_dict({"schreiben": {"modus": "inbox"}}))
    set_policy('[schreiben]\nmodus = "aus"\n')  # Policy nach dem Start verschärft
    with pytest.raises(Exception, match="Gesperrt"):
        t["inbox_add"]("x")


def test_fastmcp_lists_tools():
    pytest.importorskip("mcp")
    server = mcp_server.build_server(pol.from_dict({"schreiben": {"modus": "aus"}}))
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert names == {"search", "read", "related", "rights"}


def test_m365_tools_check_policy_at_call_time(set_policy):
    t = mcp_server.tools(pol.from_dict({"m365": {"aktiv": True}}))
    set_policy("[m365]\naktiv = false\n")  # Recht nach dem Start entzogen
    calls = [("m365_mail_list", ()), ("m365_mail_read", ("x",)),
             ("m365_teams_chats", ()), ("m365_teams_messages", ("x",))]  # fmt: skip
    for name, args in calls:
        with pytest.raises(Exception, match="Gesperrt"):
            t[name](*args)
