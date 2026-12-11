#!/usr/bin/env python3
"""Visual QA: does the picture make sense, shot by shot? Run on the render before anyone sees it.

  vs qa visual work/edl.json --video out/draft.mp4 [--transcript work/tx_draft.json] [--project P]
        [--brand B] [--min-broll 3] [-o <edl folder>/qa_visual]

It makes, for every shot, a sheet of three frames taken from the RENDER (so captions, overlays and
grades are visible) with the words spoken over it, plus one board of all shots, and a review.md that
asks the agent the questions a client would: does the picture show what is said, is the product the
real one, does a caption cover the subject, is anything off-brand. Machine checks it answers itself:

  FAIL  black picture inside a shot (over 0.25 s), or a frozen video shot (over 1 s; stills are fine)
  FAIL  the same footage (overlapping source range) used twice
  FAIL  b-roll shorter than --min-broll, when the brand has a MUST lesson for it (broll_min)
  WARN  b-roll shorter than --min-broll otherwise; the same b-roll clip used twice at different moments
  WARN  b-roll that matches the words poorly while a described clip in the project matches well
        (needs --project with a library index and --transcript; see vs library, vs broll)

Writes <out>/review.md, report.json, board.jpg and shot_NN.jpg. Exit code 1 on any FAIL.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, is_image, load_json, need, probe, run, save_json, timeline  # noqa: E402

BLACK_MIN, FREEZE_MIN = 0.25, 1.0


REPEAT_GAP = 20.0  # seconds apart in the source: closer than this counts as the same b-roll again


def events(video):
    """[(kind, start, end)] for black and frozen stretches, one decode at 480 px."""
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf",
               f"scale=480:-2:flags=fast_bilinear,blackdetect=d={BLACK_MIN}:pix_th=0.08,freezedetect=n=0.002:d={FREEZE_MIN}",
               "-an", "-f", "null", "-"]).stderr
    out = []
    for a, b in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", log):
        out.append(("black", float(a), float(b)))
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", log)]
    dur = float(probe(str(video))["duration"] or 0)
    for i, s in enumerate(starts):
        out.append(("freeze", s, ends[i] if i < len(ends) else dur))
    return out


def shot_sheet(video, a, b, dest, label):
    """Start, middle and end of the shot as rendered, side by side, with a label strip (no label if no font)."""
    pad = min(0.15, (b - a) / 4)
    ts = [a + pad, (a + b) / 2, max(a + pad, b - pad)]
    ins = sum((["-ss", f"{t:.3f}", "-i", str(video)] for t in ts), [])
    txt = re.sub(r"[^A-Za-z0-9 ._-]", " ", label)[:60]
    stack = "".join(f"[{i}:v]scale=-2:240,setsar=1[v{i}];" for i in range(3)) + "[v0][v1][v2]hstack=3"
    for vf in (f"{stack},pad=iw:ih+28:0:28:black,drawtext=text='{txt}':x=6:y=6:fontsize=16:fontcolor=white", stack):
        p = subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", vf, "-frames:v", "1", str(dest)],
                           capture_output=True, text=True)
        if p.returncode == 0:
            return [round(t, 2) for t in ts]
    die(f"could not make a frame sheet for {label}: {p.stderr[-500:]}")


def board(sheets, dest, cols=3):
    """All shot sheets in one image, `cols` per row, in shot order."""
    n = len(sheets)
    if not n:
        return
    ins = sum((["-i", str(s)] for s in sheets), [])
    if n == 1:
        run(["ffmpeg", "-y", "-v", "error", *ins, "-vf", "scale=480:-2", "-frames:v", "1", str(dest)])
        return
    pos = lambda i, c, unit: "0" if i == 0 else "+".join([unit] * i)  # noqa: E731
    layout = "|".join(f"{pos(i % cols, cols, 'w0')}_{pos(i // cols, cols, 'h0')}" for i in range(n))
    scaled = "".join(f"[{i}:v]scale=480:-2,setsar=1[s{i}];" for i in range(n))
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex",
         scaled + "".join(f"[s{i}]" for i in range(n)) + f"xstack=inputs={n}:layout={layout}:fill=black",
         "-frames:v", "1", str(dest)])


def brand_broll_min(brand, project):
    """(seconds, must) from the brand's and the house's active broll_min lessons, if any."""
    import lessons
    ns = argparse.Namespace(brand=brand, project=project)
    b = lessons.resolve_brand(ns)
    books = [lessons.book_path(glob=True)] + ([lessons.book_path(b)] if b else [])
    best = None
    for p in books:
        for les in lessons.load_book(p)["lessons"]:
            v = (les.get("check") or {}).get("broll_min")
            if v is not None and les.get("status", "active") == "active":
                if best is None or float(v) > best[0]:
                    best = (float(v), bool(les.get("must")))
    return best


def main():
    ap = argparse.ArgumentParser(prog="vs qa visual", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edl")
    ap.add_argument("--video", required=True, help="the render to check (draft or final)")
    ap.add_argument("--transcript", help="words in output time (transcribe the render)")
    ap.add_argument("--project", help="project with a library index (vs library index) for b-roll relevance")
    ap.add_argument("--brand", help="brand whose lessons set the b-roll minimum (broll_min)")
    ap.add_argument("--min-broll", type=float, help="b-roll shorter than this is flagged (default: brand lesson)")
    ap.add_argument("-o", "--out", help="output folder (default: qa_visual/ next to the EDL, i.e. the project's work/)")
    a = ap.parse_args(sys.argv[2:] if len(sys.argv) > 1 and sys.argv[1] == "visual" else sys.argv[1:])
    need("ffmpeg")
    edl = load_json(a.edl)
    video = Path(a.video)
    if not video.exists():
        die(f"not found: {video}")
    out = Path(a.out) if a.out else Path(a.edl).parent / "qa_visual"
    out.mkdir(parents=True, exist_ok=True)
    words = []
    if a.transcript:
        tx = load_json(a.transcript)
        words = tx.get("words", tx if isinstance(tx, list) else [])
    min_broll, must = (a.min_broll, False) if a.min_broll is not None else (brand_broll_min(a.brand, a.project) or (None, False))

    shots = [it for it in timeline(edl) if it["first"]]
    vdur = float(probe(str(video))["duration"] or 0)
    evs = events(video)
    findings, rows, sheets = [], [], []

    def add(level, i, msg):
        findings.append({"level": level, "shot": i + 1 if i is not None else None, "msg": msg})

    # repeated footage
    seen = {}
    for k, it in enumerate(shots):
        src = str(Path(it["src"]).resolve())
        for j, (s0, e0) in seen.get(src, []):
            if it["start"] < e0 - 0.05 and s0 < it["end"] - 0.05 and not is_image(src):
                add("FAIL", k, f"same footage as shot {j + 1} ({Path(src).name} {max(s0, it['start']):.1f}-{min(e0, it['end']):.1f}s)")
                break
        else:  # talking shots come from one recording; only repeated b-roll looks repetitive
            # a short clip used twice looks repetitive; other parts of a long film or recording do not
            prev = [j for j, (s0, e0) in seen.get(src, []) if shots[j]["seg"].get("mute")
                    and min(abs(it["start"] - e0), abs(s0 - it["end"])) < REPEAT_GAP]
            if prev and it["seg"].get("mute") and not is_image(src):
                add("WARN", k, f"{Path(src).name} also used as b-roll in shot {prev[0] + 1}")
        seen.setdefault(src, []).append((k, (it["start"], it["end"])))

    # relevance (optional)
    rel = {}
    if a.project and words:
        import broll
        import library
        import present
        ws = present.workspace()
        proj = library.project_dir(a.project)
        clips = library.load_index(proj)["clips"]
        if clips:
            ranker = library.Ranker(clips)
            used = [library.ref_of(Path(s["src"]), proj, ws) for s in edl["segments"]]
            for sl in broll.slots(edl, words, False):
                cur, best = broll.rank(sl, ranker, {u for i, u in enumerate(used) if i != sl["seg"]}, proj, ws, 1)
                rel[sl["seg"]] = (cur["score"] if cur else 0.0, best[0] if best else None)

    for k, it in enumerate(shots):
        a0, b0 = it["out_start"], min(it["out_end"], vdur)
        seg = it["seg"]
        name = Path(it["src"]).stem
        broll_shot = bool(seg.get("mute"))
        ln = b0 - a0
        said = " ".join(w.get("w", w.get("word", w.get("text", ""))).strip() for w in words
                        if a0 <= (float(w["s"]) + float(w["e"])) / 2 < b0)
        if broll_shot and min_broll and ln < min_broll - 1e-3:
            add("FAIL" if must else "WARN", k, f"b-roll {ln:.2f}s, shorter than {min_broll:g}s")
        for kind, s, e in evs:
            ov = min(e, b0) - max(s, a0)
            if kind == "black" and ov >= BLACK_MIN:
                add("FAIL", k, f"black picture {max(s, a0):.2f}-{min(e, b0):.2f}s")
            if kind == "freeze" and ov >= FREEZE_MIN and not is_image(it["src"]) and not seg.get("freeze"):
                add("FAIL", k, f"picture frozen {max(s, a0):.2f}-{min(e, b0):.2f}s")
        if it["index"] in rel:
            cs, best = rel[it["index"]]
            if best and cs < 0.5 and best["score"] >= cs + 1.0 and best.get("desc"):
                add("WARN", k, f"b-roll may not show what is said (\"{said[:50]}\"); {best['name']} matches "
                               f"{', '.join(best['matched'])}")
        sheet = out / f"shot_{k + 1:02d}.jpg"
        at = shot_sheet(video, a0, max(b0, a0 + 0.05), sheet, f"{k + 1}  {a0:.1f}s  {name}")
        sheets.append(sheet)
        rows.append({"shot": k + 1, "t": round(a0, 2), "d": round(ln, 2), "clip": name, "broll": broll_shot,
                     "said": said, "sheet": sheet.name, "frames": at})
    board(sheets, out / "board.jpg")

    fails = [f for f in findings if f["level"] == "FAIL"]
    warns = [f for f in findings if f["level"] == "WARN"]
    md = [f"# Visual QA: {video.name}", "",
          f"{len(shots)} shots. **{len(fails)} FAIL, {len(warns)} WARN** from the machine checks.", "",
          "Look at `board.jpg` first, then each `shot_NN.jpg` (start | middle | end of the shot as rendered).",
          "For every shot answer: does the picture show what is said? Is the product the real one (label, shape)?",
          "Does a caption or graphic cover the subject? Anything off-brand or against the client's lessons?", ""]
    if findings:
        md += ["## Machine findings", ""] + [f"- **{f['level']}** shot {f['shot']}: {f['msg']}" for f in findings] + [""]
    md += ["## Shots", "", "Sheet frames are listed here as text (labels drawn on small images are hard to read).", "",
           "| # | at | length | clip | b-roll | said | sheet | frames at |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['shot']} | {r['t']:.1f}s | {r['d']:.1f}s | {r['clip']} | {'yes' if r['broll'] else ''} | "
                  f"{r['said'].replace('|', '/')[:80]} | {r['sheet']} | {' / '.join(f'{t:.2f}s' for t in r['frames'])} |")
    (out / "review.md").write_text("\n".join(md) + "\n")
    save_json(out / "report.json", {"video": str(video), "edl": str(a.edl), "min_broll": min_broll, "findings": findings,
                                    "shots": rows})
    for f in findings:
        print(f"{f['level']:<5} shot {f['shot']}: {f['msg']}")
    verdict = "FAIL" if fails else ("WARN" if warns else "PASS")
    print(f"visual QA {verdict}: {len(shots)} shots, {len(fails)} fail, {len(warns)} warn -> {out / 'review.md'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
