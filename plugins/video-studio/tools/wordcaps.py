#!/usr/bin/env python3
"""Animated word-by-word captions, with the best engine on this machine.

  vs wordcaps work/transcript.json work/edl.json -o work/wordcaps --style highlight --aspect 9:16
  vs wordcaps ... --engine fframes --edl-out work/edl.caps.json      overlay rendered by the vs-fx sidecar
  vs wordcaps --status                                               which engines are available

Engines:
  ass      (always) libass styles burned in by `vs render --captions`: highlight, rise, glow, bold-pop, karaoke.
  fframes  (when the vs-fx sidecar is installed) word captions drawn with fframes into a transparent ProRes 4444
           overlay: exact font measuring, smooth per-word fills (highlight | word | reveal | karaoke). The overlay is
           added to the EDL's overlays (--edl-out), so the main render composites it.
--engine auto (default) uses fframes when vs-fx is found (VS_FX_BIN, PATH, or the plugin's sidecar build), else ass.
Both read the same word timings and the same caption-card rules as `vs captions`.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import ASPECTS, PRESETS, die, load_json, save_json, total_duration  # noqa: E402

HERE = Path(__file__).resolve().parent
ASS_STYLES = ("highlight", "rise", "glow", "bold-pop", "karaoke")
FF_MODES = {"highlight": "highlight", "word": "word", "reveal": "reveal", "karaoke": "karaoke", "rise": "reveal",
            "bold-pop": "word", "glow": "highlight"}


def vsfx_bin():
    for c in (os.environ.get("VS_FX_BIN"), shutil.which("vs-fx"),
              HERE.parent / "sidecar" / "vs-fx" / "target" / "release" / "vs-fx"):
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return str(c)
    return None


def find_font(family, fonts_dir=None):
    for d in [fonts_dir] if fonts_dir else []:
        for f in sorted(Path(d).glob("*.[ot]tf")):
            if family.lower().replace(" ", "") in f.stem.lower().replace("-", "").replace(" ", ""):
                return f
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", f"{family}:weight=200"], capture_output=True, text=True).stdout
        return Path(out) if out and Path(out).exists() else None
    except OSError:
        return None


def fframes_track(words, max_words, max_chars):
    import captions
    cues = []
    for c in captions.chunk(words, max_words, max_chars):
        ws = [{"text": w["w"].strip(), "start": round(w["s"], 3), "end": round(max(w["e"], w["s"] + 0.04), 3)}
              for w in c if w["w"].strip()]
        for a, b in zip(ws, ws[1:]):          # words must not overlap
            a["end"] = min(a["end"], b["start"])
            if a["end"] <= a["start"]:
                a["end"] = round(a["start"] + 0.001, 3)
        if ws:
            cues.append({"start": ws[0]["start"], "end": round(ws[-1]["end"] + 0.3, 3), "words": ws})
    for a, b in zip(cues, cues[1:]):
        a["end"] = min(a["end"], b["start"])
    return {"cues": cues}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript", nargs="?")
    ap.add_argument("edl", nargs="?")
    ap.add_argument("-o", "--out", help="output path without extension")
    ap.add_argument("--style", default="highlight", help="highlight | rise | glow | bold-pop | karaoke | word | reveal")
    ap.add_argument("--engine", choices=["auto", "ass", "fframes"], default="auto")
    ap.add_argument("--aspect", choices=list(ASPECTS), default="9:16")
    ap.add_argument("--preset")
    ap.add_argument("--font", default="Inter")
    ap.add_argument("--accent", default="#FFD400")
    ap.add_argument("--text-color", default="#FFFFFF")
    ap.add_argument("--max-words", type=int, default=4)
    ap.add_argument("--edl-out", help="fframes: write the EDL with the caption overlay added")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args()
    if a.status:
        b = vsfx_bin()
        print(f"ass      available ({', '.join(ASS_STYLES)})")
        print(f"fframes  {'available: ' + b if b else 'not installed (build plugins/video-studio/sidecar/vs-fx)'}")
        return
    if not (a.transcript and a.edl and a.out):
        die("usage: vs wordcaps <transcript> <edl> -o <out> [--style ...]")
    if a.preset:
        a.aspect = PRESETS[a.preset]["aspect"]
    engine = a.engine if a.engine != "auto" else ("fframes" if vsfx_bin() else "ass")
    if engine == "ass":
        style = a.style if a.style in ASS_STYLES else "highlight"
        cmd = [sys.executable, str(HERE / "captions.py"), a.transcript, a.edl, "-o", a.out, "--style", style,
               "--aspect", a.aspect, "--font", a.font, "--accent", a.accent, "--text-color", a.text_color,
               "--max-words", str(a.max_words)] + (["--preset", a.preset] if a.preset else [])
        p = subprocess.run(cmd)
        if p.returncode == 0:
            print(f"engine: ass ({style}). Render with: vs render {a.edl} --captions {a.out}.ass ...")
        sys.exit(p.returncode)
    b = vsfx_bin() or die("--engine fframes: the vs-fx sidecar is not installed (vs wordcaps --status)")
    import captions
    t = load_json(a.transcript)
    edl = load_json(a.edl)
    words = captions.remap(t["words"], edl, t["source"])
    W, H = ASPECTS[a.aspect]
    out = Path(a.out)
    media = out.parent / f"{out.name}_fx"
    media.mkdir(parents=True, exist_ok=True)
    W0, H0 = ASPECTS[a.aspect]
    save_json(media / "captions.json", fframes_track(words, a.max_words, 20 if H0 > W0 else 32))
    font = find_font(a.font, Path(a.edl).resolve().parent.parent / "assets" / "fonts")
    if font:
        shutil.copy(font, media / font.name)
    base = min(W, H)
    size = int(base * 0.075)
    box_h = int(size * 3.6)          # two lines with outline and line spacing
    vertical = H > W
    y = int(H * (0.62 if vertical else 0.74)) - box_h // 2
    spec = {"aspect": a.aspect, "duration": round(total_duration(edl), 3), "media": str(media.resolve()),
            "mode": FF_MODES.get(a.style, "highlight"), "font": a.font, "size": size, "weight": 800,
            "active": a.accent, "upcoming": a.text_color, "spoken": a.text_color, "outline": "#000000",
            "outline_width": max(base / 180, 3), "box": [int(W * 0.08), y, int(W * 0.84), box_h]}
    spec_path = media / "spec.json"
    save_json(spec_path, spec)
    (media / "spec.json").rename(out.parent / f"{out.name}_fx.spec.json")   # keep it out of the media folder
    spec_path = out.parent / f"{out.name}_fx.spec.json"
    video = out.with_suffix(".mov")
    env = {**os.environ, "VS_FX_SPEC": str(spec_path)}
    # fframes checks every caption fits, fonts and media are found, before a frame is rendered
    chk = subprocess.run([b, "inspect"], capture_output=True, text=True, env=env)
    errors = [ln for ln in (chk.stdout + chk.stderr).splitlines() if ln.startswith("Error")]
    if errors:
        die("vs-fx inspect found problems (nothing rendered):\n  " + "\n  ".join(errors[:5]))
    p = subprocess.run([b, "render", "-o", str(video.resolve())], env=env)
    if p.returncode != 0 or not video.exists():
        die(f"vs-fx render failed ({p.returncode}); the ass engine still works: --engine ass")
    print(f"engine: fframes ({spec['mode']}) -> {video}")
    if a.edl_out:
        ovs = [o for o in edl.get("overlays", []) if o.get("source") != "wordcaps"]
        ovs.append({"file": str(video), "start": 0, "end": spec["duration"], "source": "wordcaps"})
        save_json(a.edl_out, dict(edl, overlays=ovs))
        print(f"overlay added -> {a.edl_out}")
    else:
        print(json.dumps({"file": str(video), "start": 0, "end": spec["duration"]}) + "   <- add to the EDL's overlays")


if __name__ == "__main__":
    main()
