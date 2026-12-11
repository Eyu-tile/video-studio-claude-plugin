#!/usr/bin/env python3
"""Brands and their ads: one folder per brand, and every new ad in a session of its own.

  vs brand new Acme [--prefix AC] [--host claude|codex]       a brand folder: workspace, brand guide, task history
  vs brand list                                                every brand, with its open ads
  vs brand job Acme "UGC ad for the spring sale, 30 s, 3 hooks"   (or a brief file: --brief brief.md)
        -> task code AC0001, project, brief, and a NEW SESSION working on it (it stops at the approval gates)
  vs brand jobs [Acme]                                         the board: every ad, its status and how to reopen it
  vs brand open AC0001                                         reopen that ad's session
  vs brand where [Acme]                                        paths

Where brands live: $VS_BRANDS, else ~/VideoStudio. Each brand is its own folder (a git repository when git is
installed) with video-studio/ inside (style/brand.md, lessons, library, projects, history) and AGENTS.md +
CLAUDE.md telling every session (Claude Code or Codex) the brand's rules.

New sessions (`--open`, default auto): a new terminal window or tab (macOS Terminal, Windows Terminal, a Linux
terminal), else a new tmux window (or a detached tmux session to attach to), else the command is printed.
`--open print` only prints it; VS_TERMINAL_CMD="<program>" runs `<program> <script>` instead (any terminal).
`--host claude|codex` (default: the brand's, else the one running this command, else whichever is installed).
In a cloud session, `--open cloud` writes the kickoff prompt for the agent to start a cloud session with.
"""
import argparse
import datetime as dt
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, save_json  # noqa: E402

PLUGIN = Path(__file__).resolve().parent.parent


def brands_root():
    return Path(os.environ.get("VS_BRANDS") or Path.home() / "VideoStudio").expanduser()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "ad"


def brand_dir(name):
    if name in (".", "here"):          # the brand whose folder we are in
        for d in [Path.cwd(), *Path.cwd().parents]:
            if (d / "brand.json").exists():
                return d
        die("not inside a brand folder: name the brand (vs brand list)")
    root = brands_root()
    if (root / name).is_dir():
        return root / name
    for d in root.iterdir() if root.is_dir() else []:
        if d.is_dir() and d.name.lower() == name.lower():
            return d
    die(f"no brand '{name}' in {root} (vs brand list, or vs brand new {name})")


def brand_meta(d):
    p = d / "brand.json"
    return load_json(p) if p.exists() else {"name": d.name, "prefix": d.name[:2].upper()}


def ws_of(d):
    return d / "video-studio"


AGENTS = """# {name}: video ads made with Video Studio

This folder is the {name} brand workspace. Every ad is a task with a code ({prefix}0001, ...) and a project in
`video-studio/projects/`.

Before any work on an ad:
1. `vs task resume <CODE>`: the brief, versions, feedback and next step.
2. `vs lessons brief --brand {qname}`: what this brand's feedback has taught (MUST rules are checked by `vs qa`).
3. Read `video-studio/style/brand.md` (colours, fonts, caption style, words to avoid, claims rules).

Then follow the video-studio workflow: understand the footage, plan, show the cut list and wait for approval,
draft, `vs qa` + `vs qa visual`, show the draft and wait for approval, finish, `vs task deliver`. Never render
a final before the plan is approved. Prices, discounts and codes on screen come from `vs offer`, never typed.

New ad for this brand: `vs brand job . "<brief>"` from this folder (it opens a new session for the ad).
Board: `vs brand jobs .`
"""


def init_brand(d, name, prefix, host):
    ws = ws_of(d)
    for sub in ("style", "projects", "library/assets", "history"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    for f in ("brand.md", "moves.md", "notes.md"):
        src, dst = PLUGIN / "defaults" / f, ws / "style" / f
        if src.exists() and not dst.exists():
            shutil.copy(src, dst)
    gi = ws / ".gitignore"
    if not gi.exists():
        gi.write_text("projects/*/raw/\nprojects/*/out/\nprojects/*/work/.vs-cache/\nstyle/refs/\n")
    (ws / "projects" / ".gitkeep").touch()
    text = AGENTS.format(name=name, prefix=prefix, qname=shlex.quote(name))
    for f in ("AGENTS.md", "CLAUDE.md"):
        if not (d / f).exists():
            (d / f).write_text(text)
    meta = {"name": name, "prefix": prefix, "host": host, "created": dt.datetime.now().isoformat(timespec="seconds")}
    save_json(d / "brand.json", meta)
    if shutil.which("git") and not (d / ".git").exists():
        subprocess.run(["git", "init", "-q", str(d)], capture_output=True)
    return meta


def detect_host(meta=None, wanted=None):
    if wanted and wanted != "auto":
        return wanted
    if meta and meta.get("host") in ("claude", "codex"):
        return meta["host"]
    if os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_CODE_ENTRYPOINT"):
        return "claude"
    if any(k.startswith("CODEX_") for k in os.environ):
        return "codex"
    if shutil.which("claude"):
        return "claude"
    if shutil.which("codex"):
        return "codex"
    return "claude"


def next_code(ws, prefix):
    nums = [int(m.group(1)) for p in (ws / "history").glob(f"{prefix}*.json")
            if (m := re.fullmatch(rf"{re.escape(prefix)}(\d+)", p.stem))]
    return f"{prefix}{(max(nums) + 1 if nums else 1):04d}"


def kickoff(name, code, title, project, brief_rel):
    return (f"New ad for {name}: task {code}, \"{title}\". The brief is in {brief_rel}. "
            f"Start with `vs task resume {code}` and `vs lessons brief --brand {shlex.quote(name)}`, read "
            f"video-studio/style/brand.md, then work in video-studio/projects/{project}: understand the footage and "
            f"assets, plan the ad, and show me the cut list before rendering anything. Stop at each approval gate.")


def session_script(d, host, sid, code, title, prompt_file):
    if host == "codex":
        cmd = f'codex -C {shlex.quote(str(d))} "$(cat {shlex.quote(str(prompt_file))})"'
    else:
        cmd = (f"claude --session-id {sid} --name {shlex.quote(f'{code} {title}'[:60])} "
               f'"$(cat {shlex.quote(str(prompt_file))})"')
    return f"#!/usr/bin/env bash\n# {code}: start its session\ncd {shlex.quote(str(d))} || exit 1\n{cmd}\n"


def resume_script(d, host, sid, code):
    cmd = f"claude --resume {sid}" if host == "claude" and sid else f"codex resume{' ' + sid if sid else ''}"
    if host == "codex" and not sid:
        cmd = f"codex resume   # pick {code} from the list"
    return f"#!/usr/bin/env bash\n# {code}: reopen its session\ncd {shlex.quote(str(d))} || exit 1\n{cmd}\n"


def launch(script, title, mode):
    """Open `script` in a new terminal. Returns (how, message)."""
    script = str(script)
    if mode == "print":
        return "print", f"bash {shlex.quote(script)}"
    custom = os.environ.get("VS_TERMINAL_CMD")
    if custom:
        subprocess.Popen(shlex.split(custom) + [script])
        return "custom", f"{custom} {script}"
    if mode in ("auto", "terminal"):
        if sys.platform == "darwin" and shutil.which("osascript"):
            esc = script.replace("\\", "\\\\").replace('"', '\\"')  # AppleScript string, quoted for the shell
            do = f'tell application "Terminal" to do script "bash " & quoted form of "{esc}"'
            subprocess.run(["osascript", "-e", do,
                            "-e", 'tell application "Terminal" to activate'], capture_output=True)
            return "terminal", "opened in a new Terminal window"
        if os.name == "nt" and shutil.which("wt"):
            subprocess.Popen(["wt", "-w", "0", "nt", "--title", title, "bash", script])
            return "terminal", "opened in a new Windows Terminal tab"
        if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
            for term, args in (("x-terminal-emulator", ["-e"]), ("gnome-terminal", ["--"]), ("konsole", ["-e"]),
                               ("kitty", []), ("alacritty", ["-e"]), ("xterm", ["-e"])):
                if shutil.which(term):
                    subprocess.Popen([term, *args, "bash", script])
                    return "terminal", f"opened in a new {term} window"
    if mode in ("auto", "tmux") and shutil.which("tmux"):
        name = re.sub(r"[^A-Za-z0-9_-]", "_", title)[:30]
        if os.environ.get("TMUX"):
            subprocess.run(["tmux", "new-window", "-n", name, f"bash {shlex.quote(script)}"], capture_output=True)
            return "tmux", f"opened in tmux window '{name}'"
        subprocess.run(["tmux", "new-session", "-d", "-s", name, f"bash {shlex.quote(script)}"], capture_output=True)
        return "tmux", f"running in tmux session '{name}': attach with  tmux attach -t {name}"
    return "print", f"no terminal to open here; start it with:  bash {shlex.quote(script)}"


def task_set_env(d):
    os.environ["VS_WORKSPACE"] = str(ws_of(d))
    import task
    return task


def default_prefix(name, root):
    """First two letters of the name, unless another brand already uses them (task codes must not clash)."""
    used = {brand_meta(d).get("prefix", "").upper() for d in (root.iterdir() if root.is_dir() else [])
            if (d / "brand.json").exists() and d.name != name}
    letters = re.sub(r"[^A-Za-z]", "", name).upper() or "AD"
    abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    cands = [letters[:2]] + [letters[0] + c for c in letters[1:] + abc] + [a + b for a in abc for b in abc]
    return next(c for c in cands if len(c) > 1 and c not in used)


def cmd_new(a):
    root = brands_root()
    d = root / a.name
    if (d / "brand.json").exists() and not a.force:
        die(f"brand '{a.name}' already exists: {d}")
    prefix = (a.prefix or default_prefix(a.name, root)).upper()
    d.mkdir(parents=True, exist_ok=True)
    meta = init_brand(d, a.name, prefix, a.host if a.host != "auto" else None)
    print(f"brand {a.name} -> {d}\n  task codes {prefix}0001, {prefix}0002, ...\n  next: fill in "
          f"{ws_of(d) / 'style' / 'brand.md'} (colours, fonts, voice, claims rules), add footage/logos with "
          f"`vs add`, then `vs brand job {shlex.quote(a.name)} \"<brief>\"`")
    return meta


def cmd_list(a):
    root = brands_root()
    rows = []
    for d in sorted(root.iterdir()) if root.is_dir() else []:
        if not (d / "brand.json").exists():
            continue
        m = brand_meta(d)
        hist = [load_json(p) for p in (ws_of(d) / "history").glob("*.json")]
        open_ = sum(1 for t in hist if t.get("status") != "closed")
        rows.append(f"{m['name']:20s} {m.get('prefix', ''):4s} {len(hist):3d} ads, {open_} open   {d}")
    print("\n".join(rows) if rows else f"no brands yet in {root}: vs brand new <Name>")


def cmd_job(a):
    d = brand_dir(a.brand)
    meta = brand_meta(d)
    ws = ws_of(d)
    task = task_set_env(d)
    brief = Path(a.brief).read_text() if a.brief else (a.text or "")
    if not brief.strip():
        die("give the brief as text or --brief <file>")
    code = (a.code or next_code(ws, meta["prefix"])).upper()
    if (ws / "history" / f"{code}.json").exists():
        die(f"{code} already exists: vs brand open {code}")
    title = a.title or re.split(r"[.\n]", brief.strip())[0][:60]
    project = f"{slug(meta['name'])}-{code.lower()}"
    pd = ws / "projects" / project
    for sub in ("raw", "refs", "work/gfx", "out", "assets/broll", "assets/images", "assets/logos", "assets/music",
                "assets/sfx", "assets/fonts", "assets/luts", "assets/graphics"):
        (pd / sub).mkdir(parents=True, exist_ok=True)
    tmpl = PLUGIN / "defaults" / "project.md"
    if not (pd / "project.md").exists():
        (pd / "project.md").write_text(tmpl.read_text().replace("{{NAME}}", project) if tmpl.exists()
                                       else f"# {project}\n")
    (pd / "brief.md").write_text(brief.strip() + "\n")
    sys.argv = ["task", "new", code, "--project", project, "--client", meta["name"], "--title", title,
                "--brief", str(pd / "brief.md")]
    task.main()
    host = detect_host(meta, a.host)
    sid = str(uuid.uuid4()) if host == "claude" else None
    prompt = pd / "work" / "kickoff.md"
    brief_rel = os.path.relpath(pd / "brief.md", d)
    prompt.write_text(kickoff(meta["name"], code, title, project, brief_rel) + "\n")
    script = pd / "work" / "start-session.sh"
    script.write_text(session_script(d, host, sid, code, title, prompt))
    script.chmod(0o755)
    (pd / "work" / "resume-session.sh").write_text(resume_script(d, host, sid, code))
    (pd / "work" / "resume-session.sh").chmod(0o755)
    if a.open == "cloud":
        how, msg = "cloud", (f"cloud: start a new session in {d} with the prompt in {prompt} "
                             f"(agents: create_session with that prompt)")
    elif a.open == "none":
        how, msg = "none", f"not started; start later with: vs brand open {code}"
    else:
        how, msg = launch(script, f"{code} {title}", a.open)
    t = task.load(code)
    t.setdefault("sessions", []).append({"host": host, "id": sid, "started": task.now(), "how": how,
                                         "start": str(script), "resume": str(pd / "work" / "resume-session.sh")})
    task.save(t)
    print(f"{code} for {meta['name']}: \"{title}\"\n  project  {pd}\n  session  {host}"
          f"{f' {sid}' if sid else ''}: {msg}\n  board    vs brand jobs {meta['name']}")
    if a.json:
        print(json.dumps({"code": code, "project": str(pd), "host": host, "session_id": sid, "how": how,
                          "start": str(script), "prompt": str(prompt)}))


def tasks_of(d):
    out = []
    for p in sorted((ws_of(d) / "history").glob("*.json")):
        try:
            out.append(load_json(p))
        except (ValueError, OSError):
            pass
    return out


def cmd_jobs(a):
    root = brands_root()
    ds = [brand_dir(a.brand)] if a.brand else [d for d in sorted(root.iterdir()) if (d / "brand.json").exists()] \
        if root.is_dir() else []
    any_ = False
    for d in ds:
        ts = tasks_of(d)
        if not ts:
            continue
        any_ = True
        print(f"== {brand_meta(d)['name']}  ({d})")
        for t in sorted(ts, key=lambda t: t.get("code", "")):
            s = (t.get("sessions") or [{}])[-1]
            last = t["versions"][-1]["version"] if t.get("versions") else "-"
            fb = sum(1 for f in t.get("feedback", []) if f.get("status") == "open")
            print(f"  {t['code']:8s} {t.get('status', ''):12s} last {last:4s} {fb} open note(s)  "
                  f"{(t.get('title') or '')[:40]:40s} {s.get('host', '-')}  reopen: vs brand open {t['code']}")
    if not any_:
        print("no ads yet: vs brand job <Brand> \"<brief>\"")


def find_task(code):
    root = brands_root()
    hits = []
    for d in sorted(root.iterdir()) if root.is_dir() else []:
        p = ws_of(d) / "history" / f"{code.upper()}.json"
        if p.exists():
            hits.append((d, load_json(p)))
    if len(hits) > 1:   # two brands with the same code letters
        rows = []
        for d, t in hits:
            s = (t.get("sessions") or [{}])[-1]
            rows.append(f"  {brand_meta(d)['name']}: bash {shlex.quote(s.get('resume') or str(d))}")
        die(f"{code.upper()} is an ad in {len(hits)} brands; reopen the one you mean with:\n" + "\n".join(rows))
    if hits:
        return hits[0]
    die(f"no ad {code} in any brand under {root}")


def cmd_open(a):
    d, t = find_task(a.code)
    s = (t.get("sessions") or [None])[-1]
    pd = ws_of(d) / "projects" / (t.get("project") or "")
    script = Path(s["resume"]) if s and s.get("resume") and Path(s["resume"]).exists() else None
    if not script:
        host = detect_host(brand_meta(d), a.host)
        script = pd / "work" / "resume-session.sh"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(resume_script(d, host, None, t["code"]))
        script.chmod(0o755)
    how, msg = launch(script, f"{t['code']} {t.get('title') or ''}", a.open)
    print(f"{t['code']}: {msg}")


def cmd_where(a):
    if a.brand:
        d = brand_dir(a.brand)
        print(f"brand      {d}\nworkspace  {ws_of(d)}\nprojects   {ws_of(d) / 'projects'}\nhistory    {ws_of(d) / 'history'}")
    else:
        print(f"brands root  {brands_root()}  (set VS_BRANDS to change)")


def main():
    ap = argparse.ArgumentParser(prog="vs brand", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("name")
    p.add_argument("--prefix", help="task code letters (default: the first two of the name)")
    p.add_argument("--host", choices=["auto", "claude", "codex"], default="auto")
    p.add_argument("--force", action="store_true")
    sub.add_parser("list")
    p = sub.add_parser("job")
    p.add_argument("brand", help="brand name, or . for the brand folder you are in")
    p.add_argument("text", nargs="?", help="the brief, in words")
    p.add_argument("--brief", help="the brief as a file")
    p.add_argument("--title")
    p.add_argument("--code", help="task code (default: the brand prefix + the next number)")
    p.add_argument("--host", choices=["auto", "claude", "codex"], default="auto")
    p.add_argument("--open", choices=["auto", "terminal", "tmux", "print", "cloud", "none"], default="auto")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("jobs")
    p.add_argument("brand", nargs="?")
    p = sub.add_parser("open")
    p.add_argument("code")
    p.add_argument("--host", choices=["auto", "claude", "codex"], default="auto")
    p.add_argument("--open", choices=["auto", "terminal", "tmux", "print"], default="auto")
    p = sub.add_parser("where")
    p.add_argument("brand", nargs="?")
    a = ap.parse_args()
    {"new": cmd_new, "list": cmd_list, "job": cmd_job, "jobs": cmd_jobs, "open": cmd_open, "where": cmd_where}[a.cmd](a)


if __name__ == "__main__":
    main()
