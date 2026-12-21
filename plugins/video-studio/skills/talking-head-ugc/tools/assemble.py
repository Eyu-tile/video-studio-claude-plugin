"""Assemble a talking-head ad from takes: jump cuts, script-true captions inside the Reels safe zone, -14 LUFS.

Usage:
  GEN=<folder with takes> SEG=<work folder> TAKES='[["T1",0,13.9],["T2",0,18.75],["T3",0,22.95]]' \
    python3 assemble.py <out.mp4>
Each take <name> needs <GEN>/<name>.mp4 and <GEN>/<name>_words.json (from words.py).
Optional:
  CAPTION_FIX='{"50": "fifty", "10": "Ten"}'   word replacements so captions match the script
  CAPTION_BOTTOM=1235   caption bottom edge in a 1080x1920 frame (safe zone: keep it <= 1250)
  FONTSDIR=/usr/share/fonts/opentype/inter   FONT="Inter SemiBold"   FONTSIZE=56
"""
import json, os, re, subprocess, sys

OUT = sys.argv[1]
G, S = os.environ["GEN"], os.environ["SEG"]
TAKES = json.loads(os.environ["TAKES"])
os.makedirs(S, exist_ok=True)
FIX = {"50,": "fifty,", "50": "fifty", "50.": "fifty.", "10": "Ten"}
FIX.update(json.loads(os.environ.get("CAPTION_FIX", "{}")))
BOTTOM = int(os.environ.get("CAPTION_BOTTOM", "1235"))
FONT = os.environ.get("FONT", "Inter SemiBold"); SIZE = os.environ.get("FONTSIZE", "56")
FONTSDIR = os.environ.get("FONTSDIR", "/usr/share/fonts/opentype/inter")
V = "-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30".split()
A = "-c:a aac -b:a 192k -ar 48000 -ac 2".split()
FIT = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,fps=30"

def run(args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)

parts, offs, t = [], [], 0.0
for name, a, b in TAKES:
    p = f"{S}/{name}.mp4"
    run(["-ss", str(a), "-i", f"{G}/{name}.mp4", "-t", str(b - a), "-vf", FIT,
         "-af", "loudnorm=I=-16:TP=-2:LRA=9,aresample=48000", *V, *A, p])
    parts.append(p); offs.append(t); t += b - a
open(f"{S}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
run(["-f", "concat", "-safe", "0", "-i", f"{S}/list.txt", "-c", "copy", f"{S}/raw.mp4"])

def ts(x):
    return f"0:{int(x // 60):02d}:{x % 60:05.2f}"

ev = []
for (name, a, b), off in zip(TAKES, offs):
    raw = []
    for s0, e0, w0 in json.load(open(f"{G}/{name}_words.json")):
        w0 = FIX.get(w0, w0)
        if w0 in ("press", "pressed") and raw and raw[-1][2].lower() == "cold":
            w0 = "-pressed"                                   # "cold press" -> "cold-pressed"
        if raw and (w0.startswith("-") or raw[-1][2].endswith("-")):
            raw[-1] = (raw[-1][0], e0, raw[-1][2] + w0)       # rejoin hyphenated words
        else:
            raw.append((s0, e0, w0))
    ws = [(s - a + off, e - a + off, w) for s, e, w in raw if a <= s < b]
    i = 0
    while i < len(ws):                                         # 1-4 words, <= 22 chars, break on punctuation/pauses
        chunk = [ws[i]]
        while (len(chunk) < 4 and i + len(chunk) < len(ws)
               and sum(len(c[2]) + 1 for c in chunk) + len(ws[i + len(chunk)][2]) <= 22
               and not chunk[-1][2].endswith((".", "?", ","))
               and ws[i + len(chunk)][0] - chunk[-1][1] < 0.3):
            chunk.append(ws[i + len(chunk)])
        st = chunk[0][0]
        nxt = ws[i + len(chunk)][0] if i + len(chunk) < len(ws) else chunk[-1][1] + 0.5
        en = min(max(chunk[-1][1] + 0.05, st + 0.35), nxt)
        txt = " ".join(c[2] for c in chunk).replace("{", "").replace("}", "")
        txt = re.sub(r"\bon to\b", "onto", txt)
        ev.append((st, en, txt))
        i += len(chunk)

# plain white, no outline, no shadow (the editor's rule); bottom edge at CAPTION_BOTTOM
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},{SIZE},&H00FFFFFF,&H00FFFFFF,&HFF000000,&HFF000000,0,0,0,0,100,100,0,0,1,0,0,2,80,80,{1920 - BOTTOM},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for st, en, txt in ev:
    ass += f"Dialogue: 0,{ts(st)},{ts(en)},Cap,,0,0,0,,{txt}\n"
open(f"{S}/subs.ass", "w").write(ass)
run(["-i", f"{S}/raw.mp4", "-vf", f"subtitles={S}/subs.ass:fontsdir={FONTSDIR}", *V,
     "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", *A, "-map_metadata", "-1", "-movflags", "+faststart", OUT])
print(json.dumps({"out": OUT, "total": round(t, 2), "offsets": [round(o, 2) for o in offs], "captions": len(ev)}))
