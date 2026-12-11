#!/usr/bin/env python3
"""Generate docs/COMMANDS.md and docs/ADDONS.md from the code, so they can never drift from it.

  python3 scripts/gen_docs.py           write both files
  python3 scripts/gen_docs.py --check   exit 1 if either file is out of date (used by check_release.py)

COMMANDS.md comes from `vs help`; ADDONS.md comes from plugins/video-studio/addons.json.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "video-studio"


def addon_commands():
    data = json.loads((PLUGIN / "addons.json").read_text())
    return {c.split()[1]: a["id"] for a in data["addons"] for c in a.get("commands", [])}


def commands_md():
    text = subprocess.run([str(PLUGIN / "cli" / "vs"), "help"], capture_output=True, text=True, check=True).stdout
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
    owners = addon_commands()
    out = ["# Command reference", "",
           f"Every `vs` command in Video Studio {version}, generated from `vs help` by `scripts/gen_docs.py`.",
           "Run `vs <command> --help` for the full options of a command. Commands marked *add-on* need the",
           "add-on named after them (see [ADDONS.md](ADDONS.md)); everything else is core and needs no account.", ""]
    section = None
    for line in text.splitlines()[1:]:
        if not line.strip():
            continue
        if line.startswith(" ") and not line.startswith("  "):
            section = line.strip()
            out += ["", f"## {section[0].upper()}{section[1:]}", "", "| Command | What it does |", "|---|---|"]
            continue
        body = line.strip()
        if section is None:
            continue
        parts = re.split(r"\s{2,}", body, maxsplit=1)  # command, then 2+ spaces, then what it does
        cmd, desc = (parts + [""])[:2]
        word = cmd.split()[0]
        tag = f" *(add-on: {owners[word]})*" if word in owners else ""
        esc = lambda s: s.replace("|", "\\|").strip()  # noqa: E731
        out.append(f"| `vs {esc(cmd)}` | {esc(desc)}{tag} |")
    return "\n".join(out) + "\n"


def addons_md():
    data = json.loads((PLUGIN / "addons.json").read_text())
    core = data["core"]
    out = ["# Add-ons", "",
           "Generated from `plugins/video-studio/addons.json` by `scripts/gen_docs.py`.", "",
           f"**{core['name']}** is always on: {core['summary']}", "",
           "Needs: " + ", ".join(core["needs"]) + ".", "",
           "Add-ons connect Video Studio to services **you bring yourself**. Each uses your own account or key,",
           "and that service's own terms and charges apply. See what is set up on your machine with",
           "`vs addons`, and the details of one with `vs addons show <id>`.", "",
           "| Add-on | What it adds | What it needs | Set up |", "|---|---|---|---|"]
    cell = lambda s: s.replace("|", "\\|")  # noqa: E731  (a bare | splits a table cell, even inside `code`)
    for a in data["addons"]:
        setup = a["setup"] if "`" in a["setup"] else f"`{a['setup']}`"  # already has its own code spans
        out.append(f"| **{a['name']}** (`{a['id']}`) | {cell(a['summary'])} | {cell(a['needs'])} | {cell(setup)} |")
    out += ["", "## Skills and commands per add-on", ""]
    for a in data["addons"]:
        bits = []
        if a.get("skills"):
            bits.append("skills " + ", ".join(f"`{s}`" for s in a["skills"]))
        if a.get("commands"):
            bits.append("commands " + ", ".join(f"`{c}`" for c in a["commands"]))
        out.append(f"- **{a['id']}**: " + ("; ".join(bits) if bits else "no commands of its own"))
    out += ["", "Keys are stored outside your projects (`~/.config/video-studio/`, mode 0600) by `vs keys`, never in",
            "chat or in the repository. `vs addons` reports which provider has a key but never prints a key."]
    return "\n".join(out) + "\n"


def main():
    targets = {ROOT / "docs" / "COMMANDS.md": commands_md(), ROOT / "docs" / "ADDONS.md": addons_md()}
    if "--check" in sys.argv:
        stale = [p.name for p, t in targets.items() if not p.exists() or p.read_text() != t]
        if stale:
            print("out of date: " + ", ".join(stale) + " (run python3 scripts/gen_docs.py)")
            sys.exit(1)
        print("docs up to date")
        return
    for p, t in targets.items():
        p.parent.mkdir(exist_ok=True)
        p.write_text(t)
        print(f"wrote {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
