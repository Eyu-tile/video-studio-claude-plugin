#!/usr/bin/env python3
"""Evaluation suite: measure how well the agent edits, the same way every release, and catch regressions.

A suite is a folder of cases; each case is a brief, the footage it needs (made with ffmpeg, so no files ship),
and the properties a good edit must have. The agent makes each edit; `vs eval` only prepares and scores.

  vs eval list [--suite S]                          the cases and what each checks
  vs eval prepare [--suite S] -o evals/run-2026-12-03 [--only case1,case2]
        a workspace per run: one project per case with its footage, brief.md and a task, plus batch.json so
        `vs batch run <run>/batch.json --stage draft` (or you, case by case) makes the edits. Each edit must end
        as <project>/out/final.mp4 with its EDL at <project>/work/edl.json.
  vs eval score <run> [--json]                      check every case -> <run>/scorecard.json + scorecard.md
  vs eval compare <older run> <newer run>           what got better, what regressed (exit 1 on a regression)

The default suite ships with the plugin (plugins/video-studio/eval/suite). Checks a case can ask for:
  duration [min, max] s · aspect "9:16" · shots_min / shots_max · broll_min s · texts_min · captions (the
  EDL names a captions file or has texts) · qa (vs qa passes) · visual_qa (vs qa visual has no FAIL) ·
  lufs [target, tolerance] · match {"reference": "<footage>", "min": 70, "on": ["pace", "hook"]} (vs match) ·
  uses [footage names that must appear] · avoids [footage names that must not appear]
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, need, probe, save_json, timeline  # noqa: E402

PLUGIN = Path(__file__).resolve().parent.parent
VS = PLUGIN / "cli" / "vs"
DEFAULT_SUITE = PLUGIN / "eval" / "suite"


def suite_cases(suite, only=None):
    root = Path(suite) if suite else DEFAULT_SUITE
    cases = []
    for f in sorted(root.glob("*/case.json")):
        c = load_json(f)
        c.setdefault("id", f.parent.name)
        c["_dir"] = str(f.parent)
        if not only or c["id"] in only:
            cases.append(c)
    if not cases:
        die(f"no cases in {root}" + (f" matching {', '.join(only)}" if only else ""))
    return cases


def cmd_list(a):
    for c in suite_cases(a.suite):
        print(f"{c['id']:<24} {c.get('title', '')}")
        print(f"{'':<24} checks: {', '.join(c.get('expect', {}))}")


def make_footage(c, raw):
    raw.mkdir(parents=True, exist_ok=True)
    for f in c.get("footage", []):
        dest = raw / f["name"]
        if dest.exists():
            continue
        if f.get("concat"):  # hard cuts between footage made above (same size and codec)
            lst = raw / f"_{dest.stem}.txt"
            lst.write_text("".join(f"file '{(raw / n).resolve()}'\n" for n in f["concat"]))
            r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                                "-c", "copy", str(dest)], capture_output=True, text=True)
            lst.unlink()
            if r.returncode != 0:
                die(f"{c['id']}: could not make {f['name']}: {r.stderr[-400:]}")
            continue
        cmd = ["ffmpeg", "-y", "-hide_banner", "-v", "error", "-f", "lavfi", "-i", f["video"]] if f.get("video") else \
              ["ffmpeg", "-y", "-hide_banner", "-v", "error"]
        if f.get("audio"):
            cmd += ["-f", "lavfi", "-i", f["audio"]]
        if f.get("video"):
            cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
        if f.get("audio"):
            cmd += ["-c:a", "aac" if dest.suffix in (".mp4", ".mov", ".m4a") else "pcm_s16le"]
        if f.get("video") and f.get("audio"):
            cmd += ["-shortest"]
        cmd += ["-t", str(f.get("seconds", 60))]   # never let an endless generator run forever
        r = subprocess.run(cmd + [str(dest)], capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            die(f"{c['id']}: could not make {f['name']}: {r.stderr[-400:]}")


def cmd_prepare(a):
    need("ffmpeg")
    run = Path(a.out).resolve()
    ws = run / "video-studio"
    cases = suite_cases(a.suite, set(a.only.split(",")) if a.only else None)
    items = []
    for c in cases:
        proj = ws / "projects" / c["id"]
        for d in ("raw", "work", "out", "refs"):
            (proj / d).mkdir(parents=True, exist_ok=True)
        make_footage(c, proj / "raw")
        brief = (f"# {c.get('title', c['id'])}\n\n{c['brief'].strip()}\n\n## Hand-in\n\nRender the finished edit to "
                 f"`out/final.mp4` and keep its EDL at `work/edl.json` (this is an evaluation case; "
                 "nothing is delivered or posted).\n")
        (proj / "brief.md").write_text(brief)
        bdir = run / "briefs"
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / f"{c['id']}.md").write_text(brief)
        items.append({"code": c["id"], "title": c.get("title", c["id"]), "project": c["id"],
                      "brief_file": f"briefs/{c['id']}.md", "status": "ready", "runs": []})
        save_json(proj / "work" / "case.json", {k: v for k, v in c.items() if k != "_dir"})
    save_json(run / "batch.json", {"schema": 1, "name": run.name, "client": "eval", "source": str(Path(a.suite or DEFAULT_SUITE)),
                                   "items": items})
    save_json(run / "run.json", {"created": time.strftime("%Y-%m-%d %H:%M"), "suite": str(Path(a.suite or DEFAULT_SUITE)),
                                 "cases": [c["id"] for c in cases], "plugin_version": plugin_version()})
    print(f"eval run {run.name}: {len(cases)} case(s) in {ws / 'projects'}")
    print(f"next: VS_WORKSPACE={ws} vs batch run {run / 'batch.json'} --stage draft   (or edit each case yourself)\n"
          f"then: vs eval score {run}")


def plugin_version():
    try:
        return load_json(PLUGIN / ".claude-plugin" / "plugin.json").get("version")
    except (OSError, ValueError):
        return None


def vs(*args, env=None):
    import os
    return subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env={**os.environ, **(env or {})})


def check_case(c, proj, ws):
    final, edl_p = proj / "out" / "final.mp4", proj / "work" / "edl.json"
    res = []

    def put(name, ok, detail):
        res.append({"check": name, "ok": bool(ok), "detail": detail})

    if not final.exists() or not edl_p.exists():
        put("hand-in", False, "out/final.mp4 and work/edl.json are both required")
        return res
    edl = load_json(edl_p)
    info = probe(str(final))
    exp = c.get("expect", {})
    shots = [it for it in timeline(edl) if it["first"]]
    names = [Path(it["src"]).name for it in shots]
    if "duration" in exp:
        lo, hi = exp["duration"]
        put("duration", lo - 0.05 <= info["duration"] <= hi + 0.05, f"{info['duration']:.2f}s (want {lo}-{hi}s)")
    if "aspect" in exp:
        w, h = (int(x) for x in exp["aspect"].split(":"))
        ok = info["width"] and abs(info["width"] / info["height"] - w / h) < 0.01
        put("aspect", ok, f"{info['width']}x{info['height']} (want {exp['aspect']})")
    if "shots_min" in exp:
        put("shots_min", len(shots) >= exp["shots_min"], f"{len(shots)} shots (want >= {exp['shots_min']})")
    if "shots_max" in exp:
        put("shots_max", len(shots) <= exp["shots_max"], f"{len(shots)} shots (want <= {exp['shots_max']})")
    if "broll_min" in exp:
        short = [f"{k + 1}:{it['out_end'] - it['out_start']:.2f}s" for k, it in enumerate(shots)
                 if it["seg"].get("mute") and it["out_end"] - it["out_start"] < exp["broll_min"] - 1e-3]
        put("broll_min", not short, ", ".join(short) or f"all b-roll >= {exp['broll_min']}s")
    if "texts_min" in exp:
        n = len(edl.get("texts", []))
        put("texts_min", n >= exp["texts_min"], f"{n} on-screen texts (want >= {exp['texts_min']})")
    if exp.get("captions"):
        has = bool(edl.get("captions") or edl.get("texts"))
        put("captions", has, "captions/texts present" if has else "no captions or on-screen text")
    if "uses" in exp:
        miss = [u for u in exp["uses"] if not any(n == u or n.startswith(Path(u).stem) for n in names)]
        put("uses", not miss, "missing " + ", ".join(miss) if miss else "all required footage used")
    if "avoids" in exp:
        bad = [u for u in exp["avoids"] if any(n == u or n.startswith(Path(u).stem) for n in names)]
        put("avoids", not bad, "used " + ", ".join(bad) if bad else "none of the banned footage")
    if "lufs" in exp:
        target, tol = exp["lufs"]
        out = vs("qa", final, "--lufs", target, "-o", proj / "work" / "eval_qa_lufs.json").stdout
        m = re.search(r"integrated (-?\d+(?:\.\d+)?) LUFS", out)
        val = float(m.group(1)) if m else None
        put("lufs", val is not None and abs(val - target) <= tol, f"{val} LUFS (want {target} +/- {tol})")
    if exp.get("qa"):
        r = vs("qa", final, "--edl", edl_p, "-o", proj / "work" / "eval_qa.json")
        fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
        put("qa", r.returncode == 0, "; ".join(fails[:3]) or "vs qa passed")
    if exp.get("visual_qa"):
        r = vs("qa", "visual", edl_p, "--video", final, "-o", proj / "work" / "eval_qa_visual", env={"VS_WORKSPACE": str(ws)})
        fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
        put("visual_qa", r.returncode == 0, "; ".join(fails[:3]) or "no visual FAIL")
    if "match" in exp:
        ref = proj / "raw" / exp["match"]["reference"]
        mj = proj / "work" / "eval_match.json"
        vs("match", ref, final, "-o", mj, "--edl", edl_p)
        m = load_json(mj) if mj.exists() else {"score": 0, "scores": {}}
        on = exp["match"].get("on")
        score = round(sum(m["scores"].get(k, 0) for k in on) / len(on)) if on else m["score"]
        put("match", score >= exp["match"]["min"], f"closeness {score}/100" + (f" on {', '.join(on)}" if on else "")
            + f" (want >= {exp['match']['min']})")
    return res


def cmd_score(a):
    run = Path(a.run).resolve()
    ws = run / "video-studio"
    meta = load_json(run / "run.json")
    cases = {c["id"]: c for c in suite_cases(meta["suite"])}
    card = {"run": run.name, "scored": time.strftime("%Y-%m-%d %H:%M"), "plugin_version": plugin_version(), "cases": []}
    for cid in meta["cases"]:
        proj = ws / "projects" / cid
        c = load_json(proj / "work" / "case.json") if (proj / "work" / "case.json").exists() else cases[cid]
        res = check_case(c, proj, ws)
        passed = sum(r["ok"] for r in res)
        card["cases"].append({"id": cid, "title": c.get("title", cid), "passed": passed, "total": len(res),
                              "score": round(100 * passed / len(res)) if res else 0, "checks": res})
    total = sum(c["total"] for c in card["cases"])
    card["score"] = round(100 * sum(c["passed"] for c in card["cases"]) / total) if total else 0
    save_json(run / "scorecard.json", card)
    md = [f"# Eval {run.name}", "", f"Video Studio {card['plugin_version']}, scored {card['scored']}: **{card['score']}/100** "
          f"({sum(c['passed'] for c in card['cases'])} of {total} checks).", "",
          "| Case | Score | Failed checks |", "|---|---|---|"]
    for c in card["cases"]:
        bad = "; ".join(f"{r['check']}: {r['detail']}" for r in c["checks"] if not r["ok"]) or "-"
        md.append(f"| {c['id']} | {c['score']} | {bad} |")
    (run / "scorecard.md").write_text("\n".join(md) + "\n")
    if a.json:
        print(json.dumps(card, indent=1))
        return
    print(f"eval {run.name}: {card['score']}/100")
    for c in card["cases"]:
        print(f"  {c['id']:<24} {c['score']:>3}  ({c['passed']}/{c['total']})")
        for r in c["checks"]:
            if not r["ok"]:
                print(f"      x {r['check']}: {r['detail']}")
    print(f"scorecard -> {run / 'scorecard.md'}")


def cmd_compare(a):
    old, new = (load_json(Path(p) / "scorecard.json") for p in (a.older, a.newer))
    o = {c["id"]: {r["check"]: r["ok"] for r in c["checks"]} for c in old["cases"]}
    regress, better = [], []
    for c in new["cases"]:
        for r in c["checks"]:
            before = o.get(c["id"], {}).get(r["check"])
            if before is True and not r["ok"]:
                regress.append(f"{c['id']}: {r['check']} now fails ({r['detail']})")
            elif before is False and r["ok"]:
                better.append(f"{c['id']}: {r['check']} now passes")
    print(f"{old['run']} {old['score']}/100 -> {new['run']} {new['score']}/100")
    for x in better:
        print(f"  + {x}")
    for x in regress:
        print(f"  - REGRESSION {x}")
    if not better and not regress:
        print("  no check changed")
    sys.exit(1 if regress else 0)


def main():
    ap = argparse.ArgumentParser(prog="vs eval", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--suite")
    p = sub.add_parser("prepare")
    p.add_argument("--suite")
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--only")
    p = sub.add_parser("score")
    p.add_argument("run")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("compare")
    p.add_argument("older")
    p.add_argument("newer")
    a = ap.parse_args()
    {"list": cmd_list, "prepare": cmd_prepare, "score": cmd_score, "compare": cmd_compare}[a.cmd](a)


if __name__ == "__main__":
    main()
