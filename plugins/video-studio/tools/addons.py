#!/usr/bin/env python3
"""Optional add-ons: what each one adds, what it needs, and whether it is set up on this machine.

The core editing toolkit runs with no outside account. Add-ons connect it to services you bring
yourself (your own Higgsfield, ElevenLabs, stock-library, Google Drive or Composio accounts). They are
listed in addons.json next to this plugin's tools folder.

  vs addons                  every add-on with its status (ready / not set up / check in Claude)
  vs addons show <id>        what it adds, what it needs, how to set it up, its skills and commands
  vs addons --json           the same as machine-readable JSON
  vs addons check <id>       exit 0 when the add-on is ready, 1 when it is not set up (for scripts)
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die  # noqa: E402
import keys  # noqa: E402
import present  # noqa: E402  (workspace)

MANIFEST = Path(__file__).resolve().parent.parent / "addons.json"
READY, MISSING, MANUAL = "ready", "not set up", "check in Claude"


def manifest():
    try:
        data = json.loads(MANIFEST.read_text())
    except (OSError, ValueError) as e:
        die(f"cannot read {MANIFEST}: {e}")
    if data.get("schema") != 1 or not isinstance(data.get("addons"), list):
        die(f"{MANIFEST}: unsupported add-on manifest (expected schema 1)")
    return data


def status(addon, project=None):
    """(status, detail) for one add-on, from its `check` block. Never prints or returns a key."""
    chk = addon.get("check", {})
    if "keys_any" in chk:
        found = [p for p in chk["keys_any"] if p in keys.PROVIDERS and keys.resolve(p, project)[0]]
        return (READY, "keys: " + ", ".join(found)) if found else (MISSING, "no key for " + ", ".join(chk["keys_any"]))
    if "workspace_file" in chk:
        f = present.workspace() / chk["workspace_file"]
        return (READY, str(f)) if f.exists() else (MISSING, f"{f} not found")
    hits = [p for p in chk.get("any_path", []) if Path(p).expanduser().exists()]
    hits += [c for c in chk.get("any_command", []) if shutil.which(c)]
    if "any_path" in chk or "any_command" in chk:
        return (READY, ", ".join(hits)) if hits else (MISSING, "not installed")
    if "mcp" in chk:
        return MANUAL, f"MCP server '{chk['mcp']}': sign-in is checked inside Claude Code"
    return MANUAL, "no automatic check"


def find(data, ident):
    for a in data["addons"]:
        if a["id"] == ident:
            return a
    die(f"unknown add-on '{ident}'. Known: {', '.join(a['id'] for a in data['addons'])}")


def cmd_list(a):
    data = manifest()
    rows = [{**x, "status": s, "detail": d} for x in data["addons"] for s, d in [status(x, a.project)]]
    if a.json:
        print(json.dumps({"core": data["core"], "addons": rows}, indent=1))
        return
    print(f"{data['core']['name']}: always on ({data['core']['summary'].split(':')[0].lower()})\n")
    w = max(len(r["id"]) for r in rows)
    for r in rows:
        mark = {"ready": "✓", "not set up": "·", "check in Claude": "?"}[r["status"]]
        print(f"  {mark} {r['id']:<{w}}  {r['status']:<15}  {r['name']}")
    print("\nDetails and setup: vs addons show <id>")


def cmd_show(a):
    x = find(manifest(), a.id)
    s, d = status(x, a.project)
    print(f"{x['name']} ({x['id']}): {s}\n  {d}\n")
    print(f"What it adds: {x['summary']}")
    print(f"What it needs: {x['needs']}")
    print(f"Set up: {x['setup']}")
    if x.get("skills"):
        print("Skills: " + ", ".join(x["skills"]))
    if x.get("commands"):
        print("Commands: " + ", ".join(x["commands"]))


def cmd_check(a):
    s, d = status(find(manifest(), a.id), a.project)
    print(f"{a.id}: {s} ({d})")
    sys.exit(0 if s == READY else 1)


def main():
    ap = argparse.ArgumentParser(prog="vs addons", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--project", help="look up project keys for this project (vs keys --project)")
    sub = ap.add_subparsers(dest="cmd")
    sh = sub.add_parser("show")
    sh.add_argument("id")
    ck = sub.add_parser("check")
    ck.add_argument("id")
    sub.add_parser("list")
    a = ap.parse_args()
    {"show": cmd_show, "check": cmd_check}.get(a.cmd, cmd_list)(a)


if __name__ == "__main__":
    main()
