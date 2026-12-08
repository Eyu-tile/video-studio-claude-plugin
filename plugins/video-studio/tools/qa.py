#!/usr/bin/env python3
"""Automated QA on a rendered video. Run before showing anything to the person.

Checks: duration vs EDL, resolution/aspect, integrated loudness and true
peak, black frames, frozen frames, long silences left in, and (with
--transcript) cuts that land inside a word. Writes a JSON report and
prints PASS/WARN/FAIL lines. Exit code 1 on any FAIL.

Usage:
  python3 video-studio/scripts/qa.py out/draft.mp4 --edl work/edl.json --transcript work/transcript.json \
      --lufs -14 -o work/qa.json
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import PRESETS, edl_segments, fmt_ts, load_json, need, probe, run, save_json, total_duration  # noqa: E402


def ffmpeg_log(inp, vf=None, af=None, window=None):
    """`window` (start, end): the picture checks only look there (a revision: the rest was already checked and copied
    unchanged); the sound is still checked whole (cheap, and a remix can change it anywhere)."""
    if window and vf:
        a, b = window
        alog = ffmpeg_log(inp, af=af) if af else ""
        vlog = run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", inp,
                    "-filter_complex", f"[0:v:0]scale=480:-2:flags=fast_bilinear,{vf}[vo]", "-map", "[vo]",
                    "-f", "null", "-"]).stderr
        # report picture events on the video's own clock
        vlog = re.sub(r"(black_start|black_end|freeze_start|freeze_end)(:\s*)([\d.]+)",
                      lambda m: f"{m.group(1)}{m.group(2)}{float(m.group(3)) + a:.3f}", vlog)
        return alog + vlog
    return _ffmpeg_log(inp, vf, af)


def _ffmpeg_log(inp, vf=None, af=None):
    """One decode pass for every check: the sound through `af`, the picture (shrunk to 480 px wide first: black and
    frozen frames read the same on a small frame and cost a fraction) through `vf`. Used to be one pass per check."""
    graph, maps = [], []
    if af:
        graph.append(f"[0:a:0]{af}[ao]")
        maps += ["-map", "[ao]", "-f", "null", "-"]
    if vf:
        graph.append(f"[0:v:0]scale=480:-2:flags=fast_bilinear,{vf}[vo]")
        maps += ["-map", "[vo]", "-f", "null", "-"]
    return run(["ffmpeg", "-hide_banner", "-nostats", "-i", inp, "-filter_complex", ";".join(graph), *maps]).stderr


def loudness_fix(lufs, peak, target, ceiling=-1.0):
    """One master gain (dB) that moves integrated loudness to target without pushing true peak over the ceiling."""
    gain = target - lufs
    if peak is not None and gain > 0:
        gain = min(gain, ceiling - peak)
    return round(gain, 1)


def strict_decode(video, duration):
    """Decode every frame with errors fatal, then seek to 5 points: a broken chunk join or splice fails here."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-xerror", "-err_detect", "explode", "-i", video,
                        "-f", "null", "-"], capture_output=True, text=True)
    err = [ln for ln in (p.stderr or "").splitlines() if ln.strip()]
    if p.returncode != 0 or err:
        return [("FAIL", "decode errors: " + "; ".join(err[:3]))]
    bad = []
    for f in (0.05, 0.25, 0.5, 0.75, 0.95):
        t = duration * f
        q = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                            "-f", "null", "-"], capture_output=True, text=True)
        if q.returncode != 0 or (q.stderr or "").strip():
            bad.append(fmt_ts(t))
    if bad:
        return [("FAIL", f"seeking fails at {', '.join(bad)}")]
    return [("PASS", "every frame decodes with errors fatal; seeks at 5 points work")]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "visual":  # vs qa visual ...: shot-by-shot picture review
        import qa_visual
        return qa_visual.main()
    if len(sys.argv) > 1 and sys.argv[1] == "watch":   # vs qa watch ...: frame-by-frame fault watch
        import qa_watch
        return qa_watch.main()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--edl")
    ap.add_argument("--transcript")
    ap.add_argument("--lufs", type=float, help="target integrated loudness (default: preset, else -14)")
    ap.add_argument("--preset", choices=list(PRESETS), help="check against a platform preset (length, loudness)")
    ap.add_argument("--max-length", type=float, help="fail if longer than this many seconds")
    ap.add_argument("--max-silence", type=float, default=1.0, help="flag silences longer than this (s)")
    ap.add_argument("--window", action="append", help="revision: check the picture only around a-b (seconds), "
                                                      "repeatable")
    ap.add_argument("--brand", help="also check the brand's lessons (vs lessons): a broken MUST lesson FAILs")
    ap.add_argument("--captions", help="the .ass burned in (for caption lessons)")
    ap.add_argument("--strict", action="store_true",
                    help="also decode every frame with errors fatal and seek to 5 points: catches broken joins")
    ap.add_argument("--fix-loudness", metavar="EDL",
                    help="write the one master gain that reaches --lufs (capped by true peak) into this EDL")
    ap.add_argument("--no-watch", action="store_true", help="skip the frame-by-frame fault watch")
    ap.add_argument("-o", "--out")
    args = ap.parse_args()

    need("ffmpeg")
    if args.lufs is None:
        args.lufs = PRESETS[args.preset]["lufs"] if args.preset else -14.0
    info = probe(args.input)
    results = []

    def add(level, check, msg):
        results.append({"level": level, "check": check, "msg": msg})

    add("INFO", "format", f"{info['width']}x{info['height']} @ {info['fps']}fps, {fmt_ts(info['duration'])}")
    if info["width"] % 2 or info["height"] % 2:
        add("FAIL", "format", "odd dimensions; many players reject this")

    if args.preset and PRESETS[args.preset].get("max") and info["duration"] > PRESETS[args.preset]["max"]:
        add("FAIL", "length", f"{info['duration']:.1f}s exceeds {args.preset} max {PRESETS[args.preset]['max']}s")
    if args.max_length and info["duration"] > args.max_length + 0.05:
        add("FAIL", "length", f"{info['duration']:.1f}s exceeds the requested max of {args.max_length}s")
    if args.edl:
        edl = load_json(args.edl)
        expect = total_duration(edl)
        diff = abs(info["duration"] - expect)
        add("PASS" if diff < 0.25 else "FAIL", "duration",
            f"rendered {info['duration']:.2f}s vs EDL {expect:.2f}s (Δ {diff:.2f}s)")
        if args.transcript:
            t = load_json(args.transcript)
            words, tsrc = t["words"], t.get("source")
            bad = []
            for k, (src, a, b, _) in enumerate(edl_segments(edl)):
                if tsrc and Path(src).resolve() != Path(tsrc).resolve():
                    continue
                for edge in (a, b):
                    for w in words:
                        if w["s"] + 0.03 < edge < w["e"] - 0.03:
                            bad.append(f"seg {k} edge {edge:.2f}s cuts '{w['w']}' ({w['s']:.2f}-{w['e']:.2f})")
            add("FAIL" if bad else "PASS", "word-boundaries",
                "; ".join(bad[:8]) + (f" (+{len(bad) - 8} more)" if len(bad) > 8 else "") if bad
                else "no cut lands inside a word")

    window = None
    if args.window:
        spans = [tuple(float(x) for x in w.split("-", 1)) for w in args.window]
        window = (max(0.0, min(x for x, _ in spans) - 1.0), min(info["duration"], max(y for _, y in spans) + 1.0))
        add("INFO", "window", f"picture checked {fmt_ts(window[0])}-{fmt_ts(window[1])} only (revision); sound whole")
    log = ffmpeg_log(args.input, vf="blackdetect=d=0.1:pix_th=0.08,freezedetect=n=0.003:d=1.5",
                     af=f"ebur128=peak=true,silencedetect=noise=-40dB:d={args.max_silence}" if info["has_audio"] else None,
                     window=window)
    if info["has_audio"]:
        summ = log[log.rfind("Summary:"):]
        mi = re.search(r"I:\s+(-?[\d.]+) LUFS", summ)
        mp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
        lufs = peak = None
        if mi:
            lufs = float(mi.group(1))
            lvl = "PASS" if abs(lufs - args.lufs) <= 1.5 else "WARN"
            add(lvl, "loudness", f"integrated {lufs:.1f} LUFS (target {args.lufs})")
        if mp and mp.group(1) != "-inf":
            peak = float(mp.group(1))
            add("PASS" if peak <= -1.0 else "WARN", "true-peak", f"{peak:.1f} dBTP (want ≤ -1.0)")
        if args.fix_loudness and lufs is not None:
            gain = loudness_fix(lufs, peak, args.lufs)
            e = load_json(args.fix_loudness)
            aud = e.setdefault("audio", {})
            aud["master_db"] = round(float(aud.get("master_db", 0)) + gain, 1)
            save_json(args.fix_loudness, e)
            add("INFO", "loudness-fix", f"{gain:+.1f} dB master gain written to {args.fix_loudness} "
                                        f"(master_db now {aud['master_db']:+.1f}); re-render once")
        sil = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)
        add("WARN" if sil else "PASS", "silences",
            ", ".join(f"{float(d):.1f}s ending {fmt_ts(float(e))}" for e, d in sil[:6]) if sil
            else f"no silence > {args.max_silence}s")
    else:
        add("WARN", "audio", "no audio stream")

    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
    add("WARN" if blacks else "PASS", "black-frames",
        ", ".join(f"{fmt_ts(float(a))}-{fmt_ts(float(b))}" for a, b in blacks[:6]) if blacks else "none")
    freezes = re.findall(r"freeze_start: ([\d.]+)", log)
    add("WARN" if freezes else "PASS", "frozen-frames",
        ", ".join(fmt_ts(float(a)) for a in freezes[:6]) + " (fine for slides/stills)" if freezes else "none")

    if not args.no_watch:
        try:
            import qa_watch
            found = qa_watch.watch(args.input, *(window or (None, None)))
        except SystemExit:   # no numpy: the watch is optional
            found = None
        if found is not None:
            bad = [x for x in found if x["level"] == "FAIL"]
            add("FAIL" if bad else "WARN" if found else "PASS", "frame-faults",
                "; ".join(x["msg"] for x in found[:6]) if found else "no stray, black or flash frames")
    if args.strict:
        for lvl, msg in strict_decode(args.input, info["duration"]):
            add(lvl, "strict-decode", msg)

    brand = args.brand or os.environ.get("VS_BRAND")
    if not brand and args.edl:
        parts = Path(args.edl).resolve().parts
        if "projects" in parts and parts.index("projects") + 1 < len(parts) - 1:
            import lessons as _l
            brand = _l.brand_for_project(parts[parts.index("projects") + 1])
    if brand:
        import lessons
        for lvl, name, msg in lessons.qa_lines(brand, load_json(args.edl) if args.edl else None, args.captions,
                                               args.input):
            add(lvl, name, msg)

    for r in results:
        print(f"{r['level']:5} {r['check']:16} {r['msg']}")
    if args.out:
        save_json(args.out, {"input": args.input, "results": results})
    sys.exit(1 if any(r["level"] == "FAIL" for r in results) else 0)


if __name__ == "__main__":
    main()
