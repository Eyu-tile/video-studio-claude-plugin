#!/usr/bin/env python3
"""Timeline page: the finished edit laid out like an NLE (program monitor, tracks, project bin), published beside the
review page, so the person can drag a bad shot out, drop a clip from the bin in its place, move a start point, or pin a
note on a shot. Their changes come back as a list Claude applies to the EDL; `vs render` (2.17 --since auto) then
re-encodes only the shots that changed.

  vs timeline make --hook H1 work/h1.edl.json out/ad_H1.mp4 [work/tx_h1.json] --hook H2 ... --hook H3 ...
        --project P --version v6 --title "Set 1"        (one page per AD: a tab per hook; the shared body once)
  vs timeline make <edl.json> --video out/final.mp4 --project P [--transcript tx.json]     (an ad with no hooks)
        [--bin raw,assets/graphics,...] [--max-bin 160]
        -> out/timeline/<version>/: index.html, video_<hook>.mp4, poster_<hook>.jpg, shots.jpg, bin.jpg, local.html,
           publish.json (what Claude passes to the Artifact tool; changes are stored in the page's database)
  vs timeline apply out/timeline/<version> <changes.json> --project P --suffix v7     -> <edl>_v7.edl.json per hook
  vs timeline apply <edl.json> <changes.json> -o <new_edl.json> --project P           (single edit)
        changes = the page's "changes" collection (ArtifactData list) or its Export JSON. A change on a body shot
        goes into every hook; a change on a hook shot only into that hook. Replaces a shot keeping its
        on-screen length (slows at most to 0.75x, else trims), removes a shot (b-roll under the voice is
        covered by its neighbours and never rippled, so the voice stays in sync; a talking shot ripples and later
        texts/overlays/tracks move up), moves an in-point, lists the notes.
  vs timeline preview out/timeline/<v> <changes.json> --project P [--hook H2]   quick low-res render of the changes
  vs timeline link <timeline dir> <url>      remember the published link

  Page actions: replace (bin clip onto a shot), swap (shot onto shot; each keeps its length), remove, move
  in-point, note, text (edit on-screen text, this hook or all), music (bin audio onto the music track).
"""
import argparse
import hashlib
import html
import json
import math
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, need, probe, run, save_json  # noqa: E402
import present  # noqa: E402  (proxy encoder, workspace, slug)

TEMPLATE = Path(__file__).parent / "templates" / "timeline.html"
CAPABILITIES = {"db": {}, "user": {"scopes": ["profile"]}, "downloads": True}
MEDIA = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
TH = 128          # thumbnail height in the sprites (px)
FRAMES = 3       # frames per clip (start, middle, end) for hover scrubbing


def load_edl(path):
    """An EDL with every segment's src and start spelled out (stills and shots from the main source omit them)."""
    edl = load_json(path)
    for seg in edl.get("segments", []):
        if not seg.get("src") and edl.get("source"):
            seg["src"] = edl["source"]
        seg.setdefault("start", 0)
    return edl


def src_of(ref, proj):
    """A media path from an EDL: relative paths are relative to where the edit is rendered (the project folder),
    so `vs timeline` works from the brand or workspace folder too."""
    p = Path(ref)
    return proj / p if not p.is_absolute() and not p.exists() and (proj / p).exists() else p


def seg_len(s):
    return (float(s["end"]) - float(s["start"])) / float(s.get("speed") or 1)


def kind_of(s, path):
    if path.suffix.lower() in IMAGES:
        return "image"
    if "gfx" in path.parts or "card" in (s.get("note") or ""):
        return "card"
    return "broll" if s.get("mute") else "talk"


def rel(path, proj, ws):
    p = Path(path).resolve()
    for base, pre in ((proj.resolve(), ""), (ws.resolve(), "@ws/")):
        try:
            return pre + str(p.relative_to(base))
        except ValueError:
            pass
    return str(p)


def resolve(ref, proj, ws):
    return (ws / ref[4:]) if ref.startswith("@ws/") else (proj / ref if not os.path.isabs(ref) else Path(ref))


def frames_of(path, t0, t1, out_png_prefix, tw):
    """FRAMES stills between t0 and t1 (images: the image) as png files, scaled to TH high and tw wide (cover)."""
    files = []
    vf = f"scale={tw}:{TH}:force_original_aspect_ratio=increase,crop={tw}:{TH},format=rgb24"
    for k in range(FRAMES):
        f = Path(f"{out_png_prefix}_{k}.png")
        if path.suffix.lower() in IMAGES:
            cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(path), "-vf", vf, "-frames:v", "1", str(f)]
        else:
            t = t0 + (t1 - t0) * (0.1 + 0.8 * k / max(1, FRAMES - 1))
            cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", str(path), "-vf", vf, "-frames:v", "1", str(f)]
        subprocess.run(cmd, capture_output=True)
        if not f.exists():  # black placeholder
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x222222:s={tw}x{TH}", "-frames:v", "1", "-pix_fmt", "rgb24", str(f)], capture_output=True)
        files.append(f)
    return files


def sprite(pngs, dest, tw, cols=12):
    """All frames in one jpg, FRAMES per item in reading order; returns sprite geometry."""
    n = len(pngs)
    cols = min(cols * FRAMES, n)
    rows = math.ceil(n / cols)
    lst = dest.with_suffix(".txt")
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in pngs))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
         f"tile={cols}x{rows}:padding=0", "-frames:v", "1", "-q:v", "5", str(dest)])
    lst.unlink()
    return {"src": dest.name, "w": tw, "h": TH, "cols": cols, "frames": FRAMES}


def words_between(words, a, b):
    key = next((k for k in ("w", "word", "text") if words and k in words[0]), "w")
    return " ".join(w[key].strip() for w in words if a <= (w["s"] + w["e"]) / 2 < b).strip()


def parse_variants(a):
    """--hook NAME EDL VIDEO [TRANSCRIPT] (repeatable), or the single positional EDL + --video."""
    vs = []
    for h in a.hook or []:
        if len(h) not in (3, 4):
            die("--hook takes NAME EDL VIDEO [TRANSCRIPT]")
        vs.append({"name": h[0], "edl": Path(h[1]), "video": Path(h[2]), "tx": Path(h[3]) if len(h) == 4 else None})
    if a.edl:
        if not a.video:
            die("--video is required with a single EDL")
        vs.insert(0, {"name": a.name or "Edit", "edl": Path(a.edl), "video": Path(a.video),
                      "tx": Path(a.transcript) if a.transcript else None})
    if not vs:
        die("give an EDL + --video, or one --hook NAME EDL VIDEO [TX] per hook")
    for v in vs:
        for p in (v["edl"], v["video"]):
            if not p.exists():
                die(f"not found: {p}")
    return vs


def shot_key(s, proj):
    return (str(src_of(s["src"], proj).resolve()), round(float(s["start"]), 2), round(float(s["end"]), 2), s.get("speed"))


def build_tracks(edl, dur, proj):
    tracks = []
    ov = [{"t": round(float(o["start"]), 3), "d": round(float(o["end"]) - float(o["start"]), 3), "name": Path(o["file"]).stem}
          for o in edl.get("overlays", [])]
    tx = [{"t": round(float(x["start"]), 3), "d": round(float(x["end"]) - float(x["start"]), 3), "name": x["text"].replace("\n", " "),
           "text": x["text"], "idx": i} for i, x in enumerate(edl.get("texts", []))]
    if ov: tracks.append({"id": "V2", "label": "Overlays", "kind": "overlay", "items": ov})
    if tx: tracks.append({"id": "T1", "label": "Text", "kind": "text", "items": tx})
    for tr in edl.get("tracks", []):
        items = []
        for c in tr.get("clips", []):
            d = c.get("dur")
            if d is None:
                try:
                    d = float(probe(str(src_of(c["file"], proj)))["duration"] or 0) - float(c.get("in", 0))
                except Exception:
                    d = 1.0
            items.append({"t": round(float(c["at"]), 3), "d": round(float(d), 3), "name": Path(c["file"]).stem})
        if items:
            tracks.append({"id": "A" + str(len([x for x in tracks if x["id"].startswith("A")]) + 1),
                           "label": tr.get("name", "audio").title(), "kind": "audio", "items": items})
    if edl.get("music"):
        tracks.append({"id": "M1", "label": "Music", "kind": "music",
                       "items": [{"t": 0, "d": round(dur, 3), "name": Path(edl["music"]["file"]).stem}]})  # start = offset into the song
    return tracks


def cmd_make(a):
    need("ffmpeg")
    ws = present.workspace()
    proj = ws / "projects" / a.project
    if not proj.exists():
        die(f"project {a.project} not found")
    variants = parse_variants(a)
    try:  # the page always shows this frame (default 9:16)
        vw, vh = (int(x) for x in a.aspect.split(":"))
        assert vw > 0 and vh > 0
    except (ValueError, AssertionError):
        die(f"--aspect must look like 9:16, not {a.aspect!r}")
    tw = max(24, int(round(TH * vw / vh / 2)) * 2)
    version = a.version or "v1"
    out = Path(a.out) if a.out else proj / "out" / "timeline" / version
    tmp = out / "_frames"
    tmp.mkdir(parents=True, exist_ok=True)

    # body = the run of shots every hook shares, matched from the end (hooks differ only at the start)
    edls = [load_edl(v["edl"]) for v in variants]
    keys = [[shot_key(s, proj) for s in e.get("segments", [])] for e in edls]
    body_n = min(len(k) for k in keys) if len(variants) > 1 else len(keys[0])
    if len(variants) > 1:
        n = 0
        while n < body_n and all(k[-1 - n] == keys[0][-1 - n] for k in keys):
            n += 1
        body_n = n

    thumbs, pngs, used = {}, [], set()
    vcfg = []
    max_mb = a.max_mb  # per hook file; a published file may be up to 15 MB
    for vi, (v, edl, kk) in enumerate(zip(variants, edls, keys)):
        info = probe(str(v["video"]))
        dur = float(info["duration"] or 0)
        words = load_json(v["tx"]).get("words", []) if v["tx"] and v["tx"].exists() else []
        segs = edl.get("segments", [])
        shots, t, hook_end = [], 0.0, None
        for extra in ([edl["music"]["file"]] if edl.get("music") else []) + [c["file"] for t in edl.get("tracks", []) for c in t.get("clips", [])]:
            used.add(src_of(extra, proj).resolve())
        for i, s in enumerate(segs):
            src = src_of(s["src"], proj)
            used.add(src.resolve())
            L = seg_len(s)
            if kk[i] not in thumbs:
                thumbs[kk[i]] = len(thumbs)
                pngs += frames_of(src, float(s["start"]), float(s["end"]), tmp / f"s{len(thumbs)}", tw)
            from_end = len(segs) - i
            shared = from_end <= body_n
            if shared and hook_end is None:
                hook_end = t
            shots.append({"i": i, "t": round(t, 3), "d": round(L, 3), "ref": rel(src, proj, ws), "name": src.stem,
                          "in": round(float(s["start"]), 3), "out": round(float(s["end"]), 3),
                          "speed": s.get("speed"), "kind": kind_of(s, src), "note": s.get("note") or "",
                          "words": words_between(words, t, t + L), "thumb": thumbs[kk[i]],
                          "body": from_end if shared else None})
            t += L
        tag = present.slug(v["name"]) or f"h{vi + 1}"
        pv = out / f"video_{tag}.mp4"
        if pv.exists() and pv.stat().st_mtime > v["video"].stat().st_mtime:
            print(f"{v['name']}: program copy is current; reusing it")
        else:
            print(f"{v['name']}: encoding the program copy of {v['video'].name} ({dur:.1f} s)...")
            present.proxy(v["video"], pv, dur, max_mb, info.get("has_audio"))
        poster = f"poster_{tag}.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{min(1.0, dur / 4):.2f}", "-i", str(pv), "-frames:v", "1",
             "-q:v", "4", str(out / poster)])
        vcfg.append({"name": v["name"], "edl": rel(v["edl"], proj, ws), "video": pv.name, "poster": poster,
                     "duration": round(dur, 3), "fps": round(float(info.get("fps") or 30), 3),
                     "hookEnd": round(hook_end if hook_end is not None else t, 3) if len(variants) > 1 else 0,
                     "shots": shots, "tracks": build_tracks(edl, dur, proj)})
    shot_sprite = sprite(pngs, out / "shots.jpg", tw)

    # ---- project bin ----
    roots = [proj / r for r in (a.bin.split(",") if a.bin else ["raw", "assets/broll", "assets/graphics", "assets/music", "work/gfx"])]
    files, seen = [], set()
    for r in roots:
        for f in sorted(r.rglob("*")) if r.exists() else []:
            if f.suffix.lower() not in MEDIA | IMAGES | AUDIO or not f.is_file():
                continue
            if any(x in f.parts for x in ("_frames", "review", "timeline", "delivery")) or f.name.startswith("_"):
                continue
            key = f.resolve()
            if key in seen:
                continue
            seen.add(key)
            files.append(f)
    files.sort(key=lambda f: (f.resolve() not in used, f.parent.name, f.name))
    files = files[: a.max_bin]
    bin_items, bpng = [], []
    for k, f in enumerate(files):
        try:
            d = 0.0 if f.suffix.lower() in IMAGES else float(probe(str(f))["duration"] or 0)
        except Exception:
            continue
        audio = f.suffix.lower() in AUDIO
        thumb = None
        if not audio:
            thumb = len(bpng) // FRAMES
            bpng += frames_of(f, 0, d, tmp / f"b{k}", tw)
        bin_items.append({"k": len(bin_items), "ref": rel(f, proj, ws), "name": f.stem, "d": round(d, 2),
                          "kind": "audio" if audio else "image" if f.suffix.lower() in IMAGES else "video",
                          "folder": f.parent.name, "used": f.resolve() in used, "thumb": thumb})
    bin_sprite = sprite(bpng, out / "bin.jpg", tw) if bpng else None
    for p in tmp.glob("*"):
        p.unlink()
    tmp.rmdir()

    title = a.title or a.project.replace("-", " ").title()
    ident = hashlib.sha1("|".join(str(v["edl"].resolve()) for v in variants).encode()).hexdigest()[:8]
    cfg = {"id": f"tl-{present.slug(title)}-{version}-{ident}", "title": title, "version": version, "project": a.project,
           "aspect": [vw, vh], "variants": vcfg, "bodyShots": body_n if len(variants) > 1 else 0,
           "shotSprite": shot_sprite, "bin": bin_items, "binSprite": bin_sprite}
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__TITLE__", html.escape(f"{title} {version} timeline"), 1)
    page = page.replace("__CONFIG__", json.dumps(cfg).replace("</", "<\\/"), 1)
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "local.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
                                    'content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>'
                                    + page + "</body></html>\n", encoding="utf-8")
    names = ["shots.jpg"] + [x["video"] for x in vcfg] + [x["poster"] for x in vcfg] + (["bin.jpg"] if bin_sprite else [])
    files_pub = {n: str((out / n).resolve()) for n in names}
    hooks = ", ".join(x["name"] for x in vcfg)
    save_json(out / "publish.json", {"file_path": str((out / "index.html").resolve()), "files": files_pub,
                                     "capabilities": CAPABILITIES, "icon": "film",
                                     "description": f"Edit timeline of {title} {version} ({hooks}): swap, remove or retime shots and leave notes.",
                                     "title": f"{title} {version} timeline",
                                     "config": {"id": cfg["id"], "variants": [{"name": x["name"], "edl": x["edl"]} for x in vcfg]},
                                     "url": None})
    mb = sum((out / x["video"]).stat().st_size for x in vcfg) / 1048576
    print(f"timeline page -> {out}/ ({len(vcfg)} hook tab(s): {hooks}; {body_n if len(vcfg) > 1 else '-'} shared body shots; "
          f"{len(bin_items)} bin clips; video {mb:.1f} MB)")
    print(f"  on claude.ai: publish index.html with the Artifact tool using {out / 'publish.json'}")
    print(f"  then: ArtifactData list collection 'changes' -> save JSON -> vs timeline apply {out} <changes.json> --project {a.project} --suffix <vN>")


# ------------------------------------------------------------------ apply
def shift_after(edl, at, delta):
    """Move everything on the output timeline that starts at or after `at` by delta seconds."""
    for key in ("texts", "overlays", "blurs", "sfx"):
        for x in edl.get(key, []):
            for f in ("start", "end", "at"):
                if f in x and float(x[f]) >= at - 1e-6:
                    x[f] = round(float(x[f]) + delta, 3)
    for tr in edl.get("tracks", []):
        for c in tr.get("clips", []):
            if float(c["at"]) >= at - 1e-6:
                c["at"] = round(float(c["at"]) + delta, 3)


def load_rows(path):
    raw = load_json(path)
    rows = raw if isinstance(raw, list) else raw.get("documents") or raw.get("items") or raw.get("changes") or []
    rows = [r.get("data", r) if isinstance(r, dict) else r for r in rows]
    return [r for r in rows if isinstance(r, dict) and not r.get("done") and not r.get("undone")]


def rows_for(rows, name, n, first):
    """This hook's rows with seg = its own shot index: body rows (shared by every hook) map by position from the end."""
    out = []
    for r in rows:
        if r.get("scope") == "all":
            out.append(dict(r))
        elif r.get("scope") == "body" and r.get("body"):
            out.append({**r, "seg": n - int(r["body"]), **({"with": n - int(r["with_body"])} if r.get("with_body") else {})})
        elif name is None or (r.get("variant") or first) == name:
            out.append(dict(r))
    return out


def cmd_apply(a):
    ws = present.workspace()
    proj = ws / "projects" / a.project
    rows = load_rows(a.changes)
    target = Path(a.target)
    if target.is_dir():
        pub = load_json(target / "publish.json")
        variants = pub.get("config", {}).get("variants") or die(f"{target}/publish.json has no hook list; rebuild the page")
        suffix = a.suffix or die("--suffix is required with a timeline folder (e.g. --suffix v7)")
        for v in variants:
            src = resolve(v["edl"], proj, ws)
            edl = load_edl(src)
            mine = rows_for(rows, v["name"], len(edl["segments"]), variants[0]["name"])
            stem = src.name[:-len(".edl.json")] if src.name.endswith(".edl.json") else src.stem
            dest = src.with_name(f"{stem}_{suffix}{'.edl.json' if src.name.endswith('.edl.json') else src.suffix}")
            print(f"== {v['name']} ({len(mine)} change(s))")
            apply_one(edl, mine, dest, proj, ws)
        return
    if not a.out:
        die("-o <new edl> is required when applying to a single EDL")
    edl = load_edl(target)
    apply_one(edl, rows_for(rows, None, len(edl["segments"]), None) if any(r.get("scope") for r in rows) else rows,
              Path(a.out), proj, ws)


def put_clip(segs, i, src, start, notes):
    """Put `src` from `start` into shot i, keeping the shot's on-screen length (a short clip slows to 0.75x at most)."""
    s = segs[i]
    L = seg_len(s)
    new = {k: v for k, v in s.items() if k not in ("src", "start", "end", "speed", "note")}
    new.update({"src": str(Path(src).resolve()), "start": round(start, 3), "note": Path(src).stem})
    if Path(src).suffix.lower() in IMAGES:
        new.update({"start": 0, "end": round(L, 3), "fit": s.get("fit", "blur")})
    else:
        avail = float(probe(str(src))["duration"] or 0) - start
        if avail >= L:
            new["end"] = round(start + L, 3)
        elif avail / L >= 0.75:
            new.update({"end": round(start + avail, 3), "speed": round(avail / L, 3)})
        else:
            new["end"] = round(start + avail, 3)
            notes.append(f"shot {i + 1}: {Path(src).name} has only {avail:.2f} s from {start:.2f} s for a {L:.2f} s shot; it runs short")
        if "mute" not in new:
            new["mute"] = True
    if not s.get("mute") and Path(src).suffix.lower() not in IMAGES:
        notes.append(f"shot {i + 1}: was a talking shot; {Path(src).name} plays muted, so the words spoken there are gone. "
                     "If the line must stay, put the old clip's audio on a track (or keep the VO)")
    segs[i] = new


def apply_one(edl, rows, out_path, proj, ws):
    segs = edl["segments"]
    notes, log = [], []
    # replacements and in-point moves first (indexes stay valid), then removals from the end backwards
    for r in sorted(rows, key=lambda r: r.get("created", 0)):
        i = int(r.get("seg", -1))
        if not 0 <= i < len(segs):
            continue
        s, act = segs[i], r.get("action")
        L = seg_len(s)
        if act == "replace":
            src = resolve(r["src"], proj, ws)
            if not src.exists():
                notes.append(f"shot {i + 1}: replacement {r['src']} not found, skipped")
                continue
            put_clip(segs, i, src, float(r.get("in") or 0), notes)
            log.append(f"shot {i + 1}: {Path(s['src']).name} -> {src.name} ({L:.2f} s)")
        elif act == "swap":
            j = int(r.get("with", -1))
            if not 0 <= j < len(segs) or j == i:
                notes.append(f"shot {i + 1}: swap partner missing, skipped")
                continue
            a_src, a_in = src_of(segs[i]["src"], proj), float(segs[i].get("start", 0))
            b_src, b_in = src_of(segs[j]["src"], proj), float(segs[j].get("start", 0))
            put_clip(segs, i, b_src, b_in, notes)
            put_clip(segs, j, a_src, a_in, notes)
            log.append(f"shots {i + 1} and {j + 1} swapped ({a_src.name} <-> {b_src.name}; each keeps its length)")
        elif act == "trim":
            start = float(r.get("in") or 0)
            src = src_of(s["src"], proj)
            avail = (float(probe(str(src))["duration"] or 0) if src.suffix.lower() not in IMAGES else 1e9) - start
            span = float(s["end"]) - float(s["start"])
            if avail < span * 0.999:
                notes.append(f"shot {i + 1}: in-point {start:.2f} s leaves {avail:.2f} s of source for {span:.2f} s; not moved")
                continue
            s["start"], s["end"] = round(start, 3), round(start + span, 3)
            log.append(f"shot {i + 1}: in-point -> {start:.2f} s")
        elif act == "note":
            notes.append(f"shot {i + 1} ({Path(s['src']).stem}): {r.get('text', '').strip()}")
    for r in sorted(rows, key=lambda r: r.get("created", 0)):
        act = r.get("action")
        if act == "text":
            hits = [t for t in edl.get("texts", []) if t.get("text") == r.get("old")]
            for t in hits:
                t["text"] = r.get("text", "")
            if hits:
                log.append(f"text \"{r.get('old')}\" -> \"{r.get('text')}\" ({len(hits)}x)")
            else:
                notes.append(f"text \"{r.get('old')}\" not found in this edit, skipped")
        elif act == "music":
            src = resolve(r["src"], proj, ws)
            if not src.exists():
                notes.append(f"music {r['src']} not found, skipped")
                continue
            old = Path(edl["music"]["file"]).name if edl.get("music") else "none"
            if edl.get("music") and src_of(edl["music"]["file"], proj).resolve() == src.resolve():
                log.append(f"music: {src.name} is already the music, unchanged")
                continue
            edl["music"] = {**(edl.get("music") or {"gain_db": -20, "duck": True}), "file": str(src.resolve())}
            log.append(f"music: {old} -> {src.name} (gain and ducking kept)")
            notes.append("music changed: refit it to the edit length on downbeats (vs music fit) before the final")
    removals = sorted({int(r["seg"]) for r in rows if r.get("action") == "remove" and 0 <= int(r.get("seg", -1)) < len(segs)}, reverse=True)
    def spare(x, side):
        """source seconds a neighbour can still give before its in-point (side=-1) or after its out-point (side=1)."""
        src = src_of(x["src"], proj)
        if src.suffix.lower() in IMAGES:
            return 1e9
        return float(x["start"]) if side < 0 else float(probe(str(src))["duration"] or 0) - float(x["end"])

    for i in removals:
        s = segs[i]
        L = seg_len(s)
        t0 = sum(seg_len(x) for x in segs[:i])
        if s.get("mute"):
            # b-roll under the voice: never ripple (the VO would drift); the neighbours cover its time
            prv = segs[i - 1] if i > 0 and segs[i - 1].get("mute") else None
            nxt = segs[i + 1] if i + 1 < len(segs) and segs[i + 1].get("mute") else None
            give_p = min(L, spare(prv, 1) / float(prv.get("speed") or 1)) if prv else 0
            give_n = min(L - give_p, spare(nxt, -1) / float(nxt.get("speed") or 1)) if nxt else 0
            if give_p + give_n >= L - 0.02:
                if give_p:
                    prv["end"] = round(float(prv["end"]) + give_p * float(prv.get("speed") or 1), 3)
                if give_n:
                    nxt["start"] = round(float(nxt["start"]) - give_n * float(nxt.get("speed") or 1), 3)
                segs.pop(i)
                log.append(f"shot {i + 1}: removed; " + " and ".join(
                    x for x in (f"shot {i} runs {give_p:.2f} s longer" if give_p else "",
                                f"shot {i + 2} starts {give_n:.2f} s earlier" if give_n else "") if x))
                continue
            notes.append(f"shot {i + 1}: NOT removed - it sits under the voice and its neighbours have only "
                         f"{give_p + give_n:.2f} s of spare footage for {L:.2f} s; replace it with a bin clip instead")
            continue
        segs.pop(i)  # a talking shot: its sound goes with it, so everything after moves up
        shift_after(edl, t0 + L, -L)
        log.append(f"shot {i + 1}: removed with its sound ({L:.2f} s, ripple; later items moved up)")
    save_json(out_path, edl)
    print(f"{len(log)} change(s) applied -> {out_path}")
    for x in log:
        print("  " + x)
    if notes:
        print("notes for Claude (do these by hand or ask):")
        for x in notes:
            print("  - " + x)
    print(f"next: vs render {out_path} -o <out>/<final>_vN.mp4 ...  (reuses the earlier render; only the changed shots re-encode)")


def cmd_preview(a):
    """Apply the page's changes to one hook in a scratch EDL and render a quick low-res preview of the result."""
    ws = present.workspace()
    proj = ws / "projects" / a.project
    target = Path(a.dir)
    variants = load_json(target / "publish.json").get("config", {}).get("variants") or die("rebuild the page (no hooks)")
    v = next((x for x in variants if x["name"] == a.hook), None) if a.hook else variants[0]
    if not v:
        die(f"no hook {a.hook}; hooks: {', '.join(x['name'] for x in variants)}")
    edl = load_edl(resolve(v["edl"], proj, ws))
    rows = rows_for(load_rows(a.changes), v["name"], len(edl["segments"]), variants[0]["name"])
    tmp_edl = target / f"preview_{present.slug(v['name'])}.edl.json"
    apply_one(edl, rows, tmp_edl, proj, ws)
    out = Path(a.out) if a.out else target / f"preview_{present.slug(v['name'])}.mp4"
    vs = Path(__file__).resolve().parent.parent / "cli" / "vs"
    rels = [x["src"] for x in load_json(tmp_edl)["segments"] if not Path(x["src"]).is_absolute()]
    cwd = proj if rels and not all(Path(x).exists() for x in rels) else None   # run from elsewhere: the project's paths
    r = subprocess.run([str(vs), "render", str(tmp_edl.resolve()), "-o", str(out.resolve()), "--preview", "--since",
                        "none"], cwd=cwd)
    if r.returncode != 0:
        die("preview render failed")
    print(f"preview of {v['name']} with {len(rows)} change(s) -> {out}")


def cmd_link(a):
    d = Path(a.dir)
    pub = d / "publish.json"
    if not pub.exists():
        die(f"no publish.json in {d}")
    data = load_json(pub)
    data["url"] = a.url
    save_json(pub, data)
    print(f"timeline link saved in {pub}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("edl", nargs="?", help="single edit (or use --hook per hook)")
    m.add_argument("--video")
    m.add_argument("--transcript")
    m.add_argument("--name", help="tab name for the single edit")
    m.add_argument("--hook", nargs="+", action="append", metavar="NAME EDL VIDEO [TX]",
                   help="one per hook of the same ad: one page, one tab per hook, shared body shown once")
    m.add_argument("--project", required=True)
    m.add_argument("--version")
    m.add_argument("--title")
    m.add_argument("--bin", help="comma list of project folders for the bin (default raw,assets/broll,assets/graphics,assets/music,work/gfx)")
    m.add_argument("--max-bin", type=int, default=160)
    m.add_argument("--aspect", default="9:16", help="frame of the monitor and thumbnails (default 9:16)")
    m.add_argument("--max-mb", type=float, default=14.0, help="size of each hook's program copy (published files: 15 MB max)")
    m.add_argument("-o", "--out")
    ap_ = sub.add_parser("apply")
    ap_.add_argument("target", help="the timeline folder (every hook) or one EDL")
    ap_.add_argument("changes")
    ap_.add_argument("-o", "--out", help="new EDL when target is one EDL")
    ap_.add_argument("--suffix", help="with a timeline folder: writes <edl>_<suffix>.edl.json per hook")
    ap_.add_argument("--project", required=True)
    pv = sub.add_parser("preview")
    pv.add_argument("dir", help="the timeline folder (out/timeline/<version>)")
    pv.add_argument("changes")
    pv.add_argument("--project", required=True)
    pv.add_argument("--hook", help="which hook to preview (default: the first)")
    pv.add_argument("-o", "--out")
    li = sub.add_parser("link")
    li.add_argument("dir")
    li.add_argument("url")
    a = ap.parse_args()
    {"make": cmd_make, "apply": cmd_apply, "link": cmd_link, "preview": cmd_preview}[a.cmd](a)


if __name__ == "__main__":
    main()
