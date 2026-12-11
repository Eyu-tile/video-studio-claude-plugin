#!/usr/bin/env python3
"""Release gate for Video Studio. Exit 0 only when the repository is fit to ship.

  python3 scripts/check_release.py                       check the committed tree
  python3 scripts/check_release.py --denylist terms.txt  also fail on any listed term (client names,
                                                         internal hosts...; one per line, # comments).
                                                         Keep that file OUTSIDE the repository.

Checks: the version agrees in plugin.json, marketplace.json and the top CHANGELOG entry; the
required product files exist; every skill and agent has name + description front matter; the add-on
manifest points at real skills; no secrets, private keys, caches or oversized files are committed.
Only files tracked by git under the release paths are checked, because only those go into a release
(scripts/build_release.sh); workspaces and other folders in the repository are not part of the product.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "video-studio"
REQUIRED = ["LICENSE", "README.md", "CHANGELOG.md", "SECURITY.md", "SUPPORT.md",
            "docs/INSTALL.md", "docs/QUICKSTART.md", "docs/COMMANDS.md", "docs/ADDONS.md",
            "docs/CONFIGURATION.md", "docs/TROUBLESHOOTING.md", "docs/EVALUATION.md",
            ".claude-plugin/marketplace.json", "plugins/video-studio/.claude-plugin/plugin.json",
            "plugins/video-studio/addons.json", "plugins/video-studio/THIRD_PARTY_NOTICES.md",
            "plugins/video-studio/cli/vs", "plugins/video-studio/hooks/hooks.json"]
SECRETS = [
    (r"-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----", "private key"),
    (r"\bsk-(ant-|proj-)?[A-Za-z0-9_-]{24,}", "API key (sk-...)"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS access key"),
    (r"\bgh[pousr]_[A-Za-z0-9]{30,}", "GitHub token"),
    (r"\bAIza[0-9A-Za-z_-]{35}\b", "Google API key"),
    (r"\bxox[abprs]-[A-Za-z0-9-]{10,}", "Slack token"),
]
MAX_MB = 15
BINARY = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp3", ".wav", ".mp4", ".mov", ".ogg", ".m4a", ".ttf",
          ".otf", ".woff", ".woff2", ".zip", ".pdf", ".ico"}


# What a release contains (scripts/build_release.sh zips exactly these); only they are checked.
RELEASE = (".claude-plugin/", "plugins/", "docs/", "examples/", "install/", "LICENSE", "README.md", "CHANGELOG.md",
           "SECURITY.md", "SUPPORT.md", "PRIVACY.md", "START HERE.md", "Install Video Studio.command", "Install Video Studio.bat",
           "Install Video Studio (Linux).sh")


def tracked():
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True, check=True).stdout
    return [ROOT / p for p in out.split("\0") if p and (p.startswith(RELEASE[:5]) or p in RELEASE[5:])]


def front_matter(path):
    text = path.read_text(errors="replace")
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    return {k.strip(): v.strip() for k, v in (ln.split(":", 1) for ln in (m.group(1).splitlines() if m else [])
                                              if ":" in ln and not ln.startswith(" "))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--denylist", help="file of terms that must not appear anywhere in the release")
    a = ap.parse_args()
    errors = []

    # versions
    plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    v = plugin["version"]
    mv = [p["version"] for p in market["plugins"] if p["name"] == plugin["name"]]
    if mv != [v]:
        errors.append(f"version: plugin.json {v} vs marketplace.json {mv}")
    codex = PLUGIN / ".codex-plugin" / "plugin.json"
    if codex.exists():
        cv = json.loads(codex.read_text()).get("version")
        if cv != v:
            errors.append(f"version: .claude-plugin/plugin.json {v} vs .codex-plugin/plugin.json {cv}")
    else:
        errors.append("missing plugins/video-studio/.codex-plugin/plugin.json (the Codex manifest)")
    if not re.fullmatch(r"\d+\.\d+\.\d+", v):
        errors.append(f"version {v} is not MAJOR.MINOR.PATCH")
    ch = (ROOT / "CHANGELOG.md").read_text() if (ROOT / "CHANGELOG.md").exists() else ""
    top = re.search(r"^## \[?(\d+\.\d+\.\d+)\]?", ch, re.M)
    if not top or top.group(1) != v:
        errors.append(f"CHANGELOG.md: top entry is {top.group(1) if top else 'missing'}, plugin is {v}")
    if "LICENSE" not in plugin.get("license", "") and "LicenseRef" not in plugin.get("license", ""):
        errors.append("plugin.json license should name the commercial licence (LicenseRef-...)")

    # installers and licence defaults
    for f in ("install/install.sh", "install/install.ps1", "START HERE.md", "Install Video Studio.command",
              "Install Video Studio.bat", "Install Video Studio (Linux).sh"):
        if not (ROOT / f).exists():
            errors.append(f"missing installer file: {f}")
    try:
        lic = json.loads((PLUGIN / "defaults" / "license.json").read_text())
        if lic.get("provider") not in ("", "lemonsqueezy", "gumroad"):
            errors.append(f"defaults/license.json: unknown provider {lic.get('provider')!r}")
    except (OSError, ValueError) as e:
        errors.append(f"defaults/license.json unreadable: {e}")

    # required files
    for f in REQUIRED:
        if not (ROOT / f).exists():
            errors.append(f"missing {f}")

    # skills, agents, add-ons
    skills = {p.parent.name for p in PLUGIN.glob("skills/*/SKILL.md")}
    for s in sorted(skills):
        fm = front_matter(PLUGIN / "skills" / s / "SKILL.md")
        if not fm.get("name") or not fm.get("description"):
            errors.append(f"skills/{s}/SKILL.md: needs name and description front matter")
    for ag in PLUGIN.glob("agents/*.md"):
        fm = front_matter(ag)
        if not fm.get("name") or not fm.get("description"):
            errors.append(f"agents/{ag.name}: needs name and description front matter")
    addons = json.loads((PLUGIN / "addons.json").read_text())
    for ad in addons.get("addons", []):
        for s in ad.get("skills", []):
            if s not in skills:
                errors.append(f"addons.json {ad['id']}: skill {s} does not exist")

    # tracked files: caches, size, secrets, denylist
    deny = []
    if a.denylist:
        deny = [ln.strip() for ln in Path(a.denylist).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    deny_re = re.compile("|".join(re.escape(t) for t in deny), re.I) if deny else None
    secret_res = [(re.compile(p), why) for p, why in SECRETS]
    me = Path(__file__).resolve()
    for f in tracked():
        rel = f.relative_to(ROOT).as_posix()
        if not f.exists():
            continue
        if "__pycache__" in rel or rel.endswith((".pyc", ".DS_Store")):
            errors.append(f"{rel}: cache file committed")
            continue
        if f.stat().st_size > MAX_MB * 1024 * 1024:
            errors.append(f"{rel}: {f.stat().st_size / 1048576:.1f} MB (limit {MAX_MB} MB)")
        if f.suffix.lower() in BINARY or f.resolve() == me:
            continue
        text = f.read_text(errors="replace")
        for rx, why in secret_res:
            if rx.search(text):
                errors.append(f"{rel}: looks like a {why}")
        if deny_re:
            m = deny_re.search(text) or deny_re.search(rel)
            if m:
                errors.append(f"{rel}: denylisted term '{m.group(0)}'")

    gen = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_docs.py"), "--check"], capture_output=True, text=True)
    if gen.returncode != 0:
        errors.append(gen.stdout.strip() or gen.stderr.strip())

    if errors:
        print(f"release check FAILED ({len(errors)}):")
        for e in errors:
            print("  - " + e)
        sys.exit(1)
    print(f"release check passed: video-studio {v}, {len(skills)} skills, {len(addons['addons'])} add-ons")


if __name__ == "__main__":
    main()
