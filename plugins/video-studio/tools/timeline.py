#!/usr/bin/env python3
"""Timeline page: the finished edit laid out like an NLE (program monitor, tracks, project bin), published beside the
review page, so the person can drag a bad shot out, drop a clip from the bin in its place, move a start point, or pin a
note on a shot. Their changes come back as a list Claude applies to the EDL; `vs render` (2.17 --since auto) then
re-encodes only the shots that changed.

  vs timeline make <edl.json> --video out/final.mp4 --project P [--version v6] [--title "Set 1 H1"]
        [--transcript work/tx.json] [--bin raw,assets/graphics,...] [--max-bin 160]
        -> out/timeline/<version>/: index.html, video.mp4 (proxy), shots.jpg, bin.jpg, poster.jpg, local.html,
           publish.json (what Claude passes to the Artifact tool; changes are stored in the page's database)
  vs timeline apply <edl.json> <changes.json> -o <new_edl.json> --project P
        changes = the page's "changes" collection (ArtifactData list) or its Export JSON. Replaces a shot keeping its
        on-screen length (slows at most to 0.75x, else trims), removes a shot (b-roll under the voice is
        covered by its neighbours and never rippled, so the voice stays in sync; a talking shot ripples and later
        texts/overlays/tracks move up), moves an in-point, lists the notes.
  vs timeline link <timeline dir> <url>      remember the published link
"""
import argparse
import hashlib
import html
import json
import math
import os
import re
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
TH = 128          # thumbnail height in the sprites (px)
FRAMES = 3       # frames per clip (start, middle, end) for hover scrubbing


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


def cmd_make(a):
    need("ffmpeg")
    ws = present.workspace()
    proj = ws / "projects" / a.project
    if not proj.exists():
        die(f"project {a.project} not found")
    edl_path, video = Path(a.edl), Path(a.video)
    for p in (edl_path, video):
        if not p.exists():
            die(f"not found: {p}")
    edl = load_json(edl_path)
    info = probe(str(video))
    dur = float(info["duration"] or 0)
    vw, vh = info.get("width") or 1080, info.get("height") or 1920
    tw = max(24, int(round(TH * vw / vh / 2)) * 2)
    version = a.version or "v1"
    out = Path(a.out) if a.out else proj / "out" / "timeline" / version
    tmp = out / "_frames"
    tmp.mkdir(parents=True, exist_ok=True)
    words = load_json(a.transcript).get("words", []) if a.transcript and Path(a.transcript).exists() else []

    # ---- shots (the V1 track) ----
    shots, pngs, t = [], [], 0.0
    for i, s in enumerate(edl.get("segments", [])):
        src = Path(s["src"])
        L = seg_len(s)
        pngs += frames_of(src, float(s["start"]), float(s["end"]), tmp / f"s{i}", tw)
        shots.append({"i": i, "t": round(t, 3), "d": round(L, 3), "ref": rel(src, proj, ws), "name": src.stem,
                      "in": round(float(s["start"]), 3), "out": round(float(s["end"]), 3),
                      "speed": s.get("speed"), "kind": kind_of(s, src), "note": s.get("note") or "",
                      "words": words_between(words, t, t + L), "thumb": i})
        t += L
    shot_sprite = sprite(pngs, out / "shots.jpg", tw)

    # ---- other tracks ----
    tracks = []
    ov = [{"t": round(float(o["start"]), 3), "d": round(float(o["end"]) - float(o["start"]), 3), "name": Path(o["file"]).stem}
          for o in edl.get("overlays", [])]
    tx = [{"t": round(float(x["start"]), 3), "d": round(float(x["end"]) - float(x["start"]), 3), "name": x["text"].replace("\n", " ")}
          for x in edl.get("texts", [])]
    if ov: tracks.append({"id": "V2", "label": "Overlays", "kind": "overlay", "items": ov})
    if tx: tracks.append({"id": "T1", "label": "Text", "kind": "text", "items": tx})
    for tr in edl.get("tracks", []):
        items = []
        for c in tr.get("clips", []):
            d = c.get("dur")
            if d is None:
                try:
                    d = float(probe(c["file"])["duration"] or 0) - float(c.get("in", 0))
                except Exception:
                    d = 1.0
            items.append({"t": round(float(c["at"]), 3), "d": round(float(d), 3), "name": Path(c["file"]).stem})
        if items:
            tracks.append({"id": "A" + str(len([x for x in tracks if x["id"].startswith("A")]) + 1),
                           "label": tr.get("name", "audio").title(), "kind": "audio", "items": items})
    if edl.get("music"):
        tracks.append({"id": "M1", "label": "Music", "kind": "music",
                       "items": [{"t": float(edl["music"].get("start", 0)), "d": round(dur, 3), "name": Path(edl["music"]["file"]).stem}]})

    # ---- project bin ----
    used = {Path(s["src"]).resolve() for s in edl.get("segments", [])}
    roots = [proj / r for r in (a.bin.split(",") if a.bin else ["raw", "assets/graphics", "work/gfx"])]
    files, seen = [], set()
    for r in roots:
        for f in sorted(r.rglob("*")) if r.exists() else []:
            if f.suffix.lower() not in MEDIA | IMAGES or not f.is_file() or "frames" in f.parts and f.suffix.lower() in IMAGES and False:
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
        bpng += frames_of(f, 0, d, tmp / f"b{k}", tw)
        folder = f.parent.name
        bin_items.append({"k": len(bin_items), "ref": rel(f, proj, ws), "name": f.stem, "d": round(d, 2),
                          "kind": "image" if f.suffix.lower() in IMAGES else "video", "folder": folder,
                          "used": f.resolve() in used, "thumb": len(bin_items)})
    bin_sprite = sprite(bpng, out / "bin.jpg", tw) if bpng else None
    for p in tmp.glob("*"):
        p.unlink()
    tmp.rmdir()

    pv = out / "video.mp4"
    if pv.exists() and pv.stat().st_mtime > video.stat().st_mtime:
        print("program copy is current; reusing it")
    else:
        print(f"encoding the program copy of {video.name} ({dur:.1f} s)...")
        present.proxy(video, pv, dur, a.max_mb, info.get("has_audio"))
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{min(1.0, dur / 4):.2f}", "-i", str(out / "video.mp4"), "-frames:v", "1",
         "-q:v", "4", str(out / "poster.jpg")])
    title = a.title or a.project.replace("-", " ").title()
    cfg = {"id": f"tl-{present.slug(title)}-{version}-{hashlib.sha1(str(edl_path.resolve()).encode()).hexdigest()[:8]}",
           "title": title, "version": version, "project": a.project, "edl": rel(edl_path, proj, ws),
           "fps": round(float(info.get("fps") or 30), 3), "duration": round(dur, 3), "video": "video.mp4", "poster": "poster.jpg",
           "aspect": [vw, vh], "shots": shots, "shotSprite": shot_sprite, "tracks": tracks, "bin": bin_items, "binSprite": bin_sprite}
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__TITLE__", html.escape(f"{title} {version} timeline"), 1)
    page = page.replace("__CONFIG__", json.dumps(cfg).replace("</", "<\\/"), 1)
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "local.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
                                    'content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>'
                                    + page + "</body></html>\n", encoding="utf-8")
    files_pub = {n: str((out / n).resolve()) for n in ("video.mp4", "shots.jpg", "poster.jpg")}
    if bin_sprite:
        files_pub["bin.jpg"] = str((out / "bin.jpg").resolve())
    save_json(out / "publish.json", {"file_path": str((out / "index.html").resolve()), "files": files_pub,
                                     "capabilities": CAPABILITIES, "icon": "film",
                                     "description": f"Edit timeline of {title} {version}: swap, remove or retime shots and leave notes.",
                                     "title": f"{title} {version} timeline", "config": {"id": cfg["id"], "edl": cfg["edl"]}, "url": None})
    print(f"timeline page -> {out}/ ({len(shots)} shots, {len(tracks)} more tracks, {len(bin_items)} bin clips, "
          f"video {pv.stat().st_size / 1048576:.1f} MB)")
    print(f"  on claude.ai: publish index.html with the Artifact tool using {out / 'publish.json'}")
    print(f"  then: ArtifactData list collection 'changes' -> save JSON -> vs timeline apply {edl_path} <changes.json> -o <new edl> --project {a.project}")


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


def cmd_apply(a):
    ws = present.workspace()
    proj = ws / "projects" / a.project
    edl = load_json(a.edl)
    raw = load_json(a.changes)
    rows = raw if isinstance(raw, list) else raw.get("documents") or raw.get("items") or raw.get("changes") or []
    rows = [r.get("data", r) if isinstance(r, dict) else r for r in rows]
    rows = [r for r in rows if not r.get("done") and not r.get("undone")]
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
            start = float(r.get("in") or 0)
            new = {k: v for k, v in s.items() if k not in ("src", "start", "end", "speed", "note")}
            new.update({"src": str(src.resolve()), "start": round(start, 3), "note": src.stem})
            if src.suffix.lower() in IMAGES:
                new.update({"start": 0, "end": round(L, 3), "fit": s.get("fit", "blur")})
            else:
                avail = float(probe(str(src))["duration"] or 0) - start
                if avail >= L:
                    new["end"] = round(start + L, 3)
                elif avail / L >= 0.75:
                    new.update({"end": round(start + avail, 3), "speed": round(avail / L, 3)})
                else:
                    new["end"] = round(start + avail, 3)
                    notes.append(f"shot {i + 1}: {src.name} has only {avail:.2f} s from {start:.2f} s for a {L:.2f} s shot; it runs short")
                if "mute" not in new:
                    new["mute"] = True
            segs[i] = new
            log.append(f"shot {i + 1}: {Path(s['src']).name} -> {src.name} ({L:.2f} s)")
        elif act == "trim":
            start = float(r.get("in") or 0)
            src = Path(s["src"])
            avail = (float(probe(str(src))["duration"] or 0) if src.suffix.lower() not in IMAGES else 1e9) - start
            span = float(s["end"]) - float(s["start"])
            if avail < span * 0.999:
                notes.append(f"shot {i + 1}: in-point {start:.2f} s leaves {avail:.2f} s of source for {span:.2f} s; not moved")
                continue
            s["start"], s["end"] = round(start, 3), round(start + span, 3)
            log.append(f"shot {i + 1}: in-point -> {start:.2f} s")
        elif act == "note":
            notes.append(f"shot {i + 1} ({Path(s['src']).stem}): {r.get('text', '').strip()}")
    removals = sorted({int(r["seg"]) for r in rows if r.get("action") == "remove" and 0 <= int(r.get("seg", -1)) < len(segs)}, reverse=True)
    def spare(x, side):
        """source seconds a neighbour can still give before its in-point (side=-1) or after its out-point (side=1)."""
        src = Path(x["src"])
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
    save_json(a.out, edl)
    print(f"{len(log)} change(s) applied -> {a.out}")
    for x in log:
        print("  " + x)
    if notes:
        print("notes for Claude (do these by hand or ask):")
        for x in notes:
            print("  - " + x)
    print(f"next: vs render {a.out} -o <out>/<final>_vN.mp4 ...  (2.17 reuses the earlier render; only the changed shots re-encode)")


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
    m.add_argument("edl")
    m.add_argument("--video", required=True)
    m.add_argument("--project", required=True)
    m.add_argument("--version")
    m.add_argument("--title")
    m.add_argument("--transcript")
    m.add_argument("--bin", help="comma list of project folders for the bin (default raw,assets/graphics,work/gfx)")
    m.add_argument("--max-bin", type=int, default=160)
    m.add_argument("--max-mb", type=float, default=12.0)
    m.add_argument("-o", "--out")
    ap_ = sub.add_parser("apply")
    ap_.add_argument("edl")
    ap_.add_argument("changes")
    ap_.add_argument("-o", "--out", required=True)
    ap_.add_argument("--project", required=True)
    li = sub.add_parser("link")
    li.add_argument("dir")
    li.add_argument("url")
    a = ap.parse_args()
    {"make": cmd_make, "apply": cmd_apply, "link": cmd_link}[a.cmd](a)


if __name__ == "__main__":
    main()
