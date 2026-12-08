#!/usr/bin/env python3
"""Speaker-following vertical reframe for podcasts and interviews: frame whoever is talking, split when two talk.

  vs reframe work/edl.json --aspect 9:16 -o work/edl.vertical.json
  vs reframe work/edl.json --aspect 9:16 -o ... --hold 1.5 --no-split
  vs reframe ... --faces work/faces.json        use face boxes from a file instead of detecting them

For every shot of a wide recording: faces are found (OpenCV when installed, `vs setup --ai`; else give --faces),
grouped into people by position, and each person's mouth area is watched for movement. The shot is then cut
into pieces that frame the person speaking (a cover crop centred on their face); while two or more people speak
together for --hold seconds or more, the piece becomes a split-screen with one panel per speaker (`"split"` in
the EDL, rendered stacked top to bottom). No switch happens faster than --hold seconds, so the framing never
twitches on a laugh or a cough. Shots with one face are simply centred on it; shots with none are left alone.

--faces JSON: {"<source path>": [[t, x, y, w, h], ...]} with t in source seconds and boxes in 0..1 of the frame.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import ASPECTS, PRESETS, die, is_image, load_json, need, need_numpy, probe, save_json  # noqa: E402

FPS, AW = 8.0, 320


def detect_faces(frames):
    """[[(x, y, w, h) normalised], ...] per frame with OpenCV (YuNet when its model is present, else Haar)."""
    import cv2
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    out = []
    for f in frames:
        g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        H, W = g.shape
        faces = casc.detectMultiScale(g, 1.1, 5, minSize=(max(W // 24, 12),) * 2)
        out.append([(x / W, y / H, w / W, h / H) for x, y, w, h in faces])
    return out


def faces_from_file(boxes, times):
    """Boxes for each sampled time from a --faces list [[t, x, y, w, h], ...] (nearest sample within 0.3 s)."""
    out = []
    for t in times:
        out.append([tuple(b[1:5]) for b in boxes if abs(b[0] - t) <= 0.3 / 2 + 1e-6] or [])
    return out


def people(per_frame, min_presence=0.3, join=0.12):
    """Group detections into people by centre x: [{"cx", "cy", "box": (x, y, w, h)}] sorted left to right."""
    tracks = []
    for dets in per_frame:
        for (x, y, w, h) in dets:
            cx = x + w / 2
            best = min(tracks, key=lambda tr: abs(tr["xs"][-1] - cx), default=None)
            if best is not None and abs(best["xs"][-1] - cx) < join:
                best["xs"].append(cx)
                best["boxes"].append((x, y, w, h))
            else:
                tracks.append({"xs": [cx], "boxes": [(x, y, w, h)]})
    n = max(1, len(per_frame))
    keep = []
    for tr in tracks:
        if len(tr["boxes"]) / n < min_presence:
            continue
        bs = sorted(tr["boxes"], key=lambda b: b[0])
        x, y, w, h = bs[len(bs) // 2]
        keep.append({"cx": x + w / 2, "cy": y + h / 2, "box": (x, y, w, h)})
    return sorted(keep, key=lambda p: p["cx"])


def mouth_activity(frames, person):
    """Per-frame movement in the lower half of the person's face box (talking moves the mouth and jaw)."""
    np = need_numpy()
    H, W = frames.shape[1:3]
    x, y, w, h = person["box"]
    x0, x1 = int(max(0, x * W)), int(min(W, (x + w) * W))
    y0, y1 = int(max(0, (y + h * 0.55) * H)), int(min(H, (y + h * 1.05) * H))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return np.zeros(len(frames))
    reg = frames[:, y0:y1, x0:x1].astype(np.float32).mean(-1)
    d = np.abs(np.diff(reg, axis=0)).mean(axis=(1, 2))
    return np.concatenate([[d[0] if len(d) else 0.0], d])


def speaker_runs(acts, hold, fps=FPS, split=True):
    """[(t0, t1, [person indices])] from per-person activity: who speaks, in runs of at least `hold` seconds."""
    np = need_numpy()
    n = len(acts[0])
    win = max(1, int(round(fps * 0.5)))
    labels = []
    for a in range(0, n, win):
        lv = [float(act[a:a + win].mean()) for act in acts]
        # a person's resting level: their quietest fifth (the median is high for someone who talks most of the time)
        floor = [float(np.percentile(act, 20)) + 1e-6 for act in acts]
        talking = [i for i, (v, f) in enumerate(zip(lv, floor)) if v > max(2.0 * f, 1.0)]
        if len(talking) > 1 and not split:
            talking = [max(talking, key=lambda i: lv[i])]
        if len(talking) > 1:
            top = sorted(talking, key=lambda i: -lv[i])
            if lv[top[1]] < 0.5 * lv[top[0]]:     # one clearly louder mover: that one speaks
                talking = [top[0]]
        labels.append(tuple(sorted(talking)) if talking else None)
    # fill silences with the previous speaker, then merge runs shorter than `hold` into the one before
    cur = next((x for x in labels if x), (0,))
    filled = []
    for x in labels:
        cur = x or cur
        filled.append(cur)
    runs = []
    for k, lab in enumerate(filled):
        t0, t1 = k * win / fps, min(n, (k + 1) * win) / fps
        if runs and runs[-1][2] == lab:
            runs[-1][1] = t1
        else:
            runs.append([t0, t1, lab])
    merged = []
    for r in runs:
        if merged and (r[1] - r[0] < hold or merged[-1][1] - merged[-1][0] < hold) and merged[-1][2] != r[2]:
            longer = r if r[1] - r[0] > merged[-1][1] - merged[-1][0] else merged[-1]
            merged[-1] = [merged[-1][0], r[1], longer[2]]
        elif merged and merged[-1][2] == r[2]:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    return [(a, b, list(lab)) for a, b, lab in merged]


def crop_x(cx, sw, sh, W, H, zoom=1.0):
    scale = max(W / sw, H / sh) * zoom
    iw = sw * scale
    if iw <= W + 1:
        return 0.5
    return round(min(max((cx * iw - W / 2) / (iw - W), 0.0), 1.0), 3)


def crop_y(cy, sw, sh, W, H, zoom=1.0):
    scale = max(W / sw, H / sh) * zoom
    ih = sh * scale
    if ih <= H + 1:
        return 0.5
    # eyes a third from the top of the panel
    return round(min(max((cy * ih - H / 3) / (ih - H), 0.0), 1.0), 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edl")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--aspect", default="9:16", choices=list(ASPECTS))
    ap.add_argument("--preset", help="platform preset (sets --aspect)")
    ap.add_argument("--hold", type=float, default=1.2, help="shortest time on one framing (s)")
    ap.add_argument("--no-split", action="store_true", help="never split-screen: frame the most active speaker")
    ap.add_argument("--faces", help="face boxes JSON instead of detection (see above)")
    a = ap.parse_args()
    need("ffmpeg")
    need_numpy()
    import ai
    if a.preset:
        a.aspect = PRESETS[a.preset]["aspect"]
    W, H = ASPECTS[a.aspect]
    edl = load_json(a.edl)
    given = load_json(a.faces) if a.faces else None
    if not given and importlib.util.find_spec("cv2") is None:
        die("face detection needs OpenCV (vs setup --ai), or pass --faces")
    out, report = [], []
    for k, seg in enumerate(edl.get("segments", [])):
        src = seg.get("src") or edl.get("source")
        if not src or is_image(src) or "start" not in seg or seg.get("split"):
            out.append(seg)
            continue
        s0, s1 = float(seg["start"]), float(seg["end"])
        info = probe(src)
        sw, sh = info["width"], info["height"]
        frames = ai.read_frames(src, s0, s1, FPS, AW)
        times = [s0 + i / FPS for i in range(len(frames))]
        if given is not None:
            key = next((x for x in given if Path(x).resolve() == Path(src).resolve()), None)
            dets = faces_from_file(given.get(key, []), times)
        else:
            dets = detect_faces(frames)
        ppl = people(dets)
        z = float(seg.get("zoom", 1.0))
        if not ppl:
            out.append(seg)
            report.append(f"shot {k + 1}: no face, left as is")
            continue
        if len(ppl) == 1:
            p = ppl[0]
            out.append(dict(seg, focus=[crop_x(p["cx"], sw, sh, W, H, z), crop_y(p["cy"], sw, sh, W, H, z)]))
            report.append(f"shot {k + 1}: one face, centred")
            continue
        acts = [mouth_activity(frames, p) for p in ppl]
        runs = speaker_runs(acts, a.hold, split=not a.no_split)
        n_hp = 2
        for j, (t0, t1, who) in enumerate(runs):
            piece = {x: v for x, v in seg.items() if x not in ("words", "text", "focus", "kf")}
            piece["start"], piece["end"] = round(s0 + t0, 3), round(min(s1, s0 + t1), 3)
            if piece["end"] - piece["start"] < 0.05:
                continue
            if j:
                piece.pop("transition_in", None)
            if len(who) > 1:
                n_hp = min(4, len(who))
                ph = H // n_hp
                zs = max(z, 1.3)          # panels are short: push in so each face fills its panel
                piece["zoom"] = zs
                piece["split"] = [[crop_x(ppl[i]["cx"], sw, sh, W, ph, zs), crop_y(ppl[i]["cy"], sw, sh, W, ph, zs)]
                                  for i in who[:4]]
            else:
                p = ppl[who[0]]
                piece["focus"] = [crop_x(p["cx"], sw, sh, W, H, z), crop_y(p["cy"], sw, sh, W, H, z)]
            out.append(piece)
        report.append(f"shot {k + 1}: {len(ppl)} people, {len(runs)} framing(s): " +
                      ", ".join(f"{t1 - t0:.1f}s " + ("split " + "+".join(str(i + 1) for i in w) if len(w) > 1
                                                       else f"person {w[0] + 1}") for t0, t1, w in runs))
    save_json(a.out, dict(edl, segments=out))
    for r in report:
        print(r)
    print(f"-> {a.out} (render with --aspect {a.aspect})")


if __name__ == "__main__":
    main()
