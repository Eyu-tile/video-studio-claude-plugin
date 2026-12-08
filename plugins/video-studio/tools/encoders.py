#!/usr/bin/env python3
"""Hardware video encoders: find the ones that really work on this machine, map quality, fall back to x264.

  vs encoders                 list encoders: which work here, which one `--hw auto` picks for h264 / h265
  vs encoders --refresh       probe again (after a driver or ffmpeg update)
  vs encoders --json

Each candidate is tested once (10 frames of testsrc2) and the result is cached per ffmpeg build in
~/.cache/video-studio/encoders.json. An encoder that is compiled in but has no device behind it (NVENC without an
NVIDIA GPU, QSV without an Intel iGPU) fails the probe and is skipped. `vs render --hw auto` uses the first working
one; if it still fails mid-render, the render is retried on x264 and the encoder is marked broken for this build.

Quality mapping from x264 CRF (measured for VideoToolbox; approximate for NVENC/QSV/AMF):
  VideoToolbox -q:v   CRF 23 -> 64, 18 -> 72, 14 -> 82
  NVENC               -rc vbr -cq <crf+1> -b:v 0 (preset p5)
  QSV                 -global_quality <crf+1>
  AMF                 -rc cqp -qp_i/-qp_p <crf+1>
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die  # noqa: E402

CACHE = Path(os.environ.get("VS_ENCODER_CACHE", Path.home() / ".cache" / "video-studio" / "encoders.json"))
FAMILIES = {
    "Darwin": ["videotoolbox"],
    "Linux": ["nvenc", "qsv"],
    "Windows": ["nvenc", "qsv", "amf"],
}
CODEC_PREFIX = {"h264": "h264", "h265": "hevc"}


def candidates(codec):
    """Encoder names to try for codec h264/h265, best first. VS_HW_CANDIDATES overrides (tests, odd setups)."""
    env = os.environ.get("VS_HW_CANDIDATES")
    if env is not None:
        return [c for c in env.split(",") if c]
    pre = CODEC_PREFIX.get(codec)
    if not pre:
        return []
    return [f"{pre}_{fam}" for fam in FAMILIES.get(platform.system(), [])]


def _ffmpeg_id():
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-version"], capture_output=True, text=True).stdout
    except OSError:
        return "none"
    return (out.splitlines() or ["?"])[0][:120] + " " + platform.system() + " " + platform.machine()


def _load():
    try:
        data = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}
    return data if data.get("ffmpeg") == _ffmpeg_id() else {}


def _save(data):
    data["ffmpeg"] = _ffmpeg_id()
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(data, indent=1))
    except OSError:
        pass


def compiled():
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    except OSError:
        return set()
    return {ln.split()[1] for ln in out.splitlines() if len(ln.split()) > 1 and ln.startswith(" V")}


def quality_args(name, crf):
    """Constant-quality settings for encoder `name` that look like x264 at `crf`."""
    crf = int(crf)
    if "videotoolbox" in name:
        # piecewise-linear through the measured points (23, 64), (18, 72), (14, 82)
        if crf >= 18:
            q = 72 - (crf - 18) * 1.6
        else:
            q = 72 + (18 - crf) * 2.5
        return ["-q:v", str(int(max(1, min(100, round(q))))), "-allow_sw", "0"]
    if "nvenc" in name:
        return ["-preset", "p5", "-rc", "vbr", "-cq", str(min(51, crf + 1)), "-b:v", "0"]
    if "qsv" in name:
        return ["-global_quality", str(min(51, crf + 1))]
    if "amf" in name:
        return ["-rc", "cqp", "-qp_i", str(min(51, crf + 1)), "-qp_p", str(min(51, crf + 1))]
    return ["-crf", str(crf)]


def probe_one(name, timeout=30):
    """Encode 10 frames with `name`. Returns (ok, seconds, error)."""
    t0 = time.time()
    cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=30:d=0.34",
           "-frames:v", "10", "-pix_fmt", "yuv420p", "-c:v", name, *quality_args(name, 18), "-f", "null", "-"]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, timeout, "timed out (a hung driver?)"
    except OSError as e:
        return False, 0.0, str(e)
    lines = [ln.split("] ", 1)[-1] for ln in (p.stderr or "").strip().splitlines()]
    useful = [ln for ln in lines if not ln.startswith(("Nothing was written", "Error while", "Conversion failed"))]
    err = (useful or lines or [""])[0][:160]
    return p.returncode == 0, round(time.time() - t0, 2), (err if p.returncode else "")


def status(refresh=False):
    """{encoder: {"ok": bool, "error": str, "broken": bool}} for every candidate of h264 and h265."""
    data = {} if refresh else _load()
    known = data.get("encoders", {})
    have = compiled()
    assume = os.environ.get("VS_HW_ASSUME_OK") == "1"
    changed = False
    for codec in ("h264", "h265"):
        for name in candidates(codec):
            if name in known:
                continue
            if name not in have:
                known[name] = {"ok": False, "error": "not in this ffmpeg build"}
            elif assume:
                known[name] = {"ok": True, "error": ""}
            else:
                ok, secs, err = probe_one(name)
                known[name] = {"ok": ok, "error": err, "probe_s": secs}
            changed = True
    if changed or refresh:
        data["encoders"] = known
        _save(data)
    return known


def pick(codec, mode="auto"):
    """Encoder name for codec with --hw mode: 'off' -> None; 'auto'/'on' -> first working candidate or None."""
    if mode == "off" or codec not in CODEC_PREFIX:
        return None
    st = status()
    for name in candidates(codec):
        s = st.get(name, {})
        if s.get("ok") and not s.get("broken"):
            return name
    return None


def mark_broken(name, error):
    data = _load()
    enc = data.setdefault("encoders", {})
    enc[name] = dict(enc.get(name, {}), ok=False, broken=True, error=(error or "failed during a render")[-300:])
    _save(data)


def encoder_args(name, crf, pixfmt, codec):
    """Video encoder args for hardware encoder `name` (the x264/x265 path stays in render.py)."""
    args = ["-c:v", name, *quality_args(name, crf), "-pix_fmt", "nv12" if "qsv" in name and pixfmt == "yuv420p" else pixfmt]
    if codec == "h265":
        args += ["-tag:v", "hvc1"]
    return args + ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true", help="probe every candidate again")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not compiled():
        die("ffmpeg not found")
    st = status(refresh=a.refresh)
    picks = {c: pick(c) for c in ("h264", "h265")}
    if a.json:
        print(json.dumps({"encoders": st, "auto": picks}, indent=1))
        return
    names = [n for c in ("h264", "h265") for n in candidates(c)]
    if not names:
        print(f"no hardware encoder candidates for {platform.system()}; renders use x264/x265")
    for n in names:
        s = st.get(n, {})
        mark = "ok    " if s.get("ok") else ("broken" if s.get("broken") else "no    ")
        print(f"{mark} {n:18s} {s.get('error', '')}")
    for c, n in picks.items():
        print(f"--hw auto for {c}: {n or ('x264' if c == 'h264' else 'x265') + ' (software)'}")


if __name__ == "__main__":
    main()
