#!/usr/bin/env python3
"""Match a reference: measure how a draft differs from a reference video, in numbers, with what to change.

  vs match refs/ref.mp4 out/draft.mp4 [-o work/match.json (default: beside --edl / the project's work/)] [--windows 6] [--threshold 0.3]

Both videos are measured the same way (numpy + ffmpeg, no models):
  pace     cuts, shot length (median / 90th percentile), cuts per 10 s, when the first cut lands (the hook)
  motion   picture change between frames (camera moves, punch-ins, action), overall and per window
  look     brightness and saturation
  sound    integrated loudness and loudness range
Each video is split into the same number of windows by share of its length (so a 30 s draft compares to a
45 s reference beginning-to-beginning, middle-to-middle), and every window where the draft is clearly
slower, calmer or flatter is reported with its time in the draft and a concrete change.

The verdict is a 0-100 closeness score (100 = indistinguishable on these measures), plus one score per area
(pace, hook, motion, look, sound). With --edl the draft's cuts come from its EDL, exactly. Re-run after each
revision; `vs eval` can require a minimum score overall or for chosen areas.
"""
import argparse
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import detect_cuts, die, need, need_numpy, probe, save_json  # noqa: E402
import breakdown  # noqa: E402  (frames, loudness)

FPS, W, H = 5, 96, 54


def profile(path, windows, threshold, known_cuts=None):
    np = need_numpy()
    dur = float(probe(str(path))["duration"] or 0)
    if dur <= 0:
        die(f"{path}: no duration")
    found = known_cuts if known_cuts is not None else detect_cuts(path, threshold)
    cuts = [c for c in found if 0.2 < c < dur - 0.2]
    bounds = [0.0] + cuts + [dur]
    shots = [b - a for a, b in zip(bounds, bounds[1:]) if b - a > 0.05]
    fr = breakdown.frames(str(path), FPS, W, H).astype(np.float32)
    grey = fr.mean(axis=3)
    motion = np.abs(np.diff(grey, axis=0)).mean(axis=(1, 2)) if len(grey) > 1 else np.zeros(1)
    mx, mn = fr.max(axis=3), fr.min(axis=3)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean(axis=(1, 2))
    loud = breakdown.loudness(str(path)) if probe(str(path))["has_audio"] else None

    per = []
    for i in range(windows):
        a, b = dur * i / windows, dur * (i + 1) / windows
        f0, f1 = int(a * FPS), max(int(a * FPS) + 1, int(b * FPS))
        m = motion[f0:max(f0 + 1, f1 - 1)]
        per.append({"from": round(a, 2), "to": round(b, 2), "cuts": sum(1 for c in cuts if a <= c < b),
                    "cuts_per_10s": round(10 * sum(1 for c in cuts if a <= c < b) / (b - a), 2),
                    "motion": round(float(m.mean()) if len(m) else 0.0, 2),
                    "brightness": round(float(grey[f0:f1].mean()) if f1 > f0 and len(grey) else 0.0, 1)})
    return {"file": str(path), "duration": round(dur, 2), "cuts": len(cuts), "first_cut": round(cuts[0], 2) if cuts else None,
            "shot_median": round(statistics.median(shots), 2) if shots else round(dur, 2),
            "shot_p90": round(sorted(shots)[int(0.9 * (len(shots) - 1))], 2) if shots else round(dur, 2),
            "cuts_per_10s": round(10 * len(cuts) / dur, 2),
            "motion": round(float(motion.mean()), 2), "brightness": round(float(grey.mean()), 1),
            "saturation": round(float(sat.mean()) * 100, 1),
            "lufs": loud and loud["lufs"], "lra": loud and loud["lra"], "windows": per}


def ratio(d, r):
    return d / r if r else (1.0 if not d else 2.0)


def compare(ref, dr):
    """[(severity, area, message)], score 0-100"""
    out, penalties = [], []

    def gap(name, d, r, rel_tol, area, slow_msg, fast_msg):
        if r is None or d is None:
            return
        q = ratio(d, r)
        off = abs(q - 1)
        penalties.append((area, min(off, 1.0)))
        if off > rel_tol:
            out.append(("major" if off > 2 * rel_tol else "minor", area, (slow_msg if q < 1 else fast_msg).format(
                d=d, r=r, pct=round(abs(q - 1) * 100))))

    if dr["cuts"] == 0 and ref["cuts"] > 0:
        penalties.append(("pace", 1.0))
        out.append(("major", "pace", f"no cuts at all; the reference cuts {ref['cuts_per_10s']} times per 10 s"))
    else:
        gap("cuts", dr["cuts_per_10s"], ref["cuts_per_10s"], 0.2, "pace",
            "cuts are {pct}% slower than the reference ({d} vs {r} per 10 s): shorten shots or add cutaways",
            "cuts are {pct}% faster than the reference ({d} vs {r} per 10 s): let shots breathe")
    q = ratio(dr["shot_median"], ref["shot_median"])
    penalties.append(("pace", min(abs(q - 1), 1.0)))
    if q > 1.25:
        out.append(("major" if q > 1.5 else "minor", "pace", f"typical shot {q:.1f}x as long as the reference "
                    f"({dr['shot_median']}s vs {ref['shot_median']}s median)"))
    elif q < 0.8:
        out.append(("major" if q < 0.67 else "minor", "pace", f"typical shot {1 / q:.1f}x shorter than the reference "
                    f"({dr['shot_median']}s vs {ref['shot_median']}s median)"))
    gap("motion", dr["motion"], ref["motion"], 0.3, "motion",
        "{pct}% less movement than the reference: add punch-ins, push-ins or moving b-roll",
        "{pct}% more movement than the reference: hold steadier shots")
    gap("sat", dr["saturation"], ref["saturation"], 0.2, "look",
        "{pct}% less colour than the reference: warmer / more saturated grade",
        "{pct}% more colour than the reference: calmer grade")
    gap("bright", dr["brightness"], ref["brightness"], 0.15, "look",
        "{pct}% darker than the reference: lift exposure",
        "{pct}% brighter than the reference: bring exposure down")
    if ref["first_cut"] is not None:
        d = dr["first_cut"] if dr["first_cut"] is not None else dr["duration"]
        penalties.append(("hook", min(abs(d - ref["first_cut"]) / max(ref["first_cut"], 1.0), 1.0)))
        if d > ref["first_cut"] + 0.75:
            first = f"first cut at {d:.1f}s" if dr["first_cut"] is not None else "no cut in the opening"
            out.append(("major" if d > ref["first_cut"] * 2 + 0.75 else "minor", "hook",
                        f"{first}; the reference cuts at {ref['first_cut']:.1f}s: start moving sooner"))
    if ref.get("lufs") is not None and dr.get("lufs") is not None:
        dl = dr["lufs"] - ref["lufs"]
        penalties.append(("sound", min(abs(dl) / 6, 1.0)))
        if abs(dl) > 2:
            out.append(("minor", "sound", f"{abs(dl):.1f} LU {'quieter' if dl < 0 else 'louder'} than the reference "
                                          f"({dr['lufs']:.1f} vs {ref['lufs']:.1f} LUFS)"))
    # per window, with neighbouring windows that have the same problem merged into one stretch
    runs = {}
    for wr, wd in zip(ref["windows"], dr["windows"]):
        for kind, bad in (("pace", wr["cuts_per_10s"] >= 1 and wd["cuts_per_10s"] < 0.6 * wr["cuts_per_10s"]),
                          ("motion", wr["motion"] > 1.5 and wd["motion"] < 0.5 * wr["motion"])):
            r = runs.setdefault(kind, [])
            if bad and r and abs(r[-1]["to"] - wd["from"]) < 1e-6:
                r[-1].update(to=wd["to"], cuts=r[-1]["cuts"] + wd["cuts"], ref_cuts=r[-1]["ref_cuts"] + wr["cuts"])
            elif bad:
                r.append({"from": wd["from"], "to": wd["to"], "cuts": wd["cuts"], "ref_cuts": wr["cuts"]})
    if not (dr["cuts"] == 0 and ref["cuts"] > 0):  # "no cuts at all" already says it
        for w in runs.get("pace", []):
            out.append(("minor", "pace", f"{w['from']:.1f}-{w['to']:.1f}s: {w['cuts']} cut(s) where the reference has "
                                         f"{w['ref_cuts']}: add a cut or cutaway"))
    for w in runs.get("motion", []):
        out.append(("minor", "motion", f"{w['from']:.1f}-{w['to']:.1f}s: much stiller than the reference: punch in or use "
                                       "moving footage"))
    as_score = lambda ps: max(0, min(100, round(100 * (1 - sum(ps) / len(ps))))) if ps else 100  # noqa: E731
    areas = {}
    for ar, v in penalties:
        areas.setdefault(ar, []).append(v)
    return out, as_score([v for _, v in penalties]), {ar: as_score(v) for ar, v in areas.items()}


def main():
    ap = argparse.ArgumentParser(prog="vs match", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference")
    ap.add_argument("draft")
    ap.add_argument("-o", "--out", help="report (default: match.json next to --edl, else in the draft's project work/)")
    ap.add_argument("--windows", type=int, default=6)
    ap.add_argument("--threshold", type=float, default=0.3, help="cut detection sensitivity (ffmpeg scene score)")
    ap.add_argument("--edl", help="the draft's EDL: use its exact cut times instead of detecting them")
    ap.add_argument("--lut", help="also fit a .cube LUT that gives the draft the reference's colour (8 frames each)")
    ap.add_argument("--strength", type=float, default=0.8, help="how far --lut moves the colour (0..1)")
    a = ap.parse_args()
    need("ffmpeg")
    if not a.out:  # keep the report in the project's work/, wherever the command is run from
        d = Path(a.edl or a.draft).parent
        a.out = str((d.parent / "work" if d.name == "out" else d) / "match.json")
    for p in (a.reference, a.draft):
        if not Path(p).exists():
            die(f"not found: {p}")
    known = None
    if a.edl:
        from vs_common import load_json, timeline
        known = [it["out_start"] for it in timeline(load_json(a.edl)) if it["first"] and it["index"] > 0]
    ref, dr = profile(Path(a.reference), a.windows, a.threshold), profile(Path(a.draft), a.windows, a.threshold, known)
    notes, score, scores = compare(ref, dr)
    save_json(a.out, {"score": score, "scores": scores, "reference": ref, "draft": dr,
                      "notes": [{"severity": s, "area": ar, "note": m} for s, ar, m in notes]})
    rows = [("length", "duration", "s"), ("cuts / 10 s", "cuts_per_10s", ""), ("median shot", "shot_median", "s"),
            ("90% shots under", "shot_p90", "s"), ("first cut", "first_cut", "s"), ("motion", "motion", ""),
            ("brightness", "brightness", ""), ("saturation", "saturation", "%"), ("loudness", "lufs", " LUFS")]
    print(f"{'':<17}{'reference':>12}{'draft':>12}")
    for label, k, unit in rows:
        f = lambda v: "-" if v is None else f"{v}{unit}"  # noqa: E731
        print(f"{label:<17}{f(ref[k]):>12}{f(dr[k]):>12}")
    print(f"\ncloseness {score}/100  (" + ", ".join(f"{k} {v}" for k, v in sorted(scores.items())) + ")")
    for s, ar, m in sorted(notes, key=lambda x: x[0] != "major"):
        print(f"  {'!' if s == 'major' else '-'} [{ar}] {m}")
    if not notes:
        print("  no clear gaps on these measures")
    if a.lut:
        import ai
        before, after = ai.fit_lut(a.reference, a.draft, a.lut, frames=8, strength=a.strength)
        print(f"colour: LUT -> {a.lut} (mean colour distance {before:.3f} -> {after:.3f}). Put \"lut\": \"{a.lut}\" "
              f"in the EDL (top level for the whole edit) and re-render; then re-run vs match")
    print(f"details -> {a.out}")


if __name__ == "__main__":
    main()
