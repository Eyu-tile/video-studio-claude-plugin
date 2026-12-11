"""End-to-end tests for `vs timeline` (make / apply / link) on synthetic media (needs ffmpeg).

Two hooks of one ad share a two-shot body; the page must show one tab per hook, find the shared
body, and `apply` must route a body change into every hook and a hook change into one hook only.

Run: python3 -m unittest tests.test_timeline -v
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"
FPS = 25


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


def clip(path, color, dur=4, tone=440):
    ff("-f", "lavfi", "-i", f"color=c={color}:s=180x320:r={FPS}:d={dur}", "-f", "lavfi", "-i",
       f"sine=f={tone}:d={dur}:r=48000", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path)


def seg_len(s):
    return (s["end"] - s["start"]) / (s.get("speed") or 1)


class TimelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-tl-"))
        cls.ws = cls.tmp / "video-studio"
        cls.proj = cls.ws / "projects" / "ad1"
        raw = cls.proj / "raw"
        raw.mkdir(parents=True)
        (cls.proj / "work").mkdir()
        (cls.proj / "out").mkdir()
        for name, color, tone in (("hook_a", "red", 300), ("hook_b", "blue", 500), ("body_1", "green", 440),
                                  ("body_2", "yellow", 660), ("spare", "purple", 880)):
            clip(raw / f"{name}.mp4", color, tone=tone)
        body = [{"src": str(raw / "body_1.mp4"), "start": 0.0, "end": 1.5, "mute": True},
                {"src": str(raw / "body_2.mp4"), "start": 0.0, "end": 1.5, "mute": True}]
        cls.edl = {}
        for h, hook in (("h1", "hook_a"), ("h2", "hook_b")):
            e = {"segments": [{"src": str(raw / f"{hook}.mp4"), "start": 0.0, "end": 1.0, "mute": False}] + body}
            p = cls.proj / "work" / f"ad_{h}.edl.json"
            p.write_text(json.dumps(e))
            cls.edl[h] = p
            # stand-in "final": any playable video of the ad's length
            clip(cls.proj / "out" / f"ad_{h}.mp4", "gray", dur=4)
        cls.env = {**os.environ, "VS_WORKSPACE": str(cls.ws)}
        cls.out = cls.proj / "out" / "timeline" / "v1"
        cls.vs("timeline", "make", "--project", "ad1", "--version", "v1", "--title", "Ad 1",
               "--hook", "H1", cls.edl["h1"], cls.proj / "out" / "ad_h1.mp4",
               "--hook", "H2", cls.edl["h2"], cls.proj / "out" / "ad_h2.mp4")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def vs(cls, *args, ok=True):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=cls.env)
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def config(self):
        page = (self.out / "index.html").read_text()
        m = re.search(r'<script id="vs-config" type="application/json">(.*?)</script>', page, re.S)
        return json.loads(m.group(1))

    def test_page_files_and_publish_manifest(self):
        for name in ("index.html", "local.html", "shots.jpg", "bin.jpg", "video_h1.mp4", "video_h2.mp4", "publish.json"):
            self.assertTrue((self.out / name).exists(), name)
        page = (self.out / "index.html").read_text()
        self.assertNotIn("__CONFIG__", page)
        self.assertNotIn("__TITLE__", page)
        pub = json.loads((self.out / "publish.json").read_text())
        self.assertEqual(set(pub["capabilities"]), {"db", "user", "downloads"})
        self.assertIn("video_h2.mp4", pub["files"])
        self.assertEqual([v["name"] for v in pub["config"]["variants"]], ["H1", "H2"])

    def test_one_tab_per_hook_and_shared_body(self):
        cfg = self.config()
        self.assertEqual([v["name"] for v in cfg["variants"]], ["H1", "H2"])
        self.assertEqual(cfg["bodyShots"], 2)
        self.assertEqual(cfg["aspect"], [9, 16])
        for v in cfg["variants"]:
            self.assertIsNone(v["shots"][0]["body"])           # the hook shot
            self.assertEqual([s["body"] for s in v["shots"][1:]], [2, 1])
            self.assertAlmostEqual(v["hookEnd"], 1.0, places=2)
        used = {b["name"] for b in cfg["bin"] if b["used"]}
        self.assertTrue({"hook_a", "hook_b", "body_1", "body_2"} <= used)
        self.assertIn("spare", {b["name"] for b in cfg["bin"] if not b["used"]})

    def test_apply_routes_body_and_hook_changes(self):
        changes = [
            {"action": "replace", "variant": "H1", "scope": "body", "body": 2, "seg": 1,
             "src": "raw/spare.mp4", "src_name": "spare", "in": 0.5, "created": 1},
            {"action": "replace", "variant": "H2", "scope": "hook", "seg": 0,
             "src": "raw/spare.mp4", "src_name": "spare", "in": 0, "created": 2},
            {"action": "note", "variant": "H1", "scope": "body", "body": 1, "seg": 2, "text": "too dark", "created": 3},
        ]
        cj = self.tmp / "changes.json"
        cj.write_text(json.dumps(changes))
        r = self.vs("timeline", "apply", self.out, cj, "--project", "ad1", "--suffix", "v2")
        self.assertIn("too dark", r.stdout)
        h1 = json.loads((self.proj / "work" / "ad_h1_v2.edl.json").read_text())["segments"]
        h2 = json.loads((self.proj / "work" / "ad_h2_v2.edl.json").read_text())["segments"]
        self.assertTrue(h1[1]["src"].endswith("spare.mp4") and h2[1]["src"].endswith("spare.mp4"))  # body: both
        self.assertTrue(h1[0]["src"].endswith("hook_a.mp4"))                                    # hook: H2 only
        self.assertTrue(h2[0]["src"].endswith("spare.mp4"))
        self.assertAlmostEqual(seg_len(h1[1]), 1.5, places=2)                                   # length kept
        self.assertIn("talking shot", r.stdout)                                                 # H2 hook warned

    def test_removing_broll_under_voice_never_ripples(self):
        cj = self.tmp / "remove.json"
        cj.write_text(json.dumps([{"action": "remove", "variant": "H1", "scope": "body", "body": 1, "seg": 2}]))
        out = self.tmp / "removed.edl.json"
        self.vs("timeline", "apply", self.edl["h1"], cj, "-o", out, "--project", "ad1")
        before = json.loads(self.edl["h1"].read_text())["segments"]
        after = json.loads(out.read_text())["segments"]
        self.assertAlmostEqual(sum(map(seg_len, after)), sum(map(seg_len, before)), places=2)

    def test_swap_text_music_and_preview(self):
        music = self.proj / "raw" / "bed.wav"
        ff("-f", "lavfi", "-i", "sine=f=220:d=6", music)
        e = json.loads(self.edl["h1"].read_text())
        e["texts"] = [{"text": "Old title", "start": 1.2, "end": 2.0}]
        e["music"] = {"file": str(self.proj / "raw" / "spare.mp4"), "gain_db": -22, "duck": True}
        edl = self.proj / "work" / "ad_h1_rich.edl.json"
        edl.write_text(json.dumps(e))
        changes = [
            {"action": "swap", "variant": "H1", "scope": "body", "body": 2, "with_body": 1, "seg": 1, "created": 1},
            {"action": "text", "variant": "H1", "scope": "all", "old": "Old title", "text": "New title", "created": 2},
            {"action": "music", "variant": "H1", "scope": "all", "src": "raw/bed.wav", "src_name": "bed", "created": 3}]
        cj = self.tmp / "rich.json"
        cj.write_text(json.dumps(changes))
        out = self.tmp / "rich_out.json"
        r = self.vs("timeline", "apply", edl, cj, "-o", out, "--project", "ad1")
        self.assertIn("swapped", r.stdout)
        got = json.loads(out.read_text())
        self.assertEqual([Path(s["src"]).stem for s in got["segments"]], ["hook_a", "body_2", "body_1"])
        self.assertEqual([seg_len(s) for s in got["segments"]], [seg_len(s) for s in e["segments"]])   # lengths kept
        self.assertEqual(got["texts"][0]["text"], "New title")
        self.assertEqual((Path(got["music"]["file"]).name, got["music"]["gain_db"]), ("bed.wav", -22))
        self.assertIn("vs music fit", r.stdout)
        # the bin lists sound files (no thumbnail) so music can be dropped on M1
        self.vs("timeline", "make", edl, "--video", self.proj / "out" / "ad_h1.mp4", "--project", "ad1", "--version", "rich")
        page = (self.proj / "out" / "timeline" / "rich" / "index.html").read_text()
        cfg = json.loads(re.search(r'<script id="vs-config" type="application/json">(.*?)</script>', page, re.S).group(1))
        snd = [b for b in cfg["bin"] if b["kind"] == "audio"]
        self.assertTrue(snd and all(b["thumb"] is None for b in snd))
        self.assertEqual([t for t in cfg["variants"][0]["tracks"] if t["kind"] == "text"][0]["items"][0]["text"], "Old title")
        # the page itself: swap, text edit and music drop recorded in a real browser
        if shutil.which("node") and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0:
            chk = subprocess.run(["node", str(Path(__file__).with_name("timeline_page_check.js")),
                                  str(self.proj / "out" / "timeline" / "rich")], capture_output=True, text=True)
            self.assertEqual(chk.returncode, 0, chk.stdout + chk.stderr)
            rec = json.loads(chk.stdout)["changes"]
            sw = next(c for c in rec if c["action"] == "swap")
            self.assertEqual((sw["seg"], sw["with"]), (2, 1))
            self.assertEqual(next(c for c in rec if c["action"] == "text")["old"], "Old title")
            self.assertEqual(next(c for c in rec if c["action"] == "music")["src_name"], "bed")
        # quick preview of the changes
        pv = self.vs("timeline", "preview", self.proj / "out" / "timeline" / "rich", cj, "--project", "ad1")
        self.assertIn("preview of", pv.stdout)
        self.assertTrue((self.proj / "out" / "timeline" / "rich" / "preview_edit.mp4").exists())

    def test_stills_music_offset_and_same_music(self):
        card = self.proj / "raw" / "card.png"
        ff("-f", "lavfi", "-i", "color=c=white:s=180x320", "-frames:v", "1", card)
        music = self.proj / "raw" / "song.wav"
        ff("-f", "lavfi", "-i", "sine=f=330:d=8", music)
        e = json.loads(self.edl["h1"].read_text())
        e["segments"].append({"src": str(card), "end": 1.0})          # a still: no "start"
        e["music"] = {"file": str(music), "start": 1.6, "gain_db": -6}  # start = offset into the song
        edl = self.proj / "work" / "ad_still.edl.json"
        edl.write_text(json.dumps(e))
        self.vs("timeline", "make", edl, "--video", self.proj / "out" / "ad_h1.mp4", "--project", "ad1", "--version", "still")
        page = (self.proj / "out" / "timeline" / "still" / "index.html").read_text()
        cfg = json.loads(re.search(r'<script id="vs-config" type="application/json">(.*?)</script>', page, re.S).group(1))
        m1 = [t for t in cfg["variants"][0]["tracks"] if t["kind"] == "music"][0]["items"][0]
        self.assertEqual(m1["t"], 0)
        self.assertIn("song", {b["name"] for b in cfg["bin"]})
        cj = self.tmp / "same_music.json"
        cj.write_text(json.dumps([{"action": "music", "src": "raw/song.wav", "src_name": "song", "created": 1}]))
        r = self.vs("timeline", "apply", edl, cj, "-o", self.tmp / "same_music_out.json", "--project", "ad1")
        self.assertIn("already the music", r.stdout)
        self.assertNotIn("vs music fit", r.stdout)

    def test_relative_edl_paths_from_outside_the_project(self):
        # EDLs written in the project folder say "raw/x.mp4"; the brand session runs vs from the brand folder
        proj = self.ws / "projects" / "relad"
        for d in ("raw", "work", "out"):
            (proj / d).mkdir(parents=True, exist_ok=True)
        for name in ("hook_a", "body_1", "body_2", "spare"):
            shutil.copy(self.proj / "raw" / f"{name}.mp4", proj / "raw")
        shutil.copy(self.proj / "out" / "ad_h1.mp4", proj / "out")
        edl = {"segments": [{"src": "raw/hook_a.mp4", "start": 0.0, "end": 1.0},
                            {"src": "raw/body_1.mp4", "start": 0.5, "end": 2.0, "mute": True},
                            {"src": "raw/body_2.mp4", "start": 0.5, "end": 2.0, "mute": True}]}
        (proj / "work" / "ad.edl.json").write_text(json.dumps(edl))
        out = proj / "out" / "timeline" / "v1"
        self.assertNotEqual(Path.cwd().resolve(), proj.resolve())
        self.vs("timeline", "make", "--project", "relad", "--version", "v1", "--hook", "H1",
                proj / "work" / "ad.edl.json", proj / "out" / "ad_h1.mp4")
        page = (out / "index.html").read_text()
        cfg = json.loads(re.search(r'<script id="vs-config" type="application/json">(.*?)</script>', page, re.S).group(1))
        self.assertEqual([x["ref"] for x in cfg["variants"][0]["shots"]],
                         ["raw/hook_a.mp4", "raw/body_1.mp4", "raw/body_2.mp4"])
        self.assertEqual({b["name"] for b in cfg["bin"] if b["used"]}, {"hook_a", "body_1", "body_2"})
        cj = self.tmp / "relswap.json"
        cj.write_text(json.dumps([{"action": "swap", "variant": "H1", "seg": 2, "with": 1, "created": 1},
                                  {"action": "trim", "variant": "H1", "seg": 0, "in": 0.5, "created": 2}]))
        r = self.vs("timeline", "apply", out, cj, "--project", "relad", "--suffix", "v2")
        segs = json.loads((proj / "work" / "ad_v2.edl.json").read_text())["segments"]
        for sg in segs:
            self.assertTrue(Path(sg["src"]).exists() or (proj / sg["src"]).exists(), sg["src"])
        self.assertEqual(segs[0]["start"], 0.5, r.stdout)
        self.vs("timeline", "preview", out, cj, "--project", "relad")
        self.assertTrue((out / "preview_h1.mp4").exists())

    def test_link_and_bad_input(self):
        self.vs("timeline", "link", self.out, "https://claude.ai/artifact/example")
        self.assertEqual(json.loads((self.out / "publish.json").read_text())["url"], "https://claude.ai/artifact/example")
        bad = self.vs("timeline", "make", self.edl["h1"], "--video", self.proj / "out" / "ad_h1.mp4",
                      "--project", "ad1", "--aspect", "tall", ok=False)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("--aspect", bad.stderr)
        missing = self.vs("timeline", "make", "--project", "nope", "--hook", "H1", self.edl["h1"],
                          self.proj / "out" / "ad_h1.mp4", ok=False)
        self.assertNotEqual(missing.returncode, 0)


if __name__ == "__main__":
    unittest.main()
