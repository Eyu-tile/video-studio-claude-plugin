#!/usr/bin/env python3
"""Searchable index of every clip and image a project (and optionally a brand library) can use.

The index knows what each file is from what can be measured (length, size, folder, file name,
the title and search query it was downloaded with) and from what the agent writes after looking
at the clip's frame sheet (a one-line description and tags). `vs broll suggest` uses it to pick
b-roll that matches the words being said, and `vs qa visual` uses it to flag b-roll that does not.

  vs library index --project P [--brand B] [--roots raw,assets]   scan, probe, frame sheet per clip
  vs library todo --project P [-n 20]          clips without a description, with the sheet to look at
  vs library describe --project P <name|id> --desc "close-up of a bare foot on a tiled floor" --tags foot,bathroom
  vs library describe --project P --file notes.json   [{"name": "b03_bathroom", "desc": "...", "tags": [...]}, ...]
  vs library search --project P "doctor freezing a wart" [-n 10] [--json]
  vs library show --project P <name|id>

Index: <project>/work/library/index.json (brand files are included with --brand and keep a path
under the workspace, @ws/library/<B>/...). Re-indexing keeps every description and tag.
"""
import argparse
import hashlib
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, need, probe, run, save_json  # noqa: E402
import present  # noqa: E402  (workspace)

VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp"}
SKIP_PARTS = {"_frames", "review", "timeline", "delivery", "library", "qa_visual", ".vs-cache"}
STOP = set("""a an the and or but if of to in on at by for with from as is are was were be been being it its
this that these those i you he she we they me him her us them my your his our their so not no do does did
just very can could would should will shall may might must have has had there here what which who whom
when where why how all any each few more most other some such only own same than too s t don now then
up down out over under again once about into through during before after above below off yes oh um uh
like get got go going gonna one two also really thing things""".split())


# Words that mean the same thing on screen. A query word also matches the others in its group (weight 0.6).
RELATED = [
    "doctor physician clinic dermatologist nurse hospital gp", "freeze frozen frost cryo ice cold liquid-nitrogen",
    "kid child son daughter boy girl toddler", "mom mother mum parent dad father", "cry crying tears scream screaming upset",
    "pain painful hurt sting burn", "foot feet sole toe heel", "skin dermis epidermis layer", "root roots underground deep",
    "bottle product packaging jar", "oil serum drops liquid", "brush applicator", "night bedtime bed sleep pillow",
    "bathroom shower sink tile", "kitchen counter", "phone smartphone screen scroll", "money price cost dollar offer deal",
    "weed dandelion plant garden field grass", "pull pulling pluck yank snap", "acid salicylic", "shave shaving file filing razor",
    "happy smile smiling laugh relief", "school classroom teacher", "car driving drive", "office desk laptop computer",
    "run running jog exercise gym", "food eat eating meal", "dog puppy pet", "cat kitten", "baby infant newborn",
    "city street urban", "beach sea ocean water", "mountain hill hike", "sun sunny sunrise sunset", "rain rainy storm"]


def stem(w):
    w = w.lower()
    for suf in ("ings", "ing", "ied", "ies", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf in ("ied", "ies") else "")
    return w


def tokens(text):
    return [stem(t) for t in re.findall(r"[a-z0-9]+", str(text).lower().replace("_", " ")) if t not in STOP and len(t) > 1]


def _groups():
    g = {}
    for line in RELATED:
        ws = {stem(w) for w in line.replace("-", " ").split()}
        for w in ws:
            g.setdefault(w, set()).update(ws - {w})
    return g


GROUPS = _groups()


def index_path(proj):
    return proj / "work" / "library" / "index.json"


def project_dir(name):
    proj = present.workspace() / "projects" / name
    if not proj.is_dir():
        die(f"project {name} not found in {present.workspace() / 'projects'}")
    return proj


def ref_of(path, proj, ws):
    p = path.resolve()
    for base, pre in ((proj.resolve(), ""), (ws.resolve(), "@ws/")):
        try:
            return pre + p.relative_to(base).as_posix()
        except ValueError:
            pass
    return str(p)


def path_of(ref, proj, ws):
    if ref.startswith("@ws/"):
        return ws / ref[4:]
    p = Path(ref)
    return p if p.is_absolute() else proj / p


def load_index(proj):
    f = index_path(proj)
    return load_json(f) if f.exists() else {"schema": 1, "clips": []}


def credits_text(proj, ws):
    """file name -> 'title query provider' from assets/credits.json ledgers (downloads remember their search)."""
    out = {}
    for led in [proj / "assets" / "credits.json", *ws.glob("library/*/assets/credits.json")]:
        if led.exists():
            for a in load_json(led).get("assets", []):
                f = Path(str(a.get("file", ""))).name
                if f:
                    out[f] = " ".join(str(a.get(k, "")) for k in ("title", "query", "prompt", "provider", "source", "author"))
    return out


def sheet(src, dur, dest):
    """3 frames side by side (start, middle, end) at 160 px high, for the agent to look at."""
    if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in IMAGE:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", "scale=-2:160", "-frames:v", "1", str(dest)])
        return
    ts = [max(0.0, dur * f) for f in (0.1, 0.5, 0.9)]
    ins = sum((["-ss", f"{t:.2f}", "-i", str(src)] for t in ts), [])
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex",
         "".join(f"[{i}:v]scale=-2:160,setsar=1[v{i}];" for i in range(3)) + "[v0][v1][v2]hstack=3",
         "-frames:v", "1", str(dest)])


def scan(roots):
    seen = set()
    for r in roots:
        if not r.exists():
            continue
        for f in sorted(r.rglob("*")):
            if f.suffix.lower() not in VIDEO | IMAGE or not f.is_file() or f.name.startswith(("_", ".")):
                continue
            if SKIP_PARTS & set(f.parts):
                continue
            k = f.resolve()
            if k not in seen:
                seen.add(k)
                yield f


def cmd_index(a):
    need("ffmpeg")
    ws = present.workspace()
    proj = project_dir(a.project)
    roots = [proj / r for r in (a.roots.split(",") if a.roots else ["raw", "assets", "work/gfx"])]
    if a.brand:
        roots.append(ws / "library" / a.brand)
    old = {c["id"]: c for c in load_index(proj)["clips"]}
    cred = credits_text(proj, ws)
    clips, new = [], 0
    for f in scan(roots):
        ref = ref_of(f, proj, ws)
        cid = hashlib.sha1(ref.encode()).hexdigest()[:10]
        kind = "image" if f.suffix.lower() in IMAGE else "video"
        try:
            info = probe(str(f))
        except SystemExit:
            continue
        dur = 0.0 if kind == "image" else float(info.get("duration") or 0)
        sh = proj / "work" / "library" / "sheets" / f"{cid}.jpg"
        sheet(f, dur, sh)
        prev = old.get(cid, {})
        new += cid not in old
        clips.append({"id": cid, "name": f.stem, "ref": ref, "kind": kind, "folder": f.parent.name,
                      "dur": round(dur, 2), "w": info.get("width"), "h": info.get("height"),
                      "source": cred.get(f.name, ""), "sheet": ref_of(sh, proj, ws),
                      "desc": prev.get("desc", ""), "tags": prev.get("tags", [])})
    save_json(index_path(proj), {"schema": 1, "clips": clips})
    todo = sum(1 for c in clips if not c["desc"])
    print(f"library index -> {index_path(proj)}: {len(clips)} clips ({new} new); {todo} without a description")
    if todo:
        print(f"  next: vs library todo --project {a.project}  (look at each sheet, then vs library describe)")


def find_clip(clips, key):
    hits = [c for c in clips if c["id"] == key or c["name"] == key]
    if not hits:
        hits = [c for c in clips if key.lower() in c["name"].lower()]
    if len(hits) != 1:
        die(f"'{key}' matches {len(hits)} clips" + (": " + ", ".join(c["name"] for c in hits[:8]) if hits else ""))
    return hits[0]


def cmd_todo(a):
    proj = project_dir(a.project)
    todo = [c for c in load_index(proj)["clips"] if not c["desc"]][: a.n]
    if not todo:
        print("every clip has a description")
        return
    print(f"{len(todo)} clip(s) to describe. Look at each sheet (start | middle | end), then:\n"
          f"  vs library describe --project {a.project} <name> --desc \"what is on screen\" --tags a,b,c")
    for c in todo:
        print(f"  {c['name']:<28} {c['kind']:<5} {c['dur']:>6.1f}s  sheet: {path_of(c['sheet'], proj, present.workspace())}")


def read_rows(path):
    text = Path(path).read_text()
    try:
        data = __import__("json").loads(text)
        return data if isinstance(data, list) else data.get("clips") or data.get("items") or []
    except ValueError:
        return [__import__("json").loads(ln) for ln in text.splitlines() if ln.strip()]


def cmd_describe(a):
    proj = project_dir(a.project)
    idx = load_index(proj)
    rows = read_rows(a.file) if a.file else [{"name": a.clip, "desc": a.desc, "tags": a.tags}]
    done = skipped = 0
    for r in rows:
        keys = [k for k in (r.get("id"), r.get("name"), r.get("file") and Path(r["file"]).stem) if k]
        if not keys:
            die("each row needs a name, id or file")
        if a.file:  # batch import: rows for clips this project does not have are skipped, not fatal
            hits = next((h for k in keys for h in [[c for c in idx["clips"] if k in (c["id"], c["name"])]] if len(h) == 1), None)
            if not hits:
                skipped += 1
                continue
            c = hits[0]
        else:
            c = find_clip(idx["clips"], keys[0])
        desc = next((r[k] for k in ("desc", "description", "caption", "prompt", "notes") if r.get(k)), None)
        if desc is not None and not (a.keep and c.get("desc")):
            c["desc"] = " ".join(str(desc).split())[:400]
        done += 1
        tags = r.get("tags")
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",")]
        if tags:
            c["tags"] = sorted({t.strip().lower() for t in tags if t.strip()})
        if not a.file:
            print(f"  {c['name']}: {c['desc']} [{', '.join(c['tags'])}]")
    save_json(index_path(proj), idx)
    if a.file:
        print(f"described {done} clip(s); {skipped} row(s) matched no clip in this project")


# ---------------- ranking (BM25 over description, tags, name, folder, download title/query)
NAME_NOISE = {"v1", "v2", "v3", "v4", "v5", "final", "last", "new", "old", "copy", "edit", "take", "clip", "shot",
              "img", "image", "video", "mov", "mp4", "draft", "test", "temp", "card", "raw", "export"}


def name_tokens(text):
    return [t for t in tokens(text) if t not in NAME_NOISE and not t.isdigit()]


def doc_tokens(c):
    t = tokens(c.get("desc", "")) * 2 + [t for tag in c.get("tags", []) for t in tokens(tag)] * 3
    return t + name_tokens(c["name"]) + name_tokens(c.get("folder", "")) + tokens(c.get("source", ""))


class Ranker:
    def __init__(self, clips, k1=1.4, b=0.6):
        self.clips = clips
        self.docs = [Counter(doc_tokens(c)) for c in clips]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = (sum(self.lens) / len(self.lens)) if self.lens else 1
        df = Counter(t for d in self.docs for t in d)
        n = len(clips)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.k1, self.b = k1, b

    def tf(self, d, t):
        """(weight, matched doc token): exact, else a related word, else a shared 4+ letter prefix."""
        if d.get(t):
            return d[t], t, 1.0
        for r in GROUPS.get(t, ()):
            if d.get(r):
                return d[r], r, 0.6
        if len(t) >= 4:
            for k, f in d.items():
                if len(k) >= 4 and (k.startswith(t) or t.startswith(k)):
                    return f, k, 0.5
        return 0, None, 0.0

    def score(self, query_tokens):
        q = Counter(query_tokens)
        out = []
        for c, d, ln in zip(self.clips, self.docs, self.lens):
            s, hit = 0.0, []
            for t, qn in q.items():
                f, k, w = self.tf(d, t)
                if f:
                    idf = self.idf.get(k, 0.0)
                    s += w * idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg)) * (1 + 0.2 * (qn - 1))
                    hit.append(t if k == t else f"{t}~{k}")
            if not (c.get("desc") or c.get("tags")):
                s *= 0.6  # only a file name to go on
            out.append((s, c, hit))
        return sorted(out, key=lambda x: -x[0])


def cmd_search(a):
    proj = project_dir(a.project)
    clips = load_index(proj)["clips"]
    if not clips:
        die(f"empty index: vs library index --project {a.project}")
    res = [r for r in Ranker(clips).score(tokens(a.query)) if r[0] > 0][: a.n]
    if a.json:
        print(__import__("json").dumps([{"score": round(s, 3), "matched": h, **c} for s, c, h in res], indent=1))
        return
    if not res:
        print("no match; describe more clips (vs library todo) or try other words")
    for s, c, h in res:
        print(f"  {s:5.2f}  {c['name']:<28} {c['dur']:>5.1f}s  [{', '.join(h)}]  {c['desc'][:70]}")


def cmd_show(a):
    proj = project_dir(a.project)
    c = find_clip(load_index(proj)["clips"], a.clip)
    for k in ("name", "id", "ref", "kind", "dur", "w", "h", "folder", "source", "desc", "tags", "sheet"):
        print(f"  {k:<7} {c.get(k)}")


def main():
    ap = argparse.ArgumentParser(prog="vs library", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("index")
    p.add_argument("--project", required=True)
    p.add_argument("--brand", help="also index <workspace>/library/<brand>/")
    p.add_argument("--roots", help="comma list of project folders (default raw,assets,work/gfx)")
    p = sub.add_parser("todo")
    p.add_argument("--project", required=True)
    p.add_argument("-n", type=int, default=20)
    p = sub.add_parser("describe")
    p.add_argument("clip", nargs="?")
    p.add_argument("--project", required=True)
    p.add_argument("--desc")
    p.add_argument("--tags")
    p.add_argument("--file", help="JSON list or JSONL of {name|id|file, desc|description|caption|prompt|notes, tags}")
    p.add_argument("--keep", action="store_true", help="with --file: never overwrite a description already written")
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--project", required=True)
    p.add_argument("-n", type=int, default=10)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("show")
    p.add_argument("clip")
    p.add_argument("--project", required=True)
    a = ap.parse_args()
    if a.cmd == "describe" and not a.file and not (a.clip and (a.desc or a.tags)):
        die("vs library describe <name> --desc ... [--tags ...], or --file notes.json")
    {"index": cmd_index, "todo": cmd_todo, "describe": cmd_describe, "search": cmd_search, "show": cmd_show}[a.cmd](a)


if __name__ == "__main__":
    main()
