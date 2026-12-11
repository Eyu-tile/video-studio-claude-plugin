#!/usr/bin/env python3
"""Put Video Studio into a repository so cloud agents can use it (Claude Code on the web, Codex cloud,
Antigravity workspaces), then print the environment setup script to paste once.

  vs cloud init                     in the current git repository
  vs cloud init --dir path/to/repo --agents claude,codex
  vs cloud init --update            refresh the copy after updating the plugin

Cloud sessions don't load plugins from a repository's settings, so this copies:
  .video-studio/plugin/            the tools (the `vs` command)
  .claude/skills/<skill>/          skills for Claude Code
  .agents/skills/<skill>/          skills for Codex and Antigravity
and adds a short block to CLAUDE.md / AGENTS.md telling the agent where `vs` is.
Commit those files. Then paste the printed setup script into your cloud environment's settings, and add your
licence key there as the secret VS_LICENSE_KEY. The setup script installs ffmpeg, Whisper and the rest each time a
fresh cloud container starts.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK_A = "<!-- video-studio:start -->"
MARK_B = "<!-- video-studio:end -->"
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "target", ".venv", "node_modules", ".git")

BLOCK = f"""{MARK_A}
## Video Studio (editing tools)

The `vs` command is in `.video-studio/plugin/cli/vs` (the cloud setup script puts it on PATH; if `vs` is not found,
run `bash .video-studio/plugin/cli/vs <command>`). Skills under `.claude/skills` / `.agents/skills` say when to use
which command. Before the first edit run `vs doctor`; if tools are missing, run `vs setup`.
{MARK_B}
"""


def repo_root(d):
    r = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else Path(d).resolve()


def put_block(path):
    old = path.read_text() if path.exists() else ""
    if MARK_A in old:
        a, b = old.index(MARK_A), old.index(MARK_B) + len(MARK_B)
        new = old[:a] + BLOCK.strip() + old[b:]
    else:
        new = (old.rstrip() + "\n\n" if old.strip() else "") + BLOCK
    path.write_text(new)


def checkout_name(repo):
    # cloud environments clone the repository under its remote name, which can differ from the local folder
    r = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"], capture_output=True, text=True)
    url = r.stdout.strip().rstrip("/") if r.returncode == 0 else ""
    name = url.replace(":", "/").rsplit("/", 1)[-1] if url else ""
    return name[:-4] if name.endswith(".git") else (name or repo.name)


def setup_script(repo):
    name = checkout_name(repo)
    # Claude Code runs the script above the checkout, Codex cloud inside it. A wrapper, not a symlink: a repository
    # committed from Windows loses the executable bit on cli/vs.
    return f"""# Video Studio: editing tools for cloud sessions (runs when a fresh container starts)
for d in "{name}" .; do
  if [ -f "$d/.video-studio/plugin/cli/vs" ]; then
    printf '#!/usr/bin/env bash\\nexec bash "%s/.video-studio/plugin/cli/vs" "$@"\\n' "$(cd "$d" && pwd)" > /usr/local/bin/vs
    chmod +x /usr/local/bin/vs "$d/.video-studio/plugin/cli/vs" "$d"/.video-studio/plugin/tools/*.sh
    vs setup || true
    break
  fi
done
[ -f /usr/local/bin/vs ] || echo "Video Studio: no {name}/.video-studio/plugin here; run vs cloud init in the repository and commit it"
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--dir", default=".")
    i.add_argument("--agents", default="claude,codex,antigravity", help="which skill folders to write")
    i.add_argument("--update", action="store_true", help="replace an existing copy")
    i.add_argument("--print-script", action="store_true", help="only print the setup script")
    a = ap.parse_args()

    repo = repo_root(a.dir)
    if a.print_script:
        print(setup_script(repo))
        return
    agents = {x.strip() for x in a.agents.split(",") if x.strip()}
    bad = agents - {"claude", "codex", "antigravity"}
    if bad:
        sys.exit(f"cloud: unknown agent(s): {', '.join(sorted(bad))}")

    dst = repo / ".video-studio" / "plugin"
    if dst.exists():
        if not a.update:
            sys.exit(f"cloud: {dst} exists; use --update to refresh it")
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT, dst, ignore=SKIP, symlinks=False)
    (dst / "cli" / "vs").chmod(0o755)

    skills = sorted(p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists())
    targets = []
    if "claude" in agents:
        targets.append(repo / ".claude" / "skills")
    if agents & {"codex", "antigravity"}:
        targets.append(repo / ".agents" / "skills")
    for t in targets:
        t.mkdir(parents=True, exist_ok=True)
        for s in skills:
            d = t / s.name
            if d.exists():
                shutil.rmtree(d)
            shutil.copytree(s, d, ignore=SKIP)
    if "claude" in agents:
        put_block(repo / "CLAUDE.md")
    if agents & {"codex", "antigravity"}:
        put_block(repo / "AGENTS.md")
    (repo / ".video-studio" / "cloud-setup.sh").write_text(setup_script(repo))

    print(f"Video Studio copied into {repo}:")
    print("  .video-studio/plugin/  " + ", ".join(str(t.relative_to(repo)) + "/" for t in targets)
          + f"  ({len(skills)} skills)")
    print("\nNext:")
    print("  1. Commit and push these files.")
    print("  2. In your cloud environment's settings, paste this as the setup script (also saved in .video-studio/cloud-setup.sh):\n")
    print("     " + setup_script(repo).replace("\n", "\n     "))
    print("  3. Add your licence key to the environment as the secret VS_LICENSE_KEY.")
    print("  4. Start a new cloud session and say: \"set up a brand called <name>\".")


if __name__ == "__main__":
    main()
