#!/usr/bin/env python3
"""One ad, several hooks: a shared body plus one opening per hook, kept in a single ad file.

Hook variants of an ad differ only in their first seconds. Keeping them as separate edit lists means
every body fix has to be made N times and drifts apart. An ad file keeps the body once:

  {"name": "launch",
   "globals": {"grade": "natural", "music": {...}},          settings every hook shares
   "body":  {"segments": [...], "texts": [...], "overlays": [...], "tracks": [...], ...},  times from body start
   "hooks": {"H1": {"segments": [...], "texts": [...], "globals": {"music": {...}}}, "H2": {...}}}

  vs ad from work/h1.edl.json work/h2.edl.json [...] --names H1,H2 -o work/ad.json   factor existing edits
  vs ad split work/ad.json [-o work/ads]          one EDL per hook: <name>_<hook>.edl.json (body shifted after the hook)
  vs ad info work/ad.json                         hooks, their lengths, the body, what each hook overrides
  vs ad render work/ad.json -o out/ads [-- <vs render args, {hook} is replaced>]
        splits, then renders every hook into one folder; the first render encodes the body, every later hook
        reuses it (vs render --since auto) and encodes only its opening.

Timed items (texts, overlays, blurs, sfx, track clips) that are identical in every hook after the hook's
length is taken off belong to the body; the rest stay with the hook that has them, at their own times.
"""
import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, save_json, timeline  # noqa: E402

TIMED = ("texts", "overlays", "blurs", "sfx")
TIME_KEYS = ("start", "end", "at")


def seg_key(s):
    return json.dumps(s, sort_keys=True)


def length(segs):
    if not segs:
        return 0.0
    tl = timeline({"segments": segs})
    return tl[-1]["out_end"] if tl else 0.0


def body_offset(hook_segs, body_segs):
    """Output time where the body's first shot starts (a transition into it starts it a little early)."""
    if not hook_segs:
        return 0.0
    tl = [it for it in timeline({"segments": list(hook_segs) + list(body_segs[:1])}) if it["first"]]
    return tl[len(hook_segs)]["out_start"] if len(tl) > len(hook_segs) else length(hook_segs)


def shift_item(it, dt):
    out = dict(it)
    for k in TIME_KEYS:
        if k in out and isinstance(out[k], (int, float)):
            out[k] = round(float(out[k]) + dt, 4)
    return out


def item_start(it):
    return float(it.get("start", it.get("at", 0.0)))


def body_split(edls):
    """Number of trailing segments every edit shares, compared exactly."""
    segs = [e["segments"] for e in edls]
    n = 0
    while n < min(len(s) for s in segs) and len({seg_key(s[-1 - n]) for s in segs}) == 1:
        n += 1
    return n


def cmd_from(a):
    paths = [Path(p) for p in a.edls]
    if len(paths) < 2:
        die("give two or more hook EDLs of the same ad")
    names = a.names.split(",") if a.names else [f"H{i + 1}" for i in range(len(paths))]
    if len(names) != len(paths):
        die(f"{len(names)} names for {len(paths)} EDLs")
    edls = [load_json(p) for p in paths]
    nb = body_split(edls)
    if nb == 0:
        die("these edits share no ending shots; they are not hooks of one ad")
    hooks_segs = [e["segments"][: len(e["segments"]) - nb] for e in edls]
    body_segs = edls[0]["segments"][len(edls[0]["segments"]) - nb:]
    offs = [body_offset(h, body_segs) for h in hooks_segs]   # where the body starts in each edit

    # whole-edit settings: shared when equal everywhere, else per hook
    gkeys = sorted({k for e in edls for k in e if k not in ("segments", "tracks") + TIMED})
    globals_, per_hook = {}, [{} for _ in edls]
    for k in gkeys:
        vals = [json.dumps(e.get(k), sort_keys=True) for e in edls]
        if len(set(vals)) == 1 and k in edls[0]:
            globals_[k] = edls[0][k]
        else:
            for i, e in enumerate(edls):
                if k in e:
                    per_hook[i][k] = e[k]

    tol = a.tolerance

    def same(x, y, dt):
        """Same item once y is moved by dt: equal content, times within `tol` seconds."""
        if {k: v for k, v in x.items() if k not in TIME_KEYS} != {k: v for k, v in y.items() if k not in TIME_KEYS}:
            return False
        return all(abs(float(x[k]) - (float(y[k]) + dt)) <= tol for k in TIME_KEYS if k in x and k in y) \
            and {k for k in TIME_KEYS if k in x} == {k for k in TIME_KEYS if k in y}

    def split_items(lists):
        """lists[i] = timed items of edit i. -> (body items in body time, [items each hook keeps])"""
        taken = [set() for _ in lists]
        body = []
        for j, it in enumerate(lists[0]):
            if item_start(it) < offs[0] - tol:
                continue
            match = [j]
            for i in range(1, len(lists)):
                k = next((k for k, y in enumerate(lists[i]) if k not in taken[i] and item_start(y) >= offs[i] - tol
                          and same(it, y, offs[0] - offs[i])), None)
                if k is None:
                    break
                match.append(k)
            if len(match) == len(lists):
                for i, k in enumerate(match):
                    taken[i].add(k)
                body.append(shift_item(it, -offs[0]))
        hooks = [[y for k, y in enumerate(L) if k not in taken[i]] for i, L in enumerate(lists)]
        return body, hooks

    body = {"segments": body_segs}
    hooks = {n: {"segments": h} for n, h in zip(names, hooks_segs)}
    for key in TIMED:
        if any(e.get(key) for e in edls):
            b, hs = split_items([e.get(key, []) for e in edls])
            if b:
                body[key] = b
            for n, h in zip(names, hs):
                if h:
                    hooks[n][key] = h
    tnames = []
    for e in edls:
        for tr in e.get("tracks", []):
            if tr.get("name") not in tnames:
                tnames.append(tr.get("name"))
    for tn in tnames:
        trs = [next((t for t in e.get("tracks", []) if t.get("name") == tn), None) for e in edls]
        props = [json.dumps({k: v for k, v in (t or {}).items() if k != "clips"}, sort_keys=True) for t in trs]
        if len(set(props)) != 1:
            die(f"track '{tn}' has different settings in different hooks; make them equal first")
        b, hs = split_items([(t or {}).get("clips", []) for t in trs])
        base = {k: v for k, v in (trs[0] or {}).items() if k != "clips"}
        if b:
            body.setdefault("tracks", []).append({**base, "clips": b})
        for n, h in zip(names, hs):
            if h:
                hooks[n].setdefault("tracks", []).append({**base, "clips": h})
    for n, g in zip(names, per_hook):
        if g:
            hooks[n]["globals"] = g
    ad = {"schema": 1, "name": a.name or paths[0].stem.split(".")[0].rsplit("_", 1)[0], "globals": globals_,
          "body": body, "hooks": hooks}
    save_json(a.out, ad)
    print(f"ad -> {a.out}: body {len(body_segs)} shots ({length(body_segs):.2f}s), "
          + ", ".join(f"{n} {len(h['segments'])} shots ({off:.2f}s)" for n, h, off in zip(names, hooks.values(), offs)))


def build(ad, hook):
    """The full EDL of one hook: globals (hook overrides win), hook items as is, body items shifted."""
    if hook not in ad["hooks"]:
        die(f"no hook '{hook}'; hooks: {', '.join(ad['hooks'])}")
    h, body = ad["hooks"][hook], ad["body"]
    off = body_offset(h.get("segments", []), body["segments"])
    edl = {**ad.get("globals", {}), **h.get("globals", {})}
    edl["segments"] = list(h.get("segments", [])) + list(body["segments"])
    for key in TIMED:
        items = list(h.get(key, [])) + [shift_item(it, off) for it in body.get(key, [])]
        if items:
            edl[key] = sorted(items, key=item_start)
    tracks = {}
    for src, dt in ((h.get("tracks", []), 0.0), (body.get("tracks", []), off)):
        for tr in src:
            t = tracks.setdefault(tr.get("name"), {**{k: v for k, v in tr.items() if k != "clips"}, "clips": []})
            t["clips"] += [shift_item(c, dt) for c in tr.get("clips", [])]
    if tracks:
        edl["tracks"] = [{**t, "clips": sorted(t["clips"], key=item_start)} for t in tracks.values()]
    return edl


def cmd_split(a):
    ad = load_json(a.ad)
    out = Path(a.out or Path(a.ad).parent / "ads")
    paths = []
    for hook in ad["hooks"]:
        p = out / f"{ad.get('name', 'ad')}_{hook.lower()}.edl.json"
        save_json(p, build(ad, hook))
        paths.append(p)
        print(f"  {hook}: {p}")
    return paths


def cmd_info(a):
    ad = load_json(a.ad)
    b = ad["body"]
    print(f"{ad.get('name', 'ad')}: body {len(b['segments'])} shots, {length(b['segments']):.2f}s; "
          f"shared settings: {', '.join(ad.get('globals', {})) or 'none'}")
    for n, h in ad["hooks"].items():
        own = [k for k in TIMED + ("tracks",) if h.get(k)]
        print(f"  {n}: {len(h['segments'])} shots, {length(h['segments']):.2f}s -> total "
              f"{length(h['segments']) + length(b['segments']):.2f}s"
              + (f"; own {', '.join(own)}" if own else "") + (f"; overrides {', '.join(h['globals'])}" if h.get("globals") else ""))


def cmd_render(a):
    ad = load_json(a.ad)
    a.out = a.split_dir
    paths = cmd_split(a)
    out = Path(a.render_out)
    out.mkdir(parents=True, exist_ok=True)
    vs = Path(__file__).resolve().parent.parent / "cli" / "vs"
    for hook, p in zip(ad["hooks"], paths):
        extra = [x.replace("{hook}", hook).replace("{HOOK}", hook.upper()).replace("{h}", hook.lower()) for x in a.rest]
        dest = out / f"{ad.get('name', 'ad')}_{hook}.mp4"
        cmd = [str(vs), "render", str(p), "-o", str(dest), *extra]
        print("$ " + " ".join(shlex.quote(c) for c in cmd), flush=True)
        r = subprocess.run(cmd)
        if r.returncode != 0:
            die(f"render of {hook} failed")
    print(f"rendered {len(paths)} hook(s) into {out}")


def main():
    argv = sys.argv[1:]
    rest = []
    if "--" in argv:
        i = argv.index("--")
        argv, rest = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(prog="vs ad", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("from")
    p.add_argument("edls", nargs="+")
    p.add_argument("--names", help="comma list, one per EDL (default H1,H2,...)")
    p.add_argument("--name", help="ad name (default from the first file name)")
    p.add_argument("--tolerance", type=float, default=0.02,
                   help="body items may differ by this many seconds between hooks (default 0.02)")
    p.add_argument("-o", "--out", required=True)
    p = sub.add_parser("split")
    p.add_argument("ad")
    p.add_argument("-o", "--out", help="folder for the hook EDLs (default: ads/ next to the ad file)")
    p = sub.add_parser("info")
    p.add_argument("ad")
    p = sub.add_parser("render")
    p.add_argument("ad")
    p.add_argument("-o", "--render-out", required=True, help="folder for the hook videos")
    p.add_argument("--split-dir", help="folder for the hook EDLs (default: ads/ next to the ad file)")
    a = ap.parse_args(argv)
    a.rest = rest
    {"from": cmd_from, "split": cmd_split, "info": cmd_info, "render": cmd_render}[a.cmd](a)


if __name__ == "__main__":
    main()
