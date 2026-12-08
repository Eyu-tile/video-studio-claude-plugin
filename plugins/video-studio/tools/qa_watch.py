#!/usr/bin/env python3
"""Frame-by-frame fault watch: the picture faults blackdetect and freezedetect miss (needs numpy).

  vs qa watch out/final.mp4 [--json] [--from 10 --to 20]

One decode of the video to 64x36 RGB at full frame rate (colour counts: a blue frame among brown ones is as
bright, but still a jump), then per frame:
  stray frame     one frame unlike both neighbours, which match each other (a bad splice, a leftover frame)  FAIL
  black frame     1-3 black frames between picture (too short for blackdetect)                              FAIL
  white flash     1-3 frames much brighter than both sides, then back                                       WARN
  flicker         brightness going up and down every frame for 6+ frames                                    WARN
Fades are excused: a gradual change is never a fault. Exit code 1 on any FAIL. `vs qa` runs this too.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import fmt_ts, need, need_numpy, probe  # noqa: E402

W, H = 64, 36
STRAY_JUMP, STRAY_SAME = 28.0, 7.0      # mean abs difference (0-255) to both neighbours / between the neighbours
BLACK, LIT = 14.0, 40.0                 # mean luma of a black frame / of the picture around it
FLASH = 70.0                            # luma rise of a white flash over both sides
FLICKER_STEP, FLICKER_RUN = 12.0, 6


def frames(video, t0=None, t1=None):
    np = need_numpy()
    cmd = ["ffmpeg", "-v", "error", *(["-ss", f"{t0:.3f}"] if t0 else []), "-i", str(video),
           *(["-t", f"{t1 - (t0 or 0):.3f}"] if t1 else []), "-map", "0:v:0",
           "-vf", f"scale={W}:{H}:flags=area,format=rgb24", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (W * H * 3)
    return np.frombuffer(raw[:n * W * H * 3], dtype=np.uint8).reshape(n, H, W, 3).astype(np.float32)


def watch(video, t0=None, t1=None):
    """Findings [{level, kind, t, msg}] for the video (times on its own clock)."""
    np = need_numpy()
    fps = float(probe(str(video))["fps"] or 25.0)
    f = frames(video, t0, t1)
    base = t0 or 0.0
    out = []
    if len(f) < 3:
        return out
    mean = (f * np.array([0.299, 0.587, 0.114], dtype=np.float32)).sum(axis=3).mean(axis=(1, 2))   # luma
    diff = np.abs(f[1:] - f[:-1]).mean(axis=(1, 2, 3))        # diff[k] = |f[k+1] - f[k]|
    seen = set()

    def add(level, kind, k, msg):
        key = (kind, k // max(1, int(fps / 2)))
        if key not in seen:
            seen.add(key)
            out.append({"level": level, "kind": kind, "t": round(base + k / fps, 3), "msg": msg})

    for k in range(1, len(f) - 1):
        jump_in, jump_out = diff[k - 1], diff[k]
        around = float(np.abs(f[k + 1] - f[k - 1]).mean())
        if mean[k] < BLACK:
            continue   # reported below as a black frame
        if jump_in > STRAY_JUMP and jump_out > STRAY_JUMP and around < STRAY_SAME:
            add("FAIL", "stray-frame", k, f"frame {k} at {fmt_ts(base + k / fps)} is unlike both neighbours "
                                         f"(Δ {jump_in:.0f}/{jump_out:.0f}, neighbours Δ {around:.0f})")
    for k in range(1, len(f) - 1):
        for n in (1, 2, 3):
            if k + n >= len(f):
                break
            run_ = mean[k:k + n]
            before, after = mean[k - 1], mean[k + n]
            if run_.max() < BLACK and before > LIT and after > LIT:
                add("FAIL", "black-frame", k, f"{n} black frame(s) at {fmt_ts(base + k / fps)} between picture")
                break
            if run_.min() - max(before, after) > FLASH:
                add("WARN", "white-flash", k, f"{n}-frame white flash at {fmt_ts(base + k / fps)}")
                break
    steps = np.diff(mean)
    sign = np.sign(steps) * (np.abs(steps) > FLICKER_STEP)
    runlen = 0
    for k in range(1, len(sign)):
        runlen = runlen + 1 if sign[k] != 0 and sign[k] == -sign[k - 1] else 0
        if runlen == FLICKER_RUN:
            add("WARN", "flicker", k - FLICKER_RUN, f"brightness flicker from {fmt_ts(base + (k - FLICKER_RUN) / fps)}")
    return sorted(out, key=lambda x: x["t"])


def main():
    ap = argparse.ArgumentParser(prog="vs qa watch", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--from", dest="t0", type=float)
    ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(sys.argv[2:] if len(sys.argv) > 1 and sys.argv[1] == "watch" else None)
    need("ffmpeg")
    found = watch(a.video, a.t0, a.t1)
    if a.json:
        print(json.dumps(found, indent=1))
    else:
        for x in found:
            print(f"{x['level']:5} {x['kind']:12} {x['msg']}")
        print(f"watch: {len(found)} finding(s)" if found else "watch: PASS, no stray, black or flash frames")
    sys.exit(1 if any(x["level"] == "FAIL" for x in found) else 0)


if __name__ == "__main__":
    main()
