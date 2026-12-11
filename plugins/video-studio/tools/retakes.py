#!/usr/bin/env python3
"""Find retakes in a talking-head recording: the same line said again, and false starts.

  vs retakes work/transcript.json                         list retake groups (writes work/retakes.json)
  vs retakes work/transcript.json --apply work/edl.json -o work/edl.retakes.json
                                                          cut the earlier takes out of the EDL's segments
  vs retakes ... --window 45 --min-sim 0.6 --json

How it works: the transcript is split into sentences (end punctuation or a pause of 0.7 s). A later sentence
within --window seconds that says nearly the same words (sequence similarity >= --min-sim), or that starts with
the words of a short abandoned sentence (a false start), joins the same group. Groups are merged transitively.

The take kept is the LAST complete one (speakers usually get it right last). Groups whose takes differ in
numbers, negations or names ("20 % off" vs "30 % off", "it is" vs "it isn't") are flagged DIFFERS and never
cut automatically: those are content choices for the person, not retakes.
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import HARD_FILLERS, die, fmt_ts, load_json, norm_word, save_json  # noqa: E402

NEGATIONS = {"not", "no", "never", "nothing", "none", "nobody", "neither", "nor", "cannot", "without"}
NUMBER_WORDS = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                "twelve", "fifteen", "twenty", "thirty", "forty", "fifty", "hundred", "thousand", "million",
                "half", "double", "percent"}
END = re.compile(r"[.!?]+[\"')\]]*$")


def sentences(words, pause=0.7):
    out, cur = [], []
    for i, w in enumerate(words):
        if cur and w["s"] - words[cur[-1]]["e"] >= pause:
            out.append(cur)
            cur = []
        cur.append(i)
        if END.search(w["w"].strip()):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def tokens(words, idx):
    return [t for t in (norm_word(words[i]["w"]) for i in idx) if t and t not in HARD_FILLERS]


def facts(words, idx):
    """Numbers, negations and names in a sentence: what must agree for two takes to be the same line."""
    nums, negs, names = set(), set(), set()
    for k, i in enumerate(idx):
        raw = words[i]["w"].strip()
        t = norm_word(raw)
        if re.search(r"\d", raw) or t in NUMBER_WORDS:
            nums.add(re.sub(r"[^\d.%]", "", raw) or t)
        if t in NEGATIONS or t.endswith("n't"):
            negs.add("neg")
        core = raw.strip(".,!?;:\"'()[]")
        if k > 0 and core[:1].isupper() and core.lower() != "i" and not core.isupper():
            names.add(core.lower())
    return {"numbers": nums, "negation": negs, "names": names}


def similar(a, b):
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def is_false_start(a, b):
    """a is a short abandoned start of b: its words begin b."""
    if len(a) < 2 or len(a) >= len(b):
        return False
    return similar(a, b[:len(a)]) >= 0.8


class UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(b)] = self.find(a)


def find_groups(words, window=45.0, min_sim=0.6, lookahead=6):
    sents = sentences(words)
    toks = [tokens(words, s) for s in sents]
    uf = UF(len(sents))
    why = {}
    for i in range(len(sents)):
        for j in range(i + 1, min(len(sents), i + 1 + lookahead)):
            if words[sents[j][0]]["s"] - words[sents[i][-1]]["e"] > window:
                break
            a, b = toks[i], toks[j]
            if len(a) >= 3 and len(b) >= 3 and similar(a, b) >= min_sim:
                uf.union(i, j)
                why[(i, j)] = "retake"
            elif is_false_start(a, b):
                uf.union(i, j)
                why[(i, j)] = "false start"
    groups = {}
    for i in range(len(sents)):
        groups.setdefault(uf.find(i), []).append(i)
    out = []
    for members in groups.values():
        if len(members) < 2:
            continue
        members.sort()
        complete = [m for m in members if END.search(words[sents[m][-1]]["w"].strip())
                    and len(toks[m]) >= 0.8 * max(len(toks[x]) for x in members)]
        keep = (complete or members)[-1]
        longest = max(len(toks[x]) for x in members)
        full = [m for m in members if len(toks[m]) >= 3 and len(toks[m]) >= 0.8 * longest]
        f = [facts(words, sents[m]) for m in full]
        # an abandoned start only said the opening words: compare it with the same opening of the kept take
        f_pairs = [(facts(words, sents[m]), facts(words, sents[keep][:len(sents[m])]))
                   for m in members if m not in full and len(toks[m]) >= 2]
        differs = sorted({k for k in ("numbers", "negation", "names")
                          for x, y in [(x, y) for x in f for y in f] + f_pairs if x[k] != y[k]})
        takes = [{"sentence": m, "start": round(words[sents[m][0]]["s"], 3), "end": round(words[sents[m][-1]]["e"], 3),
                  "text": " ".join(words[i]["w"] for i in sents[m]),
                  "kind": "keep" if m == keep else next((why[(a, b)] for (a, b) in why if b == m or a == m), "retake")}
                 for m in members]
        # the cut runs from an earlier take's first word to the next take's first word (pauses go with it)
        cuts = []
        if not differs:
            for k, m in enumerate(members):
                if m == keep:
                    continue
                nxt = members[k + 1] if k + 1 < len(members) else None
                end = words[sents[nxt][0]]["s"] if nxt is not None and nxt <= keep else words[sents[m][-1]]["e"]
                cuts.append([round(words[sents[m][0]]["s"], 3), round(end, 3)])
        out.append({"takes": takes, "keep": members.index(keep), "differs": differs, "cut": cuts})
    out.sort(key=lambda g: g["takes"][0]["start"])
    return out


def subtract(a, b, cuts, min_len=0.2):
    """[a, b) minus the cut intervals, pieces shorter than min_len dropped."""
    pieces, cur = [], a
    for c0, c1 in sorted(cuts):
        if c1 <= cur or c0 >= b:
            continue
        if c0 > cur:
            pieces.append((cur, c0))
        cur = max(cur, c1)
    if cur < b:
        pieces.append((cur, b))
    return [(x, y) for x, y in pieces if y - x >= min_len]


def apply_cuts(edl, cuts, source):
    segs, n = [], 0
    for seg in edl.get("segments", []):
        src = seg.get("src") or edl.get("source")
        if not src or Path(src).resolve() != Path(source).resolve() or "start" not in seg or seg.get("mute"):
            segs.append(seg)
            continue
        parts = subtract(float(seg["start"]), float(seg["end"]), cuts)
        if parts != [(float(seg["start"]), float(seg["end"]))]:
            n += 1
        for k, (x, y) in enumerate(parts):
            s = dict(seg, start=round(x, 3), end=round(y, 3))
            s.pop("words", None)
            if k:
                s.pop("transition_in", None)
            segs.append(s)
    return dict(edl, segments=segs), n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript")
    ap.add_argument("--window", type=float, default=45.0, help="look this many seconds ahead for a retake")
    ap.add_argument("--min-sim", type=float, default=0.6, help="word-sequence similarity that counts as the same line")
    ap.add_argument("--apply", metavar="EDL", help="cut the earlier takes out of this EDL")
    ap.add_argument("--source", help="the recording the transcript is of (default: the EDL's source)")
    ap.add_argument("-o", "--out", help="new EDL (with --apply) or the retakes report (default work/retakes.json)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    t = load_json(a.transcript)
    words = t.get("words") or die("transcript has no words (run vs transcribe)")
    groups = find_groups(words, a.window, a.min_sim)
    if a.apply:
        edl = load_json(a.apply)
        source = a.source or edl.get("source") or die("--source is required: the EDL has no top-level source")
        cuts = [c for g in groups for c in g["cut"]]
        new, n = apply_cuts(edl, cuts, source)
        out = a.out or die("-o <new edl> is required with --apply")
        save_json(out, new)
        held = sum(1 for g in groups if g["differs"])
        print(f"{len(cuts)} earlier take(s) cut from {n} segment(s) -> {out}"
              + (f"; {held} group(s) held back: the takes differ (see vs retakes {a.transcript})" if held else ""))
        return
    report = {"transcript": a.transcript, "groups": groups}
    out = a.out or str(Path(a.transcript).with_name("retakes.json"))
    save_json(out, report)
    if a.json:
        print(json.dumps(report, indent=1))
        return
    if not groups:
        print("no retakes found")
    for k, g in enumerate(groups, 1):
        flag = f"  DIFFERS ({', '.join(g['differs'])}): check by ear, not cut" if g["differs"] else ""
        print(f"group {k}{flag}")
        for i, tk in enumerate(g["takes"]):
            mark = "KEEP" if i == g["keep"] else "cut " if not g["differs"] else "?   "
            print(f"  {mark} {fmt_ts(tk['start'])}-{fmt_ts(tk['end'])}  {tk['text'][:90]}")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
