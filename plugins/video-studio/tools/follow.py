#!/usr/bin/env python3
"""Track an object you point at, and make the edit follow it (needs numpy; no OpenCV).

  vs follow work/edl.json --seg 3 --box 0.42,0.30,0.12,0.18 --at 12.4 --punch -o work/edl.follow.json
        push in on the object for that shot: the crop follows it (kf x / y)
  vs follow work/edl.json --seg 3 --box ... --at 12.4 --overlay 0 -o ...
        pin overlay 0 (a callout, arrow, sticker) to the object: its x / y follow it
  vs follow raw/a.mp4 --box ... --at 12.4 --from 10 --to 16 -o work/a.follow.json
        just the track (source seconds, centre x / y in 0..1, match score)

--box is x,y,w,h in 0..1 of the source frame at source time --at (the frame where the object is clearest).
Tracking runs forwards and backwards from there by matching the object's patch frame to frame (normalised
cross-correlation in a search window). Where the match score drops below --min-score the object is treated as
lost and the last good position is held. The forward track is checked by tracking back to the start: the drift
is printed, and over 5 % of the frame means the track is not trustworthy (pick a clearer --at or a tighter box).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import ASPECTS, PRESETS, die, load_json, need, need_numpy, probe, save_json, timeline  # noqa: E402

FPS, AW = 12.0, 320


def gray_frames(src, a, b):
    import ai
    f = ai.read_frames(src, a, b, FPS, AW)
    return f.astype("float32").mean(-1)


def ncc_search(np, frame, tmpl, cx, cy, radius):
    """Best match of tmpl around (cx, cy) in pixels: (x, y, score)."""
    th, tw = tmpl.shape
    H, W = frame.shape
    x0, y0 = int(max(0, cx - tw / 2 - radius)), int(max(0, cy - th / 2 - radius))
    x1, y1 = int(min(W, cx + tw / 2 + radius)), int(min(H, cy + th / 2 + radius))
    win = frame[y0:y1, x0:x1]
    if win.shape[0] < th or win.shape[1] < tw:
        return cx, cy, 0.0
    views = np.lib.stride_tricks.sliding_window_view(win, (th, tw))
    t = tmpl - tmpl.mean()
    tn = np.sqrt((t * t).sum()) + 1e-6
    v = views - views.mean(axis=(2, 3), keepdims=True)
    num = (v * t).sum(axis=(2, 3))
    den = np.sqrt((v * v).sum(axis=(2, 3))) * tn + 1e-6
    score = num / den
    j, i = np.unravel_index(int(np.argmax(score)), score.shape)
    return x0 + i + tw / 2, y0 + j + th / 2, float(score[j, i])


def run_track(np, frames, start, box, min_score):
    """Track from frame index `start` forwards and backwards. Returns [(x, y, score)] per frame (pixels)."""
    n, H, W = frames.shape
    # the patch is the box plus half its size around it: the object's edges against the background are what match
    bw, bh = max(8, int(box[2] * W * 1.6)), max(8, int(box[3] * H * 1.6))
    cx, cy = (box[0] + box[2] / 2) * W, (box[1] + box[3] / 2) * H
    y0, x0 = int(cy - bh / 2), int(cx - bw / 2)
    tmpl0 = frames[start, max(0, y0):max(0, y0) + bh, max(0, x0):max(0, x0) + bw].copy()
    radius = max(bw, bh) * 0.75
    out = [None] * n
    out[start] = (cx, cy, 1.0)
    for direction in (1, -1):
        px, py, tmpl = cx, cy, tmpl0
        k = start + direction
        while 0 <= k < n:
            x, y, s = ncc_search(np, frames[k], tmpl, px, py, radius)
            if s >= min_score:
                px, py = x, y
                # adapt slowly to the object's changing look, anchored to the first patch so it can't drift away
                yy, xx = int(py - bh / 2), int(px - bw / 2)
                cur = frames[k, max(0, yy):max(0, yy) + bh, max(0, xx):max(0, xx) + bw]
                if cur.shape == tmpl0.shape:
                    tmpl = 0.8 * tmpl + 0.2 * (0.5 * cur + 0.5 * tmpl0)
            out[k] = (px, py, s)
            k += direction
    return out


def track(src, a, b, at, box, min_score=0.5):
    """[[t_source, cx, cy, score]] (centre in 0..1) and the forward-backward drift (0..1 of the frame width)."""
    np = need_numpy()
    frames = gray_frames(src, a, b)
    if not len(frames):
        die(f"no frames in {src} {a:.2f}-{b:.2f}")
    n, H, W = frames.shape
    start = int(round((min(max(at, a), b) - a) * FPS))
    start = min(max(start, 0), n - 1)
    pts = run_track(np, frames, start, box, min_score)
    # forward-backward check: track the last frame's patch back to the start frame
    last = n - 1 if start < n - 1 else 0
    lx, ly, _ = pts[last]
    bw, bh = box[2], box[3]
    back = run_track(np, frames, last, (lx / W - bw / 2, ly / H - bh / 2, bw, bh), min_score)
    drift = float(np.hypot(back[start][0] - pts[start][0], back[start][1] - pts[start][1]) / W)
    xs = np.array([p[0] for p in pts]) / W
    ys = np.array([p[1] for p in pts]) / H
    k = np.ones(3) / 3
    if n >= 3:
        xs = np.convolve(np.pad(xs, 1, mode="edge"), k, mode="valid")
        ys = np.convolve(np.pad(ys, 1, mode="edge"), k, mode="valid")
    return [[round(a + i / FPS, 3), round(float(xs[i]), 4), round(float(ys[i]), 4), round(pts[i][2], 3)]
            for i in range(n)], drift


def thin(points, tol=0.004):
    keep = [points[0]]
    for i in range(1, len(points) - 1):
        a, b, c = keep[-1], points[i], points[i + 1]
        if c[0] == a[0]:
            continue
        u = (b[0] - a[0]) / (c[0] - a[0])
        if abs(a[1] + (c[1] - a[1]) * u - b[1]) > tol:
            keep.append(b)
    keep.append(points[-1])
    return keep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="an EDL (with --seg) or a video")
    ap.add_argument("--box", required=True, help="x,y,w,h in 0..1 of the source frame")
    ap.add_argument("--at", type=float, required=True, help="source time (s) where --box is drawn")
    ap.add_argument("--seg", type=int, help="EDL shot number (1-based, as in the cut list)")
    ap.add_argument("--from", dest="t0", type=float)
    ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--punch", action="store_true", help="follow the object with the crop (kf x/y)")
    ap.add_argument("--zoom", type=float, default=1.35, help="push-in for --punch (default 1.35)")
    ap.add_argument("--overlay", type=int, help="pin this overlay (index in the EDL's overlays) to the object")
    ap.add_argument("--offset", default="0,0", help="overlay offset from the object's centre, px: dx,dy")
    ap.add_argument("--aspect", choices=list(ASPECTS), help="the render's --aspect (default: the first shot's size)")
    ap.add_argument("--preset", choices=list(PRESETS), help="the render's --preset (sets the aspect)")
    ap.add_argument("--min-score", type=float, default=0.5)
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    need("ffmpeg")
    box = [float(x) for x in a.box.split(",")]
    if len(box) != 4 or not all(0 <= v <= 1 for v in box):
        die("--box is x,y,w,h, each 0..1")
    if not a.input.endswith(".json"):
        info = probe(a.input)
        t0, t1 = a.t0 if a.t0 is not None else max(0, a.at - 3), a.t1 if a.t1 is not None else min(info["duration"], a.at + 3)
        pts, drift = track(a.input, t0, t1, a.at, box, a.min_score)
        save_json(a.out, {"src": a.input, "box": box, "at": a.at, "points": pts, "drift": round(drift, 4)})
        print(f"tracked {len(pts)} frames, forward-backward drift {drift * 100:.1f}% -> {a.out}")
        return
    edl = load_json(a.input)
    if a.seg is None:
        die("--seg <shot number> is required with an EDL")
    tl = timeline(edl)
    aspect = a.aspect or (PRESETS[a.preset]["aspect"] if a.preset else None)
    if aspect:
        W, H = ASPECTS[aspect]
    else:   # like vs render: the first shot's size
        f0 = probe(tl[0]["src"])
        W, H = f0["width"] - f0["width"] % 2, f0["height"] - f0["height"] % 2
    it = next((x for x in tl if x["index"] == a.seg - 1), None) or die(f"no shot {a.seg}")
    seg, src = it["seg"], it["src"]
    pts, drift = track(src, it["start"], it["end"], a.at, box, a.min_score)
    speed = float(seg.get("speed") or 1)
    lost = sum(1 for p in pts if p[3] < a.min_score)
    if a.punch:
        import ai
        info = probe(src)
        z = float(a.zoom)
        xs = [[round((p[0] - it["start"]) / speed, 3), round(ai.crop_pos(p[1], info["width"], info["height"], W, H, z), 4)]
              for p in pts]
        ys = [[round((p[0] - it["start"]) / speed, 3), min(1.0, max(0.0, round(p[2], 4)))] for p in pts]
        kf = dict(seg.get("kf") or {})
        kf["x"] = [p + ["linear"] for p in thin(xs)]
        kf["y"] = [p + ["linear"] for p in thin(ys)]
        kf["zoom"] = [[0, z]]
        seg["kf"] = kf
    if a.overlay is not None:
        ovs = edl.get("overlays", [])
        if not 0 <= a.overlay < len(ovs):
            die(f"no overlay {a.overlay} (the EDL has {len(ovs)})")
        ov = ovs[a.overlay]
        info = probe(src)
        z0 = float(seg.get("zoom", 1.0))
        fx, fy = seg.get("focus", [edl.get("reframe", 0.5), 0.5])
        sc = max(W / info["width"], H / info["height"]) * z0
        iw, ih = info["width"] * sc, info["height"] * sc
        dx, dy = (float(v) for v in a.offset.split(","))
        ow = float(ov.get("w", 200))
        xk, yk = [], []
        for p in pts:
            t_out = it["out_start"] + (p[0] - it["start"]) / speed - float(ov["start"])
            if t_out < 0 or t_out > float(ov["end"]) - float(ov["start"]):
                continue
            x = p[1] * iw - (iw - W) * fx - ow / 2 + dx
            y = p[2] * ih - (ih - H) * fy - ow / 2 + dy
            xk.append([round(t_out, 3), round(x, 1)])
            yk.append([round(t_out, 3), round(y, 1)])
        if not xk:
            die("the overlay's time range does not overlap the tracked shot")
        ov["kf"] = dict(ov.get("kf") or {}, x=[p + ["linear"] for p in thin(xk, 2.0)],
                        y=[p + ["linear"] for p in thin(yk, 2.0)])
        ov.setdefault("w", int(ow))
    save_json(a.out, edl)
    warn = "  NOT trustworthy: pick a clearer --at or a tighter --box" if drift > 0.05 else ""
    print(f"shot {a.seg}: tracked {len(pts)} frames, {lost} lost, forward-backward drift {drift * 100:.1f}%{warn}"
          f" -> {a.out}")


if __name__ == "__main__":
    main()
