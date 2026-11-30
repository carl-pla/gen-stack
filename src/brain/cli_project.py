"""Unterbefehle für Software-Projekte: `brain project init|adopt|doctor`, `brain roles …`."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from brain import project, roles


def _print_json(data: object) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _report(plan: project.Plan, *, applied: bool, as_json: bool) -> None:
    if as_json:
        _print_json({"projekt": str(plan.target), "stack": plan.stack, "gate": plan.gate,
                     "ui": plan.ui, "angelegt" if applied else "wuerde_anlegen": plan.created,
                     "uebersprungen": plan.skipped})  # fmt: skip
        return
    print(f"Projekt: {plan.target}\nStack: {plan.stack} · UI: {'ja' if plan.ui else 'nein'}")
    print("Gate: " + (" && ".join(plan.gate) or "(keins, in .gen-stack.json eintragen)"))
    verb = "angelegt" if applied else "würden angelegt (Trockenlauf, mit --apply ausführen)"
    print(f"✓ {len(plan.created)} Dateien {verb}:")
    print("\n".join(f"  + {c}" for c in plan.created))
    if plan.skipped:
        print(f"• {len(plan.skipped)} schon vorhanden, bleiben unverändert:")
        print("\n".join(f"  = {s}" for s in plan.skipped))
    if applied:
        print("Nächste Schritte: git config core.hooksPath .githooks · brain project doctor")


def cmd_project_init(args: argparse.Namespace) -> int:
    plan = project.scaffold(Path(args.ziel), stack=args.stack, ui=args.ui, gate=args.gate,
                            copilot=args.copilot, apply=True)  # fmt: skip
    _report(plan, applied=True, as_json=args.json)
    return 0


def cmd_project_adopt(args: argparse.Namespace) -> int:
    plan = project.scaffold(Path(args.ziel), stack=args.stack, ui=args.ui, gate=args.gate,
                            copilot=args.copilot, apply=args.apply)  # fmt: skip
    _report(plan, applied=args.apply, as_json=args.json)
    return 0


def cmd_project_doctor(args: argparse.Namespace) -> int:
    checks = project.doctor(Path(args.ziel))
    if args.json:
        _print_json([{"ok": ok, "pruefung": msg} for ok, msg in checks])
    else:
        for ok, msg in checks:
            print(f"{'✓' if ok else '✗'} {msg}")
    return 0 if all(ok for ok, _ in checks) else 1


def cmd_roles_apply(args: argparse.Namespace) -> int:
    written, foreign = roles.apply(Path(args.ziel))
    for path in written:
        print(f"aktualisiert: {path}")
    for path in foreign:
        print(f"übersprungen (von Hand angelegt, kein Generiert-Hinweis): {path}")
    if not written and not foreign:
        print("Alle erzeugten Agents sind aktuell.")
    return 0


def cmd_roles_list(args: argparse.Namespace) -> int:
    found = roles.load_dir(Path(args.ziel).expanduser() / roles.ROLES_DIR)
    if args.json:
        _print_json([{"name": r.name, "model": r.model, "tools": r.tools, "scope": r.scope}
                     for r in found])  # fmt: skip
    else:
        for r in found:
            print(f"{r.name:<12} {r.model:<8} {', '.join(r.tools):<40} {r.scope}")
    return 0


def add_parsers(sub, common: argparse.ArgumentParser) -> None:
    opts = argparse.ArgumentParser(add_help=False)
    opts.add_argument("--stack", choices=tuple(project.STACKS), help="sonst automatisch erkannt")
    opts.add_argument("--ui", action=argparse.BooleanOptionalAction, default=None,
                      help="DESIGN.md anlegen (sonst aus package.json erkannt)")  # fmt: skip
    opts.add_argument("--gate", action="append", metavar="BEFEHL",
                      help="eigener Gate-Befehl (mehrfach), statt Stack-Standard")  # fmt: skip
    opts.add_argument("--copilot", action=argparse.BooleanOptionalAction, default=True,
                      help="Copilot-Agents in .github/agents/ (Standard: ja)")  # fmt: skip

    p = sub.add_parser("project", help="Software-Projekt mit der Agent-Baseline")
    psub = p.add_subparsers(dest="project_command", required=True)
    p = psub.add_parser("init", parents=[common, opts], help="neues Projekt aufsetzen")
    p.add_argument("ziel", nargs="?", default=".")
    p.set_defaults(func=cmd_project_init)
    p = psub.add_parser(
        "adopt", parents=[common, opts], help="bestehendes Projekt ergänzen (Trockenlauf)"
    )
    p.add_argument("ziel", nargs="?", default=".")
    p.add_argument("--apply", action="store_true", help="fehlende Dateien wirklich anlegen")
    p.set_defaults(func=cmd_project_adopt)
    p = psub.add_parser("doctor", parents=[common], help="Baseline prüfen")
    p.add_argument("ziel", nargs="?", default=".")
    p.set_defaults(func=cmd_project_doctor)

    p = sub.add_parser("roles", help="Rollen aus .agents/roles/ für Claude Code und Copilot")
    rsub = p.add_subparsers(dest="roles_command", required=True)
    p = rsub.add_parser("apply", help=".claude/agents/ und .github/agents/ erzeugen")
    p.add_argument("ziel", nargs="?", default=".")
    p.set_defaults(func=cmd_roles_apply)
    p = rsub.add_parser("list", parents=[common], help="Rollen anzeigen")
    p.add_argument("ziel", nargs="?", default=".")
    p.set_defaults(func=cmd_roles_list)
