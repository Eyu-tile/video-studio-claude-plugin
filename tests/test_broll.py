"""`vs library` (index, todo, describe, search) and `vs broll suggest` on synthetic media (needs ffmpeg).

An edit has three b-roll shots with the wrong clips; the transcript says what each shot should show.
After the clips are described, `vs broll suggest` must put the right clip first for every shot, skip a
clip that is too short, and write swaps that `vs timeline apply` turns into a new EDL of the same length.

Run: python3 -m unittest tests.test_broll -v
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


def clip(path, color, dur=4.0):
    ff("-f", "lavfi", "-i", f"color=c={color}:s=180x320:r=25:d={dur}", "-f", "lavfi", "-i", f"sine=f=440:d={dur}",
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path)


def words(text, start, step=0.3):
    out, t = [], start
    for w in text.split():
        out.append({"w": w, "s": round(t, 2), "e": round(t + step * 0.9, 2)})
        t += step
    return out


class BrollTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-broll-"))
        cls.ws = cls.tmp / "video-studio"
        cls.proj = cls.ws / "projects" / "ad"
        raw = cls.proj / "raw"
        raw.mkdir(parents=True)
        (cls.proj / "work").mkdir()
        for name, color, dur in (("talk", "gray", 6), ("clinic_cryo", "white", 4), ("field_weed", "green", 4),
                                 ("bottle_macro", "orange", 4), ("kid_tears", "blue", 4), ("tiny_doctor", "red", 0.6)):
            clip(raw / f"{name}.mp4", color, dur)
        cls.env = {**os.environ, "VS_WORKSPACE": str(cls.ws)}
        # talk 0-2 s, then three 2 s b-roll shots with the WRONG clips
        cls.edl = cls.proj / "work" / "edl.json"
        cls.edl.write_text(json.dumps({"segments": [
            {"src": str(raw / "talk.mp4"), "start": 0, "end": 2},
            {"src": str(raw / "kid_tears.mp4"), "start": 0, "end": 2, "mute": True},
            {"src": str(raw / "bottle_macro.mp4"), "start": 0, "end": 2, "mute": True},
            {"src": str(raw / "field_weed.mp4"), "start": 0, "end": 2, "mute": True}]}))
        cls.tx = cls.proj / "work" / "tx.json"
        cls.tx.write_text(json.dumps({"words": words("so here is the thing", 0.1)
                                      + words("the doctor froze it at the clinic", 2.1, 0.25)
                                      + words("like pulling a weed from a field", 4.1, 0.25)
                                      + words("this oil goes on with a brush", 6.1, 0.25)}))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def vs(self, *args, ok=True):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=self.env)
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def test_1_index_todo_describe_search(self):
        out = self.vs("library", "index", "--project", "ad").stdout
        self.assertIn("6 clips", out)
        idx = json.loads((self.proj / "work" / "library" / "index.json").read_text())
        for c in idx["clips"]:
            self.assertTrue((self.proj / c["sheet"]).exists(), c["name"])
        self.assertIn("clinic_cryo", self.vs("library", "todo", "--project", "ad").stdout)
        notes = self.tmp / "notes.json"
        notes.write_text(json.dumps([
            {"name": "clinic_cryo", "desc": "a doctor freezing a wart with a cryo spray in a clinic", "tags": "doctor,freeze,clinic"},
            {"name": "field_weed", "desc": "a hand pulling a weed out of a field, roots showing", "tags": ["weed", "pull", "root"]},
            {"name": "bottle_macro", "desc": "macro of the oil bottle and its brush applicator", "tags": "bottle,oil,brush"},
            {"name": "kid_tears", "desc": "a child crying after a painful treatment", "tags": "kid,crying,pain"},
            {"name": "tiny_doctor", "desc": "a doctor in a clinic", "tags": "doctor,clinic"}]))
        self.vs("library", "describe", "--project", "ad", "--file", notes)
        self.vs("library", "describe", "talk", "--project", "ad", "--desc", "mom talking to camera", "--tags", "talk")
        top = json.loads(self.vs("library", "search", "--project", "ad", "pulling weeds", "--json").stdout)
        self.assertEqual(top[0]["name"], "field_weed")
        self.assertNotIn("talk", self.vs("library", "todo", "--project", "ad").stdout)
        # re-indexing keeps the descriptions
        self.vs("library", "index", "--project", "ad")
        idx = json.loads((self.proj / "work" / "library" / "index.json").read_text())
        self.assertTrue(all(c["desc"] for c in idx["clips"]))

    def test_2_suggest_and_apply(self):
        changes = self.tmp / "changes.json"
        self.vs("broll", "suggest", self.edl, "--project", "ad", "--transcript", self.tx, "--changes", changes)
        res = json.loads((self.proj / "work" / "broll_suggest.json").read_text())["slots"]
        self.assertEqual([r["seg"] for r in res], [1, 2, 3])                          # only the muted shots
        self.assertEqual([r["suggestions"][0]["name"] for r in res], ["clinic_cryo", "field_weed", "bottle_macro"])
        for r in res:
            self.assertNotIn("tiny_doctor", [s["name"] for s in r["suggestions"]])    # 0.6 s < 2 s shot
            self.assertGreater(r["suggestions"][0]["score"], r["current"]["score"])
        rows = json.loads(changes.read_text())
        self.assertEqual(len(rows), 3)
        new = self.tmp / "edl_v2.json"
        self.vs("timeline", "apply", self.edl, changes, "-o", new, "--project", "ad")
        segs = json.loads(new.read_text())["segments"]
        self.assertEqual([Path(s["src"]).stem for s in segs], ["talk", "clinic_cryo", "field_weed", "bottle_macro"])
        self.assertAlmostEqual(sum(s["end"] - s["start"] for s in segs), 8.0, places=2)

    def test_4_swaps_do_not_repeat_the_same_footage(self):
        raw = self.proj / "raw"
        edl = self.proj / "work" / "edl_weeds.json"
        edl.write_text(json.dumps({"segments": [
            {"src": str(raw / "kid_tears.mp4"), "start": 0, "end": 2, "mute": True},
            {"src": str(raw / "bottle_macro.mp4"), "start": 0, "end": 2, "mute": True},
            {"src": str(raw / "clinic_cryo.mp4"), "start": 0, "end": 2, "mute": True}]}))
        tx = self.tmp / "tx_weeds.json"
        tx.write_text(json.dumps({"words": words("pulling a weed from a field", 0.1, 0.3)
                                  + words("the weed root in the field", 2.1, 0.3)
                                  + words("pull every weed in the field", 4.1, 0.3)}))
        changes = self.tmp / "changes_weeds.json"
        self.vs("broll", "suggest", edl, "--project", "ad", "--transcript", tx, "--changes", changes)
        rows = json.loads(changes.read_text())
        uses = [(r["src_name"], r["in"]) for r in rows]
        self.assertEqual(uses[:2], [("field_weed", 0.0), ("field_weed", 2.0)])   # 4 s clip: two fresh 2 s parts
        self.assertEqual(len(uses), len(set(uses)))                              # never the same frames twice
        self.assertNotIn(("field_weed", 0.0), uses[2:])

    def test_3_errors(self):
        self.assertNotEqual(self.vs("library", "search", "--project", "nope", "x", ok=False).returncode, 0)
        self.assertNotEqual(self.vs("library", "describe", "x", "--project", "ad", ok=False).returncode, 0)


if __name__ == "__main__":
    unittest.main()
