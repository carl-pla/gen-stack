"""Deterministisches Gate (gen-stack, ADR 04/06). Nur Standardbibliothek.

Die Gate-Befehle stehen in `.gen-stack.json` unter "gate" (Linter, Typen, Tests).

  python .agents/gate.py --all              alle Gate-Befehle ausführen (für Agents und Menschen)
  python .agents/gate.py --git-pre-commit   als Git-Hook (.githooks/pre-commit)
  python .agents/gate.py --hook             als Claude-Code-PreToolUse-Hook (JSON auf stdin):
                                            greift bei `git commit` und `git merge`, sonst sofort ok

Zählt Fehlversuche in `.agents/gate-state.json`. Ab `max_versuche` meldet es Eskalation an den Menschen.
`git merge` wird zusätzlich blockiert, solange in `.agents/evidence/<task>/` eine `repro.md` ohne
`verify.md` liegt (Beweis-Pflicht).

Exit-Codes: 0 grün, 1 rot (Git-Hook / --all), 2 blockiert (Claude-Hook).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / ".gen-stack.json"
STATE = ROOT / ".agents" / "gate-state.json"
EVIDENCE = ROOT / ".agents" / "evidence"
TRIGGER = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(commit|merge)\b")
TAIL = 40


def load_config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def run_gate(commands: list[str]) -> tuple[bool, str]:
    if not commands:
        return True, "Warnung: kein Gate konfiguriert (.gen-stack.json -> \"gate\")."
    report = []
    for cmd in commands:
        try:
            proc = subprocess.run(
                cmd, shell=True, cwd=ROOT, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=900,
            )
        except subprocess.TimeoutExpired:
            report.append(f"✗ {cmd}: Zeitüberschreitung (900 s)")
            return False, "\n".join(report)
        if proc.returncode != 0:
            out = (proc.stdout + proc.stderr).strip().splitlines()[-TAIL:]
            report.append(f"✗ {cmd} (exit {proc.returncode})\n" + "\n".join(out))
            return False, "\n".join(report)
        report.append(f"✓ {cmd}")
    return True, "\n".join(report)


def open_evidence() -> list[str]:
    if not EVIDENCE.is_dir():
        return []
    return sorted(
        d.name for d in EVIDENCE.iterdir()
        if d.is_dir() and (d / "repro.md").exists() and not (d / "verify.md").exists()
    )


def git_hook_active() -> bool:
    try:
        out = subprocess.run(
            ["git", "config", "core.hooksPath"], cwd=ROOT, capture_output=True, text=True,
            timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return False
    return out.rstrip("/") == ".githooks"


def count_attempt(ok: bool) -> int:
    """Fehlversuche seit dem letzten grünen Lauf."""
    try:
        fails = json.loads(STATE.read_text(encoding="utf-8")).get("fehlversuche", 0)
    except (OSError, ValueError):
        fails = 0
    fails = 0 if ok else fails + 1
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps({"fehlversuche": fails}) + "\n", encoding="utf-8")
    except OSError:
        pass
    return fails


def check(merge: bool) -> tuple[bool, str]:
    config = load_config()
    ok, report = run_gate(list(config.get("gate", [])))
    if merge and (missing := open_evidence()):
        ok = False
        report += (
            "\n✗ Beweis-Pflicht: Verify-Beweis fehlt für "
            + ", ".join(missing)
            + " (.agents/evidence/<task>/verify.md, /gen-stack:verify)"
        )
    fails = count_attempt(ok)
    limit = int(config.get("max_versuche", 3))
    if not ok:
        if fails >= limit:
            report += (
                f"\n\n⛔ {fails} Fehlversuche in Folge (Limit {limit}). Nicht weiter probieren: "
                "Stand in STATE.md festhalten und an den Menschen eskalieren."
            )
        else:
            report += f"\n\nVersuch {fails}/{limit}. Exakte Fehlermeldung beheben, dann erneut."
    return ok, report


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--all", action="store_true")
    mode.add_argument("--git-pre-commit", action="store_true")
    mode.add_argument("--hook", action="store_true")
    args = parser.parse_args(argv)

    if args.hook:
        try:
            data = json.load(sys.stdin)
        except ValueError:
            return 0
        command = str((data.get("tool_input") or {}).get("command", ""))
        match = TRIGGER.search(command)
        if not match:
            return 0
        merge = match.group(1) == "merge"
        if not merge and git_hook_active():
            return 0  # der Git-Hook prüft den Commit ohnehin, nicht doppelt laufen
        ok, report = check(merge=merge)
        if ok:
            return 0
        print(f"gen-stack Gate blockiert `{match.group(0)}`:\n{report}", file=sys.stderr)
        return 2

    ok, report = check(merge=False)
    print(report, file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
