#!/usr/bin/env python3
"""Batch production: one brief document with many ads -> one tracked task per ad, worked on in parallel by
headless Claude Code sessions, with one status board.

  vs batch plan briefs.md --client AcmeShoes --prefix AC [--name spring] [-o <ws>/batch/spring/batch.json]
        split the document at its headings (or '---' lines, or a JSON list) into one item per ad
  vs batch setup <batch.json>          per item: project (vs new), task (vs task new), brief.md in the project
  vs batch run <batch.json> [--stage plan|draft] [--parallel 3] [--only AC01,AC03] [--dry-run]
        [--max-turns 60] [--permission-mode acceptEdits] [--model sonnet]
        one headless Claude Code run per item (claude -p ... --output-format json), each in its own process;
        logs, cost and the session id are kept so a run can be continued
  vs batch status <batch.json>         the board: stage, last run, versions delivered, open feedback, cost
  vs batch continue <batch.json> <CODE> "the client approved the cut list; render the draft"
        resume that item's session with a message (your approval at a gate, or notes)

Stages: plan stops at the first approval gate (the cut list / shot plan written to the task, nothing paid
for); draft goes on to a preview render, QA, and the review and timeline pages, within the project budget
(vs spend check). Nothing is delivered or posted by a batch run.
The Claude command is `claude`; set VS_CLAUDE_CMD to use another (tests use a stand-in).
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, save_json  # noqa: E402
import present  # noqa: E402  (workspace, slug)

VS = Path(__file__).resolve().parent.parent / "cli" / "vs"

STAGE_TEXT = {
    "plan": ("Work up to the FIRST approval gate only: understand the brief and the footage, then write the edit plan "
             "(cut list or shot plan, hooks, what must be generated and its estimated credits) with `vs task note`. "
             "Do not generate anything paid and do not render finals. Stop and summarise what you need approved."),
    "draft": ("The plan is approved. Build the draft: generate only what the plan lists and only after `vs spend check` "
              "passes, render a preview, run `vs qa` and `vs qa visual`, then build and publish the review page and the "
              "timeline page. Log the version with `vs task deliver` (as a draft) and stop: do not deliver to the client "
              "or post anything."),
}


def split_doc(text):
    """[(title, body)] from a markdown/plain document: '#'-headings at the shallowest level used more than once,
    else '---' separators."""
    lines = text.splitlines()
    levels = [len(m.group(1)) for ln in lines for m in [re.match(r"^(#{1,6})\s+\S", ln)] if m]
    lvl = next((lv for lv in sorted(set(levels)) if levels.count(lv) > 1), None)
    items, cur, title = [], [], None
    if lvl:
        for ln in lines:
            m = re.match(rf"^#{{{lvl}}}\s+(.+?)\s*#*\s*$", ln)
            if m and not ln.startswith("#" * (lvl + 1)):
                if title is not None:
                    items.append((title, "\n".join(cur).strip()))
                title, cur = m.group(1).strip(), []
            elif title is not None:
                cur.append(ln)
        if title is not None:
            items.append((title, "\n".join(cur).strip()))
        return items
    parts = [p.strip() for p in re.split(r"^\s*-{3,}\s*$", text, flags=re.M) if p.strip()]
    # first line names the ad, the rest is its brief (an ad with no brief is not an ad)
    return [(p.splitlines()[0].strip("# ").strip()[:80], "\n".join(p.splitlines()[1:]).strip()) for p in parts]


def batch_dir(path):
    return Path(path).resolve().parent


def cmd_plan(a):
    src = Path(a.doc)
    if not src.exists():
        die(f"not found: {src}")
    if src.suffix.lower() == ".json":
        data = load_json(src)
        raw = [(d.get("title") or d.get("name"), d.get("brief") or d.get("text") or "") for d in data]
    else:
        raw = split_doc(src.read_text())
    raw = [(t, b) for t, b in raw if t and b.strip()]
    if not raw:
        die("no ads found: use one heading per ad (## Ad 1 ...), '---' between ads, or a JSON list")
    name = a.name or present.slug(src.stem) or "batch"
    out = Path(a.out) if a.out else present.workspace() / "batch" / name / "batch.json"
    items = []
    for i, (title, body) in enumerate(raw, 1):
        code = f"{a.prefix}{i:02d}"
        items.append({"code": code, "title": title, "project": f"{present.slug(name)}-{code.lower()}",
                      "brief_file": f"briefs/{code}.md", "status": "planned", "runs": []})
        bf = out.parent / "briefs" / f"{code}.md"
        bf.parent.mkdir(parents=True, exist_ok=True)
        bf.write_text(f"# {title}\n\n{body}\n")
    save_json(out, {"schema": 1, "name": name, "client": a.client, "source": str(src.resolve()), "items": items})
    print(f"batch {name}: {len(items)} ad(s) -> {out}")
    for it in items:
        print(f"  {it['code']}  {it['title'][:70]}")
    print(f"next: vs batch setup {out}")


def vs(*args, cwd=None):
    return subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, cwd=cwd)


def cmd_setup(a):
    b = load_json(a.batch)
    ws = present.workspace()
    for it in b["items"]:
        proj = ws / "projects" / it["project"]
        if not proj.exists():
            r = vs("new", it["project"], cwd=ws.parent)
            if r.returncode != 0:
                die(f"{it['code']}: vs new failed: {r.stderr.strip()}")
        brief = (batch_dir(a.batch) / it["brief_file"]).read_text()
        (proj / "brief.md").write_text(brief)
        if not (ws / "history" / f"{it['code']}.json").exists():
            r = vs("task", "new", it["code"], "--project", it["project"], "--client", b.get("client") or "-",
                   "--title", it["title"][:80], cwd=ws.parent)
            if r.returncode != 0:
                die(f"{it['code']}: vs task new failed: {r.stderr.strip()}")
        it["status"] = "ready" if it["status"] == "planned" else it["status"]
        print(f"  {it['code']}: project {it['project']}, task {it['code']}, brief.md")
    save_json(a.batch, b)
    print(f"ready: vs batch run {a.batch} --stage plan")


def claude_cmd(check=True):
    cmd = shlex.split(os.environ.get("VS_CLAUDE_CMD", "claude"))
    if check and (not cmd or not shutil.which(cmd[0])):
        die(f"the Claude Code command '{cmd[0] if cmd else ''}' was not found: batch runs drive headless Claude Code "
            "sessions; install Claude Code (https://claude.com/claude-code) or set VS_CLAUDE_CMD to its command")
    return cmd


def prompt_for(b, it, stage, ws):
    proj = ws / "projects" / it["project"]
    return (f"You are producing one ad in a batch for {b.get('client') or 'the client'}: \"{it['title']}\" (task {it['code']}, "
            f"project folder {proj}). The brief is in {proj / 'brief.md'}. Start with `vs task resume {it['code']}` and "
            f"`vs lessons brief --project {it['project']}`, and follow the video-edit and ugc-ads skills.\n\n"
            f"{STAGE_TEXT[stage]}\n\nWork only inside {proj} and the shared library. End with a short status: what is "
            "done, what you need, and the exact next step.")


def run_one(b, it, a, ws, logs):
    args = [*claude_cmd(check=False), "-p", prompt_for(b, it, a.stage, ws), "--output-format", "json"]
    if a.max_turns:
        args += ["--max-turns", str(a.max_turns)]
    if a.permission_mode:
        args += ["--permission-mode", a.permission_mode]
    if a.model:
        args += ["--model", a.model]
    if a.dry_run:
        return it, {"dry_run": True, "cmd": args}
    t0 = time.time()
    try:
        p = subprocess.run(args, capture_output=True, text=True, cwd=ws.parent, timeout=a.timeout)
        out, err, rc = p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out, err, rc = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout", -9
    res = {}
    try:
        res = json.loads(out[out.index("{"): out.rindex("}") + 1]) if "{" in out else {}
    except ValueError:
        res = {}
    log = logs / f"{it['code']}-{a.stage}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    save_json(log, {"cmd": args[:1] + ["-p", "<prompt>"] + args[3:], "returncode": rc, "stderr": err[-4000:], "result": res,
                    "stdout": out[-20000:] if not res else ""})
    ok = rc == 0 and not res.get("is_error")
    return it, {"stage": a.stage, "ok": ok, "returncode": rc, "seconds": round(time.time() - t0, 1),
                "session_id": res.get("session_id"), "cost_usd": res.get("total_cost_usd"),
                "summary": (res.get("result") or err or "")[-600:], "log": str(log), "at": time.strftime("%Y-%m-%d %H:%M")}


def cmd_run(a):
    b = load_json(a.batch)
    ws = present.workspace()
    logs = batch_dir(a.batch) / "logs"
    want = set(a.only.split(",")) if a.only else None
    items = [it for it in b["items"] if (not want or it["code"] in want)]
    if not items:
        die("no items to run")
    missing = [it["code"] for it in items if not (ws / "projects" / it["project"]).exists()]
    if missing and not a.dry_run:
        die(f"not set up: {', '.join(missing)} (vs batch setup {a.batch})")
    if not a.dry_run:
        claude_cmd()
    print(f"running {len(items)} item(s), stage {a.stage}, {a.parallel} at a time" + (" (dry run)" if a.dry_run else ""))
    with ThreadPoolExecutor(max_workers=max(1, a.parallel)) as ex:
        for it, r in ex.map(lambda it: run_one(b, it, a, ws, logs), items):
            if a.dry_run:
                print(f"  {it['code']}: " + " ".join(shlex.quote(x) for x in r["cmd"][:2]) + " '<prompt>' "
                      + " ".join(shlex.quote(x) for x in r["cmd"][3:]))
                continue
            it["runs"].append(r)
            it["status"] = f"{a.stage}: {'waiting for you' if r['ok'] else 'failed'}"
            print(f"  {it['code']}: {'ok' if r['ok'] else 'FAILED'} in {r['seconds']}s"
                  + (f", ${r['cost_usd']:.2f}" if r.get("cost_usd") else "") + f" -> {r['log']}")
    if not a.dry_run:
        save_json(a.batch, b)
        print(f"board: vs batch status {a.batch}")


def task_info(code, ws):
    f = ws / "history" / f"{code}.json"
    if not f.exists():
        return {}
    t = load_json(f)
    return {"versions": len(t.get("versions", [])), "last": (t.get("versions") or [{}])[-1].get("version", "-"),
            "open": sum(1 for x in t.get("feedback", []) if x.get("status") == "open"), "task_status": t.get("status")}


def cmd_status(a):
    b = load_json(a.batch)
    ws = present.workspace()
    print(f"batch {b['name']} ({b.get('client') or '-'}): {len(b['items'])} ad(s)\n")
    print(f"{'code':<7}{'status':<26}{'versions':>9}{'open notes':>12}{'cost':>9}  title / last summary")
    total = 0.0
    for it in b["items"]:
        ti = task_info(it["code"], ws)
        cost = sum(float(r.get("cost_usd") or 0) for r in it.get("runs", []))
        total += cost
        last = (it.get("runs") or [{}])[-1].get("summary", "")
        last = " ".join(last.split())[:70]
        print(f"{it['code']:<7}{it['status'][:25]:<26}{ti.get('versions', 0):>9}{ti.get('open', 0):>12}{cost:>9.2f}  "
              f"{it['title'][:50]}" + (f"\n{'':<63}{last}" if last else ""))
    print(f"\ntotal run cost ${total:.2f}")


def cmd_continue(a):
    b = load_json(a.batch)
    it = next((x for x in b["items"] if x["code"] == a.code), None)
    if not it:
        die(f"no item {a.code}")
    sid = next((r.get("session_id") for r in reversed(it.get("runs", [])) if r.get("session_id")), None)
    if not sid:
        die(f"{a.code} has no session to continue yet (vs batch run --only {a.code})")
    ws = present.workspace()
    args = [*claude_cmd(), "-p", a.message, "--resume", sid, "--output-format", "json"]
    if a.permission_mode:
        args += ["--permission-mode", a.permission_mode]
    p = subprocess.run(args, capture_output=True, text=True, cwd=ws.parent, timeout=a.timeout)
    try:
        res = json.loads(p.stdout[p.stdout.index("{"): p.stdout.rindex("}") + 1])
    except ValueError:
        res = {}
    log = batch_dir(a.batch) / "logs" / f"{a.code}-continue-{time.strftime('%Y%m%d-%H%M%S')}.json"
    save_json(log, {"message": a.message, "returncode": p.returncode, "result": res, "stderr": p.stderr[-4000:]})
    ok = p.returncode == 0 and not res.get("is_error")
    it["runs"].append({"stage": "continue", "ok": ok, "session_id": res.get("session_id") or sid,
                       "cost_usd": res.get("total_cost_usd"), "summary": (res.get("result") or "")[-600:], "log": str(log),
                       "at": time.strftime("%Y-%m-%d %H:%M")})
    it["status"] = "continued: waiting for you" if ok else "continue failed"
    save_json(a.batch, b)
    print((res.get("result") or p.stderr or "")[-1500:])


def main():
    ap = argparse.ArgumentParser(prog="vs batch", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("doc")
    p.add_argument("--client")
    p.add_argument("--prefix", default="AD", help="task code prefix (codes become PREFIX01, PREFIX02, ...)")
    p.add_argument("--name")
    p.add_argument("-o", "--out")
    p = sub.add_parser("setup")
    p.add_argument("batch")
    p = sub.add_parser("run")
    p.add_argument("batch")
    p.add_argument("--stage", choices=list(STAGE_TEXT), default="plan")
    p.add_argument("--parallel", type=int, default=3)
    p.add_argument("--only")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--max-turns", type=int)
    p.add_argument("--permission-mode")
    p.add_argument("--model")
    p.add_argument("--timeout", type=int, default=7200, help="seconds per item (default 2 h)")
    p = sub.add_parser("status")
    p.add_argument("batch")
    p = sub.add_parser("continue")
    p.add_argument("batch")
    p.add_argument("code")
    p.add_argument("message")
    p.add_argument("--permission-mode")
    p.add_argument("--timeout", type=int, default=7200)
    a = ap.parse_args()
    {"plan": cmd_plan, "setup": cmd_setup, "run": cmd_run, "status": cmd_status, "continue": cmd_continue}[a.cmd](a)


if __name__ == "__main__":
    main()
