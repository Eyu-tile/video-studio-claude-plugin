#!/usr/bin/env python3
"""B-roll that explains what is being said: rank the project's clips for every b-roll shot by the
words spoken over it, using the library index (vs library index / describe).

  vs broll suggest work/edl.json --project P --transcript work/tx_draft.json [-n 3] [--all]
        [--changes work/broll_changes.json] [--min-gain 0.5]

For each b-roll shot (a muted segment; --all for every shot) it reads the words in that shot's window
of the transcript (transcribe the draft or final, so times are output times), scores every indexed clip
(BM25 over description, tags, file name, folder and download title), and prints the current clip's
score next to the best alternatives with the words they matched. Clips too short for the shot (even
slowed to 0.75x) are skipped; clips already used elsewhere in the edit rank lower.

--changes writes the clear improvements (best alternative beats the current clip by --min-gain) as a
change list for `vs timeline apply <edl> <changes> -o <new edl>`, so swaps keep each shot's length and
the voice stays in sync. Results also go to work/broll_suggest.json.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, save_json, timeline  # noqa: E402
import library  # noqa: E402
import present  # noqa: E402


def words_in(words, a, b):
    key = next((k for k in ("w", "word", "text") if words and k in words[0]), "w")
    return [w[key].strip() for w in words if a <= (float(w["s"]) + float(w["e"])) / 2 < b]


def slots(edl, words, every):
    out = []
    for it in timeline(edl):
        if not it["first"]:
            continue
        seg = it["seg"]
        if not every and not seg.get("mute"):
            continue
        a, b = it["out_start"], max(it["out_end"], it["out_start"])
        # a little context on both sides: a cut often lands mid-phrase
        said = words_in(words, a, b)
        ctx = words_in(words, a - 0.8, b + 0.8)
        out.append({"seg": it["index"], "t": round(a, 3), "d": round(b - a, 3), "src": seg["src"],
                    "said": " ".join(said), "query": library.tokens(" ".join(said)) * 2 + library.tokens(" ".join(ctx))})
    return out


def rank(slot, ranker, used_elsewhere, proj, ws, n):
    need = slot["d"]
    cur_ref = library.ref_of(Path(slot["src"]), proj, ws)
    rows, current = [], None
    for score, c, hit in ranker.score(slot["query"]):
        is_cur = c["ref"] == cur_ref
        if c["kind"] == "video" and c["dur"] < need * 0.75 and not is_cur:
            continue
        adj = score * (0.7 if c["ref"] in used_elsewhere and not is_cur else 1.0)
        row = {"name": c["name"], "ref": c["ref"], "kind": c["kind"], "dur": c["dur"], "score": round(adj, 3),
               "matched": hit, "desc": c.get("desc", "")}
        if is_cur:
            current = row
        else:
            rows.append(row)
    rows.sort(key=lambda r: -r["score"])
    return current, [r for r in rows if r["score"] > 0][:n]


def cmd_suggest(a):
    ws = present.workspace()
    proj = library.project_dir(a.project)
    clips = library.load_index(proj)["clips"]
    if not clips:
        die(f"empty index: vs library index --project {a.project}")
    undescribed = sum(1 for c in clips if not c.get("desc"))
    edl = load_json(a.edl)
    tx = load_json(a.transcript)
    words = tx.get("words", tx if isinstance(tx, list) else [])
    if not words:
        die(f"{a.transcript} has no words (vs transcribe out/draft.mp4 -o work/tx_draft)")
    ranker = library.Ranker(clips)
    used = [library.ref_of(Path(s["src"]), proj, ws) for s in edl["segments"]]
    results, changes = [], []
    picked = {}   # ref -> where its unused part starts, for clips this change list already puts in another shot
    for sl in slots(edl, words, a.all):
        elsewhere = {u for i, u in enumerate(used) if i != sl["seg"]} | set(picked)
        current, best = rank(sl, ranker, elsewhere, proj, ws, a.n)
        r = {**{k: sl[k] for k in ("seg", "t", "d", "said")}, "current": current or {"name": Path(sl["src"]).stem, "score": 0.0,
             "matched": [], "note": "not in the index"}, "suggestions": best}
        results.append(r)
        cs = r["current"]["score"]
        # a clip this list already used elsewhere continues after that use; one with nothing fresh left is skipped
        fresh = [x for x in best if x["ref"] not in picked
                 or (x["kind"] == "video" and x["dur"] - picked[x["ref"]] >= sl["d"])]
        if fresh and fresh[0]["score"] - cs >= a.min_gain:
            b = fresh[0]
            start = picked.get(b["ref"], 0.0)
            picked[b["ref"]] = round(start + sl["d"], 3)
            changes.append({"action": "replace", "seg": sl["seg"], "src": b["ref"], "src_name": b["name"], "in": start,
                            "why": f"says '{sl['said'][:60]}': {b['name']} matches {', '.join(b['matched'])} "
                                   f"(score {b['score']:.2f} vs {cs:.2f})", "created": len(changes)})
    out = proj / "work" / "broll_suggest.json"
    save_json(out, {"edl": str(a.edl), "slots": results})
    for r in results:
        c = r["current"]
        flag = "  <- weak" if c["score"] < 0.5 else ""
        print(f"shot {r['seg'] + 1:>2} @ {r['t']:6.2f}s ({r['d']:.1f}s) \"{r['said'][:70]}\"")
        print(f"     now   {c['name']:<26} {c['score']:5.2f}  [{', '.join(c['matched'])}]{flag}")
        for b in r["suggestions"]:
            print(f"     try   {b['name']:<26} {b['score']:5.2f}  [{', '.join(b['matched'])}]  {b['desc'][:60]}")
    print(f"\n{len(results)} b-roll shot(s); details -> {out}")
    if undescribed:
        print(f"note: {undescribed} of {len(clips)} clips have no description yet, so they match on file names only "
              f"(vs library todo --project {a.project})")
    if a.changes:
        save_json(a.changes, changes)
        print(f"{len(changes)} clear improvement(s) -> {a.changes}; apply: vs timeline apply {a.edl} {a.changes} -o <new edl> --project {a.project}")


def main():
    ap = argparse.ArgumentParser(prog="vs broll", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("suggest")
    s.add_argument("edl")
    s.add_argument("--project", required=True)
    s.add_argument("--transcript", required=True, help="words in output time (transcribe the draft or final)")
    s.add_argument("-n", type=int, default=3)
    s.add_argument("--all", action="store_true", help="every shot, not only muted b-roll")
    s.add_argument("--changes", help="write the clear improvements as a vs timeline apply change list")
    s.add_argument("--min-gain", type=float, default=0.5)
    a = ap.parse_args()
    cmd_suggest(a)


if __name__ == "__main__":
    main()
