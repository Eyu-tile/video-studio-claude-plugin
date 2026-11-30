#!/usr/bin/env python3
"""The brand's clip map: every Hyperscale generation (and saved Library item) as a searchable resource for clip
picking. Lives in library/<Brand>/clips/ (committed): index.json, thumbs/, sheets/, CLIPS.md.

  vs hyperscale clips import <page.json>... --brand B     list_generations / search_library results, saved as JSON
  vs hyperscale clips thumbs --brand B                     one frame per clip (+ duration, size) into thumbs/
  vs hyperscale clips note --brand B <id>... [--char NAME] [--rate 1-5] [--use hook,broll] [--text ...] [--bad]
  vs hyperscale clips find --brand B [words...] [--tag key=value] [--char NAME] [--kind video] [--min-dur 3]
  vs hyperscale clips sheet --brand B [same filters] -o sheet.png        contact sheet of the matches
  vs hyperscale clips md --brand B                         rewrite CLIPS.md (overview, characters, sheets)
  vs hyperscale clips url --brand B <id>                   the downloadable url

Generation urls carry the account's folder (an email); the index stores "{owner}" instead and keeps the real value
in clips/.owner, which git ignores. Without it, `check_generation <id>` gives the url.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lessons import brand_dir  # noqa: E402
from vs_common import die, load_json, save_json  # noqa: E402

OWNER_RE = re.compile(r"(/generations/)([^/]+)(/)")

# tag -> {value: regex on the lower-cased prompt/title}
RULES = {
    "subject": {"woman": r"\bwoman\b|\bher\b|\bshe\b", "man": r"\bman\b|\bhis\b|\bhe\b", "hands": r"\bhands? only\b|no face",
                "product": r"product photo|packshot|product shot", "animation": r"animation|3d |cross-section|animated"},
    "hair": {"silver/gray": r"silver|grey hair|gray hair|white-silver|silver-gray|grey-silver", "blonde": r"blonde",
             "brunette": r"brunette|brown hair|dark hair|light-brown hair", "red": r"\bred hair|auburn|redhead",
             "towel turban": r"turban", "bonnet": r"bonnet"},
    "place": {"bathroom": r"bathroom|vanity|mirror", "bedroom": r"bedroom|in bed|pillow|nightstand|bedside",
              "kitchen": r"kitchen", "living room": r"living room|sofa|couch", "car": r"\bcar\b|driver's seat",
              "outdoors": r"garden|backyard|porch|outdoor|street|park|walking", "studio": r"plain (light )?gr[ae]y "
              r"(background|seamless|wall)|studio|seamless"},
    "light": {"night": r"\bnight\b|lamp|warm bulb|one warm", "sunlight": r"sunlight|direct sun|golden hour|harsh sun",
              "daylight": r"daylight|window light|morning light|morning"},
    "camera": {"selfie": r"selfie|front camera|front-camera|arm's length", "propped": r"propped|tripod|static|stands still",
               "close-up": r"close-up|close up|closer|extreme"},
    "product": {"roll-on": r"roll-on|roller|rose quartz|h&s|haven & spool", "belly pack": r"belly pack|castor oil pack",
                "refill bottle": r"100 ?ml|refill"},
    "action": {"rolling": r"\brolls?\b|rolling", "massaging oil": r"massag|smooth(s|ing) .* oil|applying|applies",
               "holding product": r"holds? (up )?the (bottle|roll-on)|label (toward|facing|to) the (camera|lens)",
               "cap/open": r"\bcap\b", "talking": r"\btalk|speak|mid-sentence", "laughing": r"laugh",
               "reaction": r"surprise|disbelie|hand over (her )?mouth|can't believe", "walking": r"walk",
               "lamp off": r"lamp (off|switch)|switches off", "pointing": r"point"},
    "topic": {"skin tag": r"skin tag", "neck": r"\bneck\b", "wrinkles": r"wrinkle|lines|crow's feet|anti-aging",
              "glow/oil": r"gloss|glow|oily|oiled|sheen|dewy", "before": r"\bbefore\b|skin is much worse|dull",
              "eyes": r"under-eye|under her eye|eyes?\b", "forehead": r"forehead|between (her )?brows",
              "bloating/belly": r"bloat|belly|stomach", "character sheet": r"character (reference )?sheet|three-panel|3x3 grid",
              "necklace": r"necklace|pendant"},
}


def clips_dir(brand):
    return brand_dir(brand) / "clips"


def load(brand):
    f = clips_dir(brand) / "index.json"
    return load_json(f) if f.exists() else {"brand": brand, "clips": {}}


def save(brand, idx):
    d = clips_dir(brand)
    d.mkdir(parents=True, exist_ok=True)
    gi = d / ".gitignore"
    if not gi.exists():
        gi.write_text(".owner\n")
    idx["updated"] = time.strftime("%Y-%m-%d %H:%M")
    save_json(d / "index.json", idx)


def owner(brand):
    o = os.environ.get("VS_HS_OWNER")
    f = clips_dir(brand) / ".owner"
    return o or (f.read_text().strip() if f.exists() else None)


def resolve(brand, url):
    if "{owner}" not in (url or ""):
        return url
    o = owner(brand)
    return url.replace("{owner}", o) if o else None


def auto_tags(text):
    low = (text or "").lower()
    out = {}
    for tag, vals in RULES.items():
        hits = [v for v, rx in vals.items() if re.search(rx, low)]
        if hits:
            out[tag] = hits
    m = re.search(r"\b(\d{2})-year-old", low) or re.search(r"\bin (her|his) (late |early |mid-)?(\d)0s", low)
    if m:
        age = int(m.group(1)) if m.lastindex == 1 else int(m.group(3)) * 10 + 5
        out["age"] = ["55+" if age >= 55 else "45-54" if age >= 45 else "35-44" if age >= 35 else "under 35"]
    return out


def summary(text, n=150):
    t = re.sub(r"\s+", " ", text or "").strip()
    t = re.sub(r"^(vertical|square|real|photorealistic)[^.]*?\b(9:16|1:1|16:9)[^.]*\.\s*", "", t, flags=re.I)
    return t[:n] + ("..." if len(t) > n else "")


def cmd_import(a):
    idx = load(a.brand)
    clips = idx["clips"]
    new = upd = 0
    for f in a.pages:
        doc = load_json(f)
        items = doc.get("items", doc if isinstance(doc, list) else [])
        for it in items:
            src = "library" if "saved_at" in it else "generation"
            if src == "generation" and it.get("status") not in ("done", None):
                continue
            url = it.get("url") or ""
            m = OWNER_RE.search(url)
            if m:
                ofile = clips_dir(a.brand) / ".owner"
                if not ofile.exists():
                    ofile.parent.mkdir(parents=True, exist_ok=True)
                    ofile.write_text(m.group(2))
                url = OWNER_RE.sub(r"\1{owner}\3", url)
            key = it["id"]
            text = it.get("prompt") or it.get("title") or ""
            rec = clips.get(key, {})
            rec.update({
                "id": key, "source": src, "kind": it.get("output") or it.get("kind"), "model": it.get("model"),
                "created": (it.get("created_at") or it.get("saved_at") or "")[:16], "usd": it.get("usd"),
                "url": url, "summary": summary(it.get("title") or text), "prompt": text,
                "tags": {**auto_tags(text), **({k: [v] for k, v in (it.get("tags") or {}).items()})},
            })
            for k in ("product", "angle", "folder", "made_by", "generation_id", "title"):
                if it.get(k):
                    rec[k] = it[k]
            if "@" in rec.get("made_by", ""):  # an email: keep it out of the committed index
                rec["made_by"] = "me" if src == "generation" else rec["made_by"].split("@")[0]
            if it.get("prompt_note"):
                rec["prompt_note"] = it["prompt_note"]
            if src == "library" and it.get("generation_id") in clips:
                clips[it["generation_id"]]["in_library"] = key
            new += key not in clips
            upd += key in clips
            clips[key] = rec
    save(a.brand, idx)
    print(f"{new} new, {upd} updated -> {clips_dir(a.brand) / 'index.json'} ({len(clips)} clips)")


def _probe(url):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", url], capture_output=True, text=True,
                       timeout=60)
    j = json.loads(p.stdout or "{}")
    s = (j.get("streams") or [{}])[0]
    return float((j.get("format") or {}).get("duration") or 0), s.get("width"), s.get("height")


def _thumb(brand, rec, force):
    out = clips_dir(brand) / "thumbs" / f"{rec['id'][:8]}.jpg"
    if out.exists() and not force and rec.get("thumb"):
        return rec, None
    url = resolve(brand, rec["url"])
    if not url:
        return rec, "no owner: vs hyperscale clips owner (or VS_HS_OWNER)"
    try:
        if rec.get("kind") == "audio":
            p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", url],
                               capture_output=True, text=True, timeout=60)
            rec.update({"duration": round(float(p.stdout.strip() or 0), 2), "thumb": None})
            return rec, None
        dur, w, h = _probe(url)
        ss = ["-ss", f"{max(dur * 0.4, 0):.2f}"] if rec.get("kind") == "video" and dur else []
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", *ss, "-i", url, "-frames:v", "1", "-vf", "scale=240:-2",
                            "-q:v", "4", str(out)], capture_output=True, text=True, timeout=120)
        if (r.returncode or not out.exists()) and ss:  # a server without range requests: decode from the start
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", url, *ss, "-frames:v", "1", "-vf",
                                "scale=240:-2", "-q:v", "4", str(out)], capture_output=True, text=True, timeout=180)
        if r.returncode or not out.exists():
            return rec, (r.stderr or "no frame").strip()[-200:]
        rec.update({"thumb": f"thumbs/{out.name}", "width": w, "height": h})
        if rec.get("kind") == "video":
            rec["duration"] = round(dur, 2)
        return rec, None
    except Exception as e:  # noqa: BLE001 - report per clip, keep going
        return rec, str(e)[-200:]


def cmd_thumbs(a):
    idx = load(a.brand)
    (clips_dir(a.brand) / "thumbs").mkdir(parents=True, exist_ok=True)
    todo = [r for r in idx["clips"].values() if a.force or ("thumb" not in r or (r["thumb"] is None and r.get("kind") != "audio"))]
    bad = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for rec, err in ex.map(lambda r: _thumb(a.brand, r, a.force), todo):
            idx["clips"][rec["id"]] = rec
            if err:
                bad.append(f"{rec['id'][:8]}: {err}")
    save(a.brand, idx)
    print(f"thumbs: {len(todo) - len(bad)} made, {len(bad)} failed")
    for b in bad[:10]:
        print("  ", b)


def _match(rec, a):
    if a.kind and rec.get("kind") != a.kind:
        return None
    if getattr(a, "min_dur", None) and (rec.get("duration") or 0) < a.min_dur:
        return None
    if a.char and (rec.get("char") or "").lower() != a.char.lower():
        return None
    if not getattr(a, "all", False) and rec.get("bad"):
        return None
    tags = rec.get("tags", {})
    for t in a.tag or []:
        k, _, v = t.partition("=")
        if not any(v.lower() == x.lower() for x in tags.get(k, [])):
            return None
    hay = " ".join([rec.get("summary", ""), rec.get("prompt", ""), rec.get("note", ""), rec.get("char", "") or "",
                    " ".join(x for vs in tags.values() for x in vs), " ".join(rec.get("use", []))]).lower()
    score = sum(hay.count(w.lower()) for w in a.words) if a.words else 1
    if a.words and not all(w.lower() in hay for w in a.words):
        return None
    return score


def filtered(idx, a):
    res = []
    for rec in idx["clips"].values():
        s = _match(rec, a)
        if s is not None:
            res.append((rec.get("rate", 0), s, rec.get("created", ""), rec))
    res.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return [r[3] for r in res]


def brief_tags(r):
    t = r.get("tags", {})
    keep = [v for k in ("place", "light", "camera", "action", "topic", "product") for v in t.get(k, [])[:2]]
    return ", ".join(keep[:7]) or r["summary"][:60]


def cmd_find(a):
    idx = load(a.brand)
    res = filtered(idx, a)
    if a.json:
        print(json.dumps([{**r, "url": resolve(a.brand, r["url"])} for r in res[:a.limit]], indent=1))
        return
    for r in res[:a.limit]:
        dur = f"{r['duration']:.0f}s" if r.get("duration") else r.get("kind", "")
        star = "*" * int(r.get("rate", 0))
        print(f"{r['id'][:8]} {dur:>5} {r.get('created', '')[:10]} {star:<5} {(r.get('char') or '-')[:34]:<34} "
              f"{brief_tags(r)}" + (f"  | {r['note']}" if r.get("note") else ""))
    print(f"{len(res)} match(es){'; showing ' + str(a.limit) if len(res) > a.limit else ''}. "
          f"Full: vs hyperscale clips url --brand {a.brand} <id>")


def cmd_sheet(a):
    from PIL import Image, ImageDraw, ImageFont
    idx = load(a.brand)
    res = [r for r in filtered(idx, a) if r.get("thumb")][:a.limit]
    if not res:
        die("no matches with thumbnails (vs hyperscale clips thumbs)")
    res.sort(key=lambda r: (r.get("char") or "~", r.get("created", "")))
    d = clips_dir(a.brand)
    W, H, C = 180, 320, a.cols
    rows = (len(res) + C - 1) // C
    s = Image.new("RGB", (C * (W + 4), rows * (H + 4)), "white")
    try:
        f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 13)
    except OSError:
        f = ImageFont.load_default()
    for i, r in enumerate(res):
        im = Image.open(d / r["thumb"]).convert("RGB")
        im = im.resize((W, max(1, int(im.height * W / im.width))))
        c = Image.new("RGB", (W, H), "black")
        c.paste(im, (0, max(0, (H - im.height) // 2)) if im.height < H else (0, 0))
        dr = ImageDraw.Draw(c)
        dur = f"{r['duration']:.0f}s" if r.get("duration") else "img"
        dr.rectangle((0, 0, W, 34), fill="black")
        dr.text((3, 2), f"{r['id'][:8]} {dur} {'*' * int(r.get('rate', 0))}", font=f, fill="yellow")
        dr.text((3, 18), (r.get("char") or r["summary"])[:26], font=f, fill="white")
        s.paste(c, ((i % C) * (W + 4), (i // C) * (H + 4)))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    s.save(out, quality=85)
    print(f"{out}: {len(res)} clips")


def cmd_note(a):
    idx = load(a.brand)
    for pref in a.ids:
        hits = [k for k in idx["clips"] if k.startswith(pref)]
        if len(hits) != 1:
            die(f"{pref}: {len(hits)} matches")
        r = idx["clips"][hits[0]]
        if a.char is not None:
            r["char"] = a.char
        if a.rate is not None:
            r["rate"] = a.rate
        if a.use:
            r["use"] = sorted(set(r.get("use", [])) | {u.strip() for u in a.use.split(",") if u.strip()})
        if a.text:
            r["note"] = a.text
        if a.bad:
            r["bad"] = True
        if a.brief:
            r["briefs"] = sorted(set(r.get("briefs", [])) | {a.brief})
    save(a.brand, idx)
    print(f"noted {len(a.ids)} clip(s)")


def cmd_url(a):
    idx = load(a.brand)
    hits = [r for k, r in idx["clips"].items() if k.startswith(a.id)]
    if len(hits) != 1:
        die(f"{a.id}: {len(hits)} matches")
    u = resolve(a.brand, hits[0]["url"])
    print(u or f"no owner set: use check_generation {hits[0]['id']} for the url, or vs hyperscale clips owner <folder>")


def cmd_owner(a):
    d = clips_dir(a.brand)
    d.mkdir(parents=True, exist_ok=True)
    (d / ".owner").write_text(a.value.strip())
    print("saved (git-ignored)")


def cmd_md(a):
    idx = load(a.brand)
    clips = list(idx["clips"].values())
    d = clips_dir(a.brand)
    chars = {}
    for r in clips:
        chars.setdefault(r.get("char") or "(not yet named)", []).append(r)
    lines = [f"# {a.brand} clip map", "",
             f"{len(clips)} clips ({sum(r.get('kind') == 'video' for r in clips)} videos, "
             f"{sum(r.get('kind') == 'image' for r in clips)} images) from Hyperscale"
             f" ({', '.join(sorted({r['source'] for r in clips}))}). Updated {idx.get('updated', '')}.", "",
             "Use it before generating anything: a clip that already exists costs nothing.", "",
             "```bash", f"vs hyperscale clips find --brand {a.brand} rolling neck --tag place=bathroom --kind video",
             f"vs hyperscale clips find --brand {a.brand} --char \"<name>\" --min-dur 4",
             f"vs hyperscale clips sheet --brand {a.brand} glow --kind video -o /tmp/glow.png",
             f"vs hyperscale clips url --brand {a.brand} <id>    # then vs add <url> --project P --as broll",
             f"vs hyperscale clips note --brand {a.brand} <id> --rate 4 --use hook --text \"best reaction\"",
             "```", "", "## Characters", "", "| character | clips | videos | sheet |", "|---|---|---|---|"]
    for name, rs in sorted(chars.items(), key=lambda kv: (kv[0].startswith("("), -len(kv[1]))):
        sl = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"
        has = (d / "sheets" / f"char-{sl}.jpg").exists()
        lines.append(f"| {name} | {len(rs)} | {sum(r.get('kind') == 'video' for r in rs)} | "
                     f"{'[sheet](sheets/char-' + sl + '.jpg)' if has else ''} |")
        note = next((r.get("char_note") for r in rs if r.get("char_note")), None)
        if note:
            lines[-1] += f" {note}"
    lines += ["", "## Tags (auto from the prompts; Library tags kept)", ""]
    for tag in list(RULES) + ["age"]:
        cnt = {}
        for r in clips:
            for v in r.get("tags", {}).get(tag, []):
                cnt[v] = cnt.get(v, 0) + 1
        if cnt:
            lines.append(f"- **{tag}**: " + ", ".join(f"{k} {n}" for k, n in sorted(cnt.items(), key=lambda x: -x[1])))
    rated = sorted([r for r in clips if r.get("rate")], key=lambda r: -r["rate"])
    if rated:
        lines += ["", "## Best picks (rated)", "", "| id | stars | character | use | note |", "|---|---|---|---|---|"]
        for r in rated[:40]:
            lines.append(f"| {r['id'][:8]} | {'*' * r['rate']} | {r.get('char') or ''} | {', '.join(r.get('use', []))} "
                         f"| {r.get('note') or r['summary'][:80]} |")
    (d / "CLIPS.md").write_text("\n".join(lines) + "\n")
    print(f"{d / 'CLIPS.md'}")


def add_filters(p):
    p.add_argument("words", nargs="*")
    p.add_argument("--tag", action="append", help="key=value, e.g. place=bathroom (repeatable)")
    p.add_argument("--char")
    p.add_argument("--kind", choices=["video", "image"])
    p.add_argument("--min-dur", type=float)
    p.add_argument("--all", action="store_true", help="include clips marked --bad")
    p.add_argument("--limit", type=int, default=40)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vs hyperscale clips", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("import")
    s.add_argument("pages", nargs="+")
    s = sub.add_parser("thumbs")
    s.add_argument("--jobs", type=int, default=8)
    s.add_argument("--force", action="store_true")
    s = sub.add_parser("find")
    add_filters(s)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("sheet")
    add_filters(s)
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--cols", type=int, default=10)
    s = sub.add_parser("note")
    s.add_argument("ids", nargs="+")
    s.add_argument("--char")
    s.add_argument("--rate", type=int, choices=range(0, 6))
    s.add_argument("--use", help="comma list: hook, broll, reaction, product, before, after...")
    s.add_argument("--text")
    s.add_argument("--bad", action="store_true", help="hide from searches (wrong product, broken face...)")
    s.add_argument("--brief", help="brief number it was made for or used in")
    sub.add_parser("md")
    s = sub.add_parser("url")
    s.add_argument("id")
    s = sub.add_parser("owner")
    s.add_argument("value")
    for p in sub.choices.values():
        p.add_argument("--brand", required=True)
    a = ap.parse_args(argv)
    {"import": cmd_import, "thumbs": cmd_thumbs, "find": cmd_find, "sheet": cmd_sheet, "note": cmd_note, "md": cmd_md,
     "url": cmd_url, "owner": cmd_owner}[a.cmd](a)


if __name__ == "__main__":
    main()
