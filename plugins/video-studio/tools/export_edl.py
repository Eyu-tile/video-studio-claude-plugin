#!/usr/bin/env python3
"""Export an EDL json to formats an NLE can open, for finishing in
Premiere Pro, DaVinci Resolve or Final Cut Pro.

  .edl   CMX3600 (Premiere, Resolve, Avid; File > Import > EDL)
  .fcpxml  FCPXML 1.10 (Final Cut Pro, Resolve; File > Import > XML)
  .xml     Premiere / Resolve XML (xmeml v4; Premiere: File > Import)                       --formats xml
  .otio    OpenTimelineIO (Resolve 18+, Nuke Studio, Hiero, any OTIO tool)                     --formats otio
  _capcut/ a CapCut draft folder: copy it into CapCut's drafts folder and it opens there    --formats capcut
           (clips, speed and the music bed; captions and texts are not carried over)

Usage:
  vs export work/edl.json -o out/rough_cut --fps 30
  vs export work/edl.json -o out/rough_cut --formats edl,fcpxml,xml,otio,capcut --aspect 9:16
"""
import argparse
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import ASPECTS, die, edl_segments, load_json, probe  # noqa: E402


def tc(t, fps):
    f = int(round(t * fps))
    fr = int(round(fps))
    h, f = divmod(f, 3600 * fr)
    m, f = divmod(f, 60 * fr)
    s, f = divmod(f, fr)
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edl")
    ap.add_argument("-o", "--out", required=True, help="output path without extension")
    ap.add_argument("--fps", type=float, help="timeline fps (default: first source)")
    ap.add_argument("--title", default="Claude rough cut")
    ap.add_argument("--formats", default="edl,fcpxml", help="comma list of edl, fcpxml, xml, otio, capcut")
    ap.add_argument("--aspect", choices=list(ASPECTS), help="sequence frame (default: the first source's size)")
    args = ap.parse_args()
    formats = {f.strip() for f in args.formats.split(",") if f.strip()}
    bad = formats - {"edl", "fcpxml", "xml", "otio", "capcut"}
    if bad:
        die(f"unknown format(s): {', '.join(sorted(bad))}")

    edl = load_json(args.edl)
    segs = list(edl_segments(edl))
    srcs = list(dict.fromkeys(s for s, *_ in segs))
    probes = {s: probe(s) for s in srcs}
    fps = args.fps or probes[srcs[0]]["fps"] or 30
    fr = int(round(fps))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    # The cuts on the render's own timeline (speed changes and ramps included, so every later clip lands where the
    # render has it). Both formats here are cuts only: a transition becomes a cut where the incoming shot starts.
    import nle_export
    events = []
    for src, s0, s1, r0, r1, sp, name, _m in nle_export._clips(edl, fps):
        if events and events[-1]["r1"] > r0:
            e = events[-1]
            e["r1"] = r0
            e["s1"] = e["s0"] + int(round((r0 - e["r0"]) * e["sp"]))
        events.append({"src": src, "s0": s0, "s1": s1, "r0": r0, "r1": r1, "sp": sp, "name": name})
    events = [e for e in events if e["r1"] > e["r0"]]

    def tcf(f):
        return tc(f / fr, fr)

    # CMX3600 (a speed change is an M2 line: the clip's rate in frames per second)
    lines = [f"TITLE: {args.title}", "FCM: NON-DROP FRAME", ""]
    for i, e in enumerate(events, 1):
        reel = f"AX{srcs.index(e['src']) + 1:02d}"[:8]
        lines.append(f"{i:03d}  {reel:<8} AA/V  C        {tcf(e['s0'])} {tcf(e['s1'])} {tcf(e['r0'])} {tcf(e['r1'])}")
        if abs(e["sp"] - 1.0) > 1e-6:
            lines.append(f"M2   {reel:<8}       {e['sp'] * fr:05.1f}                {tcf(e['s0'])}")
        lines.append(f"* FROM CLIP NAME: {Path(e['src']).name}")
        lines.append("")
    if "edl" in formats:
        out.with_suffix(".edl").write_text("\n".join(lines), encoding="utf-8")

    # FCPXML: rational times in frames of the timeline rate (29.97 is 1001/30000 s a frame).
    ntsc = abs(fps - fr) > 0.01

    def rf(f):
        return f"{int(round(f)) * 1001}/{fr * 1000}s" if ntsc else f"{int(round(f)) * 100}/{fr * 100}s"

    def rt(t):
        return rf(t * fps)

    p0 = probes[srcs[0]]
    res = [f'<format id="r0" name="FFVideoFormat{p0["height"]}p{round(fps * 100) if ntsc else fr}" frameDuration="{rf(1)}" '
           f'width="{p0["width"]}" height="{p0["height"]}"/>']
    for k, s in enumerate(srcs, 1):
        uri = Path(s).resolve().as_uri()
        res.append(f'<asset id="a{k}" name={quoteattr(Path(s).name)} start="0s" duration="{rt(probes[s]["duration"])}" '
                   f'hasVideo="1" hasAudio="{1 if probes[s]["has_audio"] else 0}" format="r0">'
                   f'<media-rep kind="original-media" src={quoteattr(uri)}/></asset>')
    clips, rec = [], 0
    for e in events:
        if e["r0"] > rec:
            clips.append(f'<gap name="Gap" offset="{rf(rec)}" duration="{rf(e["r0"] - rec)}"/>')
        name = quoteattr(e["name"])
        ref = f'a{srcs.index(e["src"]) + 1}'
        if abs(e["sp"] - 1.0) <= 1e-6:
            clips.append(f'<asset-clip ref="{ref}" name={name} offset="{rf(e["r0"])}" '
                         f'start="{rf(e["s0"])}" duration="{rf(e["r1"] - e["r0"])}" tcFormat="NDF"/>')
        else:   # retimed: the clip's local time runs at 1/speed of the media's (timeMap: local time -> media time)
            mdur = max(probes[e["src"]]["duration"] * fr, e["s1"])
            clips.append(f'<asset-clip ref="{ref}" name={name} offset="{rf(e["r0"])}" '
                         f'start="{rf(e["s0"] / e["sp"])}" duration="{rf(e["r1"] - e["r0"])}" tcFormat="NDF">'
                         f'<timeMap><timept time="0s" value="0s" interp="linear"/>'
                         f'<timept time="{rf(mdur / e["sp"])}" value="{rf(mdur)}" interp="linear"/></timeMap>'
                         f'</asset-clip>')
        rec = e["r1"]
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.10">
  <resources>
    {chr(10).join('    ' + r for r in res).strip()}
  </resources>
  <library>
    <event name={quoteattr(args.title)}>
      <project name={quoteattr(args.title)}>
        <sequence format="r0" duration="{rf(rec)}" tcStart="0s" tcFormat="NDF">
          <spine>
            {chr(10).join('            ' + c for c in clips).strip()}
          </spine>
        </sequence>
      </project>
    </event>
  </library>
</fcpxml>
"""
    made = []
    if "edl" in formats:
        made.append(out.with_suffix(".edl"))
    if "fcpxml" in formats:
        out.with_suffix(".fcpxml").write_text(xml, encoding="utf-8")
        made.append(out.with_suffix(".fcpxml"))
    W, H = ASPECTS[args.aspect] if args.aspect else (p0["width"], p0["height"])
    import nle_export
    made += nle_export.write_all(edl, out, fps, args.title, formats, W, H)
    print(f"{len(segs)} events -> {', '.join(str(m) for m in made)}")


if __name__ == "__main__":
    main()
