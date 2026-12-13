"""Scaffold a task from templates/task.

Usage: python qa/new_task.py <name>

Fills {{NAME}}, {{AGENT_SEED}} and {{HIDDEN_SEED}} (two distinct random seeds).
Every other {{PLACEHOLDER}} is left for the author; qa/rules.py fails while any remain.
Writes files with LF endings and UTF-8 regardless of host OS.
"""
from __future__ import annotations

import re
import secrets
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "task"
NAME_RE = re.compile(r"^[a-z][a-z0-9-]{2,40}$")


def main() -> int:
    if len(sys.argv) != 2 or not NAME_RE.match(sys.argv[1]):
        print("usage: new_task.py <kebab-case-name>", file=sys.stderr)
        return 2
    name = sys.argv[1]
    dest = ROOT / "tasks" / name
    if dest.exists():
        print(f"{dest} already exists", file=sys.stderr)
        return 1
    agent_seed = secrets.randbelow(10**9) + 1
    hidden_seed = agent_seed
    while hidden_seed == agent_seed:
        hidden_seed = secrets.randbelow(10**9) + 1
    shutil.copytree(TEMPLATE, dest)
    for path in dest.rglob("*"):
        if not path.is_file() or path.name == "uv.lock":
            continue
        text = path.read_text(encoding="utf-8")
        text = (
            text.replace("{{NAME}}", name)
            .replace("{{AGENT_SEED}}", str(agent_seed))
            .replace("{{HIDDEN_SEED}}", str(hidden_seed))
        )
        path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))
    print(f"created {dest.relative_to(ROOT)} (agent seed {agent_seed}, hidden seed {hidden_seed})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
