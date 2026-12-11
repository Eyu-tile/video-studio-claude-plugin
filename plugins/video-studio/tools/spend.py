#!/usr/bin/env python3
"""Generation memory and budget: what every AI generation cost, whether it was kept, and what was
learned, so the next prompt starts from what worked and no project spends past its budget.

  vs spend budget --project P [--set 300]       a project's budget in credits; shows spent and left
  vs spend check --project P --need 45          before generating: exit 1 (and say so) if it would go over
  vs spend log --project P --model seedance_2_5 --credits 12 --kind video --name b03_bathroom \\
        --prompt "..." [--job <id>] [--outcome kept|rejected|pending] [--why "..."] [--brand B]
  vs spend outcome <job|name> kept|rejected --why "label wrong; use the bottle photo as reference" [--project P]
  vs spend recall "foot close-up on a bathroom floor" [--model seedance_2_5] [--brand B] [-n 6]
        past prompts closest to this one: kept ones to start from, rejected ones with what went wrong
  vs spend reuse "doctor freezing a wart" --project P [-n 5]
        clips you already own that match (project library, then kept generations) - check before paying
  vs spend report [--brand B] [--project P]     credits by model and project, rejection rate per model
  vs spend import catalog.jsonl --brand B        load an existing generation catalogue (verdict use/reject -> kept/rejected)

The ledger is one JSON line per generation in <workspace>/library/<Brand>/generations.jsonl (with --brand,
or the brand of the project's task) or <workspace>/generations.jsonl, so every project of a brand learns
from the others. `vs gen done` and `vs gen fail` write to it automatically.
"""
import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, save_json  # noqa: E402
import library  # noqa: E402  (tokens, Ranker)
import present  # noqa: E402  (workspace)


def brand_of(brand, project):
    if brand:
        return brand
    if project:
        try:
            import lessons
            return lessons.brand_for_project(project)
        except Exception:  # noqa: BLE001 - no task history: workspace-wide ledger
            return None
    return None


def ledger_path(brand=None, project=None):
    ws = present.workspace()
    b = brand_of(brand, project)
    if b:
        import lessons
        return lessons.brand_dir(b) / "generations.jsonl"
    return ws / "generations.jsonl"


def read(path):
    if not path.exists():
        return []
    rows = []
    for ln in path.read_text().splitlines():
        if ln.strip():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                continue
    return rows


def read_scope(brand=None, project=None):
    """Ledger rows for a brand or project; with neither, every ledger (workspace and each brand's), since a
    project with a client task logs into its brand's ledger."""
    if brand or project:
        return read(ledger_path(brand, project))
    lib = present.workspace() / "library"
    paths = [present.workspace() / "generations.jsonl"] + (sorted(lib.glob("*/generations.jsonl")) if lib.is_dir() else [])
    return [r for p in paths for r in read(p)]


def write_all(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def append(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def record(project=None, brand=None, **row):
    """Add one generation to the ledger (used by vs gen). Returns the row."""
    row = {"ts": round(time.time(), 1), "date": time.strftime("%Y-%m-%d"), "project": project,
           **{k: v for k, v in row.items() if v is not None}}
    row.setdefault("outcome", "pending")
    append(ledger_path(brand, project), row)
    return row


def set_outcome(key, outcome, why=None, project=None, brand=None):
    path = ledger_path(brand, project)
    rows = read(path)
    hits = [r for r in rows if key in (r.get("job"), r.get("name"))]
    if not hits:
        return None
    r = hits[-1]   # the latest attempt with that name
    r["outcome"] = outcome
    if why:
        r["why"] = why
    write_all(path, rows)
    return r


def budget_file(project):
    return present.workspace() / "projects" / project / "work" / "budget.json"


def spent(project, brand=None):
    return round(sum(float(r.get("credits") or 0) for r in read(ledger_path(brand, project)) if r.get("project") == project), 2)


def cmd_budget(a):
    f = budget_file(a.project)
    if not f.parent.parent.is_dir():
        die(f"project {a.project} not found")
    b = load_json(f) if f.exists() else {}
    if a.set is not None:
        b = {"limit": a.set, "unit": "credits", "set": time.strftime("%Y-%m-%d %H:%M")}
        save_json(f, b)
    s = spent(a.project, a.brand)
    if "limit" in b:
        print(f"{a.project}: spent {s:g} of {b['limit']:g} credits, {b['limit'] - s:g} left")
    else:
        print(f"{a.project}: spent {s:g} credits; no budget set (vs spend budget --project {a.project} --set N)")


def cmd_check(a):
    f = budget_file(a.project)
    s = spent(a.project, a.brand)
    if not f.exists():
        print(f"no budget for {a.project} (spent {s:g}); set one with vs spend budget --project {a.project} --set N")
        return
    lim = float(load_json(f)["limit"])
    left = lim - s
    if a.need > left + 1e-9:
        print(f"OVER BUDGET: this needs {a.need:g} credits, {a.project} has {left:g} left of {lim:g}. "
              f"Ask before generating, or raise the budget.")
        sys.exit(1)
    print(f"ok: {a.need:g} credits fits; {left - a.need:g} of {lim:g} left after it")


def cmd_log(a):
    row = record(project=a.project, brand=a.brand, model=a.model, credits=a.credits, kind=a.kind, name=a.name,
                 prompt=a.prompt, job=a.job, outcome=a.outcome, why=a.why, task=a.task, provider=a.provider)
    print(f"logged {row.get('name') or row.get('job') or 'generation'}: {row.get('model')} {row.get('credits') or 0:g} credits "
          f"({row['outcome']}) -> {ledger_path(a.brand, a.project)}")


def cmd_outcome(a):
    r = set_outcome(a.key, a.outcome, a.why, a.project, a.brand)
    if not r:
        die(f"no generation named or with job id '{a.key}' in {ledger_path(a.brand, a.project)}")
    print(f"{r.get('name') or r.get('job')}: {a.outcome}" + (f" ({a.why})" if a.why else ""))


def ranked(rows, query, n):
    docs = [{"name": r.get("name") or r.get("job") or "", "desc": r.get("prompt", ""), "tags": [],
             "folder": r.get("model", ""), "source": r.get("why", ""), "_row": r} for r in rows]
    if not docs:
        return []
    res = library.Ranker(docs).score(library.tokens(query))
    return [(s, d["_row"], h) for s, d, h in res if s > 0][:n]


def cmd_recall(a):
    rows = [r for r in read_scope(a.brand, a.project) if r.get("prompt")]
    if a.model:
        rows = [r for r in rows if r.get("model") == a.model]
    res = ranked(rows, a.query, a.n)
    if not res:
        print("nothing similar generated before")
        return
    for s, r, h in res:
        mark = {"kept": "KEPT    ", "rejected": "REJECTED", "pending": "pending "}.get(r.get("outcome"), r.get("outcome"))
        print(f"{mark} {r.get('model', '?'):<16} {r.get('name') or r.get('job') or ''}  ({r.get('credits') or 0:g} cr, "
              f"{r.get('project') or '-'})")
        print(f"         prompt: {r['prompt'][:160]}")
        if r.get("why"):
            print(f"         why:    {r['why'][:160]}")


def cmd_reuse(a):
    found = []
    try:
        proj = library.project_dir(a.project)
        clips = library.load_index(proj)["clips"]
        found += [("library", s, c["name"], c.get("desc", ""), c["ref"]) for s, c, h in
                  [x for x in library.Ranker(clips).score(library.tokens(a.query)) if x[0] > 0][: a.n]] if clips else []
    except SystemExit:
        pass
    kept = [r for r in read(ledger_path(a.brand, a.project)) if r.get("outcome") == "kept" and r.get("prompt")]
    found += [("generated", s, r.get("name") or r.get("job"), r["prompt"], r.get("file") or r.get("job") or "")
              for s, r, h in ranked(kept, a.query, a.n)]
    if not found:
        print("nothing you own matches; generating is the only option")
        return
    print("you may already have this (check before generating):")
    for where, s, name, desc, ref in sorted(found, key=lambda x: -x[1])[: a.n]:
        print(f"  {s:5.2f}  {where:<9} {name:<26} {desc[:90]}")
        print(f"         {ref}")


VERDICT = {"use": "kept", "used": "kept", "keep": "kept", "kept": "kept", "ok": "kept", "good": "kept",
           "reject": "rejected", "rejected": "rejected", "bad": "rejected", "fail": "rejected", "failed": "rejected"}


def cmd_import(a):
    """Load an existing generation catalogue (JSON list or JSONL): model, name, prompt|notes|desc, verdict|outcome,
    credits, id|job. Rows already in the ledger (same job id) are skipped."""
    path = ledger_path(a.brand, a.project)
    have = {r.get("job") for r in read(path) if r.get("job")}
    text = Path(a.file).read_text()
    try:
        data = json.loads(text)
        rows = data if isinstance(data, list) else data.get("items") or data.get("generations") or []
    except ValueError:
        rows = [json.loads(x) for x in text.splitlines() if x.strip()]
    added = 0
    out = read(path)
    for r in rows:
        job = r.get("job") or r.get("id")
        if job and job in have:
            continue
        prompt = next((r[k] for k in ("prompt", "notes", "desc", "description") if r.get(k)), None)
        verdict = str(r.get("outcome") or r.get("verdict") or "").lower()
        out.append({k: v for k, v in {
            "ts": r.get("ts"), "date": r.get("date"), "project": r.get("project") or a.project or r.get("set"),
            "model": r.get("model"), "kind": r.get("type") or r.get("kind"), "name": r.get("name"), "job": job,
            "prompt": prompt, "credits": r.get("credits"), "outcome": VERDICT.get(verdict, "pending"),
            "why": r.get("why") or r.get("reason"), "provider": "import"}.items() if v is not None})
        added += 1
    write_all(path, out)
    print(f"imported {added} generation(s) into {path} ({len(rows) - added} already there)")


def cmd_report(a):
    rows = read_scope(a.brand, a.project)
    if a.project:
        rows = [r for r in rows if r.get("project") == a.project]
    if not rows:
        print("no generations logged")
        return
    by_model = defaultdict(lambda: {"n": 0, "credits": 0.0, "rejected": 0, "kept": 0})
    by_proj = defaultdict(float)
    for r in rows:
        m = by_model[r.get("model") or "?"]
        m["n"] += 1
        m["credits"] += float(r.get("credits") or 0)
        m[r.get("outcome")] = m.get(r.get("outcome"), 0) + 1
        by_proj[r.get("project") or "-"] += float(r.get("credits") or 0)
    total = sum(by_proj.values())
    print(f"{len(rows)} generations, {total:g} credits")
    print(f"\n{'model':<22}{'runs':>6}{'credits':>10}{'kept':>6}{'rejected':>10}{'reject %':>10}")
    for m, v in sorted(by_model.items(), key=lambda x: -x[1]["credits"]):
        done = v["kept"] + v["rejected"]
        rate = f"{100 * v['rejected'] / done:.0f}%" if done else "-"
        print(f"{m:<22}{v['n']:>6}{v['credits']:>10g}{v['kept']:>6}{v['rejected']:>10}{rate:>10}")
    print(f"\n{'project':<30}{'credits':>10}")
    for p, c in sorted(by_proj.items(), key=lambda x: -x[1]):
        print(f"{p:<30}{c:>10g}")


def main():
    ap = argparse.ArgumentParser(prog="vs spend", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, project_required=False):
        p.add_argument("--project", required=project_required)
        p.add_argument("--brand")
        return p

    p = common(sub.add_parser("budget"), True)
    p.add_argument("--set", type=float, help="budget in credits")
    p = common(sub.add_parser("check"), True)
    p.add_argument("--need", type=float, required=True)
    p = common(sub.add_parser("log"))
    for k in ("model", "kind", "name", "prompt", "job", "why", "task", "provider"):
        p.add_argument(f"--{k}")
    p.add_argument("--credits", type=float)
    p.add_argument("--outcome", choices=["kept", "rejected", "pending"])
    p = common(sub.add_parser("outcome"))
    p.add_argument("key", help="job id or name")
    p.add_argument("outcome", choices=["kept", "rejected"])
    p.add_argument("--why")
    p = common(sub.add_parser("recall"))
    p.add_argument("query")
    p.add_argument("--model")
    p.add_argument("-n", type=int, default=6)
    p = common(sub.add_parser("reuse"), True)
    p.add_argument("query")
    p.add_argument("-n", type=int, default=5)
    common(sub.add_parser("report"))
    p = common(sub.add_parser("import"))
    p.add_argument("file", help="catalogue: JSON list or JSONL of past generations")
    a = ap.parse_args()
    {"budget": cmd_budget, "check": cmd_check, "log": cmd_log, "outcome": cmd_outcome, "recall": cmd_recall,
     "reuse": cmd_reuse, "report": cmd_report, "import": cmd_import}[a.cmd](a)


if __name__ == "__main__":
    main()
