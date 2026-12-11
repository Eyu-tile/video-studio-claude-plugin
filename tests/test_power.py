"""3.2 toolkit: hardware encoders, retakes, QA watch/strict/apply, caption rules, reframe, offers, tracking,
exports, edit merge, colour match and word captions (needs ffmpeg; numpy and OpenCV where noted).

Run: python3 -m unittest tests.test_power -v
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"
sys.path.insert(0, str(ROOT / "plugins" / "video-studio" / "tools"))


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-power-"))
        cls.env = {**os.environ, "VS_WORKSPACE": str(cls.tmp / "video-studio"),
                   "VS_ENCODER_CACHE": str(cls.tmp / "enc.json"), "VS_HASH_CACHE": str(cls.tmp / "h.json")}
        cls.clip = cls.tmp / "a.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=4", "-f", "lavfi", "-i", "sine=f=440:d=4", "-shortest",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", cls.clip)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def vs(self, *args, ok=True, env=None):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, cwd=self.tmp,
                           env={**self.env, **(env or {})})
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def edl(self, name, data):
        p = self.tmp / f"{name}.json"
        p.write_text(json.dumps(data))
        return p


class EncodersTest(Base):
    def test_quality_mapping(self):
        import encoders
        self.assertEqual(encoders.quality_args("h264_videotoolbox", 23)[:2], ["-q:v", "64"])
        self.assertEqual(encoders.quality_args("h264_videotoolbox", 18)[:2], ["-q:v", "72"])
        self.assertEqual(encoders.quality_args("hevc_videotoolbox", 14)[:2], ["-q:v", "82"])
        self.assertIn("-cq", encoders.quality_args("h264_nvenc", 18))

    def test_probe_listing_and_software_default(self):
        p = self.vs("encoders", "--json", env={"VS_HW_CANDIDATES": "h264_nosuch"})
        data = json.loads(p.stdout)
        self.assertFalse(data["encoders"]["h264_nosuch"]["ok"])
        self.assertIsNone(data["auto"]["h264"])

    def test_broken_hardware_encoder_falls_back_to_x264(self):
        e = self.edl("hw", {"segments": [{"src": str(self.clip), "start": 0, "end": 2}]})
        out = self.tmp / "hw.mp4"
        env = {"VS_HW_CANDIDATES": "h264_nvenc", "VS_HW_ASSUME_OK": "1", "VS_ENCODER_CACHE": str(self.tmp / "hw.json")}
        if "h264_nvenc" not in subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True,
                                              text=True).stdout:
            self.skipTest("ffmpeg without nvenc")
        if subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0 if shutil.which("nvidia-smi") else False:
            self.skipTest("a real NVIDIA GPU: nvenc would work")
        p = self.vs("render", e, "-o", out, "--hw", "on", "--since", "none", env=env)
        self.assertIn("re-encoding with software", p.stderr)
        self.assertEqual(json.loads((self.tmp / "hw.mp4.render.json").read_text())["settings"]["encoder"], "x264")
        p = self.vs("render", e, "-o", out, "--hw", "on", "--since", "none", env=env, ok=False)
        self.assertNotEqual(p.returncode, 0)   # marked broken: --hw on now refuses


class RetakesTest(Base):
    def transcript(self):
        lines = ["Welcome to the show.", "The best part is", "The best part is the price, it really is.",
                 "It costs 20 dollars today.", "It costs 30 dollars today.", "Our serum fixes dry skin fast.",
                 "Our serum fixes dry skin really fast.", "Thanks for watching."]
        words, t = [], 0.0
        for text in lines:
            for w in text.split():
                words.append({"w": w, "s": round(t, 2), "e": round(t + 0.3, 2)})
                t += 0.35
            t += 0.9
        return self.edl("tx", {"duration": t, "words": words}), t

    def test_groups_keep_last_and_hold_back_differences(self):
        tx, _ = self.transcript()
        rep = json.loads(self.vs("retakes", tx, "--json").stdout)
        g = rep["groups"]
        self.assertEqual(len(g), 3)
        self.assertEqual(g[0]["takes"][g[0]["keep"]]["text"], "The best part is the price, it really is.")
        self.assertEqual(g[1]["differs"], ["numbers"])
        self.assertEqual(g[1]["cut"], [])
        self.assertTrue(g[2]["takes"][g[2]["keep"]]["text"].endswith("really fast."))

    def test_false_start_is_compared_with_the_same_opening_only(self):
        # a false start, then the full line (with a "no" after the false start stopped) twice: the missing "no" is
        # not a difference; a false start with another number is
        lines = ["Proof that the car", "Proof that the car delivers as no other car can.",
                 "Proof that the car delivers as no other car can.", "This month we sold 20",
                 "This month we sold 30 cars in May."]
        words, t = [], 0.0
        for text in lines:
            for w in text.split():
                words.append({"w": w, "s": round(t, 2), "e": round(t + 0.3, 2)})
                t += 0.35
            t += 0.9
        g = json.loads(self.vs("retakes", self.edl("fs", {"duration": t, "words": words}), "--json").stdout)["groups"]
        self.assertEqual(len(g), 2)
        self.assertEqual(g[0]["differs"], [])
        self.assertEqual(len(g[0]["cut"]), 2)
        self.assertEqual(g[1]["differs"], ["numbers"])

    def test_apply_cuts_earlier_takes_from_the_edl(self):
        tx, dur = self.transcript()
        full = self.edl("full", {"source": str(self.clip), "segments": [{"start": 0, "end": dur}]})
        out = self.tmp / "cut.json"
        p = self.vs("retakes", tx, "--apply", full, "-o", out)
        self.assertIn("held back", p.stdout)
        segs = [(s["start"], s["end"]) for s in json.loads(out.read_text())["segments"]]
        self.assertEqual(segs, [(0.0, 2.3), (4.6, 13.95), (16.95, round(dur, 3))])


class QaTest(Base):
    def test_watch_finds_stray_and_black_frames_and_passes_clean_video(self):
        bad = self.tmp / "bad.mp4"
        c = "color=c=0x806040:s=320x240:r=25:d=1"
        ff("-f", "lavfi", "-i", c, "-f", "lavfi", "-i", "color=c=0x2040ff:s=320x240:r=25:d=0.04", "-f", "lavfi", "-i", c,
           "-f", "lavfi", "-i", "color=c=black:s=320x240:r=25:d=0.04", "-f", "lavfi", "-i", c,
           "-filter_complex", "[0][1][2][3][4]concat=n=5:v=1:a=0", "-c:v", "libx264", "-pix_fmt", "yuv420p", bad)
        p = self.vs("qa", "watch", bad, "--json", ok=False)
        self.assertEqual(p.returncode, 1)
        kinds = {(x["kind"], round(x["t"], 1)) for x in json.loads(p.stdout)}
        self.assertEqual(kinds, {("stray-frame", 1.0), ("black-frame", 2.0)})
        self.assertIn("PASS", self.vs("qa", "watch", self.clip).stdout)

    def test_strict_decode_and_one_step_loudness_fix(self):
        e = self.edl("loud", {"segments": [{"src": str(self.clip), "start": 0, "end": 3}]})
        out = self.tmp / "loud.mp4"
        self.vs("render", e, "-o", out, "--since", "none")
        p = self.vs("qa", out, "--strict", "--fix-loudness", e, "--lufs", "-14", ok=False)
        self.assertIn("PASS  strict-decode", p.stdout)
        self.assertIn("loudness-fix", p.stdout)
        self.assertIn("master_db", json.loads(e.read_text())["audio"])
        self.vs("render", e, "-o", out, "--since", "none")
        p = self.vs("qa", out, "--lufs", "-14", "--no-watch", ok=False)
        self.assertIn("PASS  loudness", p.stdout)
        broken = self.tmp / "broken.mp4"
        data = out.read_bytes()
        broken.write_bytes(data[:len(data) // 2] + bytes(4096) + data[len(data) // 2 + 4096:])
        p = self.vs("qa", broken, "--strict", "--no-watch", ok=False)
        self.assertIn("FAIL  strict-decode", p.stdout)


class HyperFramesTest(Base):
    def test_workers_flag_and_retry_with_fewer(self):
        fake = self.tmp / "fakehf.py"
        fake.write_text("import sys\na = sys.argv[1:]\nif '--help' in a:\n    print('--no-low-memory-mode'); sys.exit(0)\n"
                        "w = int(a[a.index('--workers') + 1]) if '--workers' in a else 0\n"
                        "print('ARGS', ' '.join(a))\nsys.exit(1 if w > 1 else 0)\n")
        p = self.vs("hf", "render", "-c", "x.html", env={"VS_HF_CMD": f"{sys.executable} {fake}"})
        runs = [ln for ln in p.stdout.splitlines() if ln.startswith("ARGS")]
        self.assertTrue(runs[-1].endswith("--workers 1"))
        if len(runs) > 1:
            self.assertIn("--no-low-memory-mode", runs[0])
            self.assertIn("retrying with", p.stderr)
        p = self.vs("hf", "render", "--workers", "3", env={"VS_HF_CMD": f"{sys.executable} {fake}"}, ok=False)
        self.assertEqual(p.returncode, 1)            # the person's own --workers is kept, no retry
        self.assertEqual(p.stdout.count("ARGS"), 1)


def band_level(video, t0, dur, f=1000):
    p = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(t0), "-t", str(dur), "-i", str(video), "-af",
                        f"bandpass=f={f}:width_type=q:w=8,bandpass=f={f}:width_type=q:w=8,volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(p.stderr.split("mean_volume:")[1].split("dB")[0])


class CaptionsAudioTest(Base):
    def test_caption_cards_keep_number_and_unit_together(self):
        import captions
        text = "Save 20 percent today on every single order you place now."
        words = [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate(text.split())]
        cards = [" ".join(w["w"] for w in c) for c in captions.chunk(words, 2, 42)]
        self.assertIn("20 percent", " | ".join(cards))
        self.assertFalse(any(c.endswith("20") for c in cards))
        self.assertAlmostEqual(captions.text_units("\u4f60\u597d"), 5.2)

    def test_lower_third_sits_above_burned_in_captions(self):
        # with a platform preset both used to be pushed to the same safe-zone line: the name sat on the captions
        words = [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate("one two three four".split())]
        tx = self.edl("lt_tx", {"source": str(self.clip), "words": words})
        e = self.edl("lt_edl", {"source": str(self.clip), "segments": [{"start": 0, "end": 2}],
                                "texts": [{"text": "Jane Doe", "start": 0, "end": 2, "pos": "lower-third"}]})
        self.vs("captions", tx, e, "-o", self.tmp / "lt_caps", "--style", "bold-pop", "--preset", "reels")
        self.vs("render", e, "-o", self.tmp / "lt.mp4", "--preset", "reels", "--preview", "--captions",
                self.tmp / "lt_caps.ass", "--since", "none")

        def style(path, name):
            line = next(x for x in path.read_text().splitlines() if x.startswith(f"Style: {name},"))
            f = line.split(",")
            return float(f[2]), float(f[21]), float(next(x for x in path.read_text().splitlines()
                                                          if x.startswith("PlayResY:")).split(":")[1])
        size, mv, h = style(self.tmp / "lt_caps.ass", "Cap")
        _, tmv, th = style(self.tmp / "lt.texts.ass", "T0")
        self.assertGreater(tmv / th, (mv + 2 * size) / h)

    def test_cjk_captions_have_no_spaces_between_words(self):
        # Whisper gives Chinese/Japanese words without spaces; a caption must not put "\u6211 \u4eec \u53bb" on screen
        toks = ["\u6211\u4eec", "\u4eca\u5929", "\u4e70\u4e86", "iPhone", "15", "\u3002", "Ok", "go"]
        words = [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate(toks)]
        tx = self.edl("zh_tx", {"source": str(self.clip), "words": words})
        e = self.edl("zh_edl", {"source": str(self.clip), "segments": [{"start": 0, "end": 3}]})
        for style in ("clean", "bold-pop", "karaoke", "highlight", "rise"):
            self.vs("captions", tx, e, "-o", self.tmp / f"zh_{style}", "--style", style, "--max-words", "8")
        srt = (self.tmp / "zh_clean.srt").read_text()
        self.assertIn("\u6211\u4eec\u4eca\u5929\u4e70\u4e86iPhone 15\u3002Ok go", srt)
        ass = (self.tmp / "zh_rise.ass").read_text()
        self.assertNotIn("}\u6211\u4eec {", ass)
        self.assertIn("}iPhone {", ass)

    def test_word_ducking_dips_music_only_while_words_are_spoken(self):
        v = self.tmp / "v.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=4", "-f", "lavfi", "-i",
           "aevalsrc='if(between(t,1,2),0.3*sin(2*PI*300*t),0)':d=4:s=48000", "-shortest", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "aac", v)
        m = self.tmp / "m.wav"
        ff("-f", "lavfi", "-i", "sine=f=1000:d=4:sample_rate=48000", m)
        tx = self.edl("vtx", {"source": str(v), "duration": 4, "words": [{"w": "hello", "s": 1.0, "e": 1.4},
                                                                          {"w": "there.", "s": 1.5, "e": 2.0}]})
        e = self.edl("duck", {"source": str(v), "segments": [{"start": 0, "end": 4}],
                              "music": {"file": str(m), "gain_db": -6,
                                        "duck": {"mode": "words", "transcript": str(tx), "depth": -18}}})
        out = self.tmp / "duck.mp4"
        self.vs("render", e, "-o", out, "--since", "none", "--no-loudnorm")
        before, during, after = band_level(out, 0.4, 0.4), band_level(out, 1.2, 0.6), band_level(out, 2.6, 0.3)
        self.assertLess(during, before - 14)
        self.assertLess(during, after - 14)
        self.assertLess(abs(before - after), 3)


class ReframeTest(Base):
    def test_frames_the_speaker_and_splits_when_both_talk(self):
        pod = self.tmp / "pod.mp4"
        mouth = "drawbox=x={x}:y=350:w=110:h=60:color=black:t=fill:enable='{when}*eq(mod(n\\,2)\\,0)'"
        vf = ",".join(["drawbox=x=192:y=216:w=192:h=216:color=0xd0a080:t=fill",
                       "drawbox=x=896:y=216:w=192:h=216:color=0xd0a080:t=fill",
                       mouth.format(x=230, when="(lt(t\\,3)+gte(t\\,6))"), mouth.format(x=934, when="gte(t\\,3)")])
        ff("-f", "lavfi", "-i", "color=c=gray:s=1280x720:r=25:d=8", "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", pod)
        faces = self.edl("faces", {str(pod): [[i / 8, 0.15, 0.3, 0.15, 0.3] for i in range(64)] +
                                             [[i / 8, 0.70, 0.3, 0.15, 0.3] for i in range(64)]})
        e = self.edl("pod", {"source": str(pod), "segments": [{"start": 0, "end": 8}]})
        out = self.tmp / "podv.json"
        self.vs("reframe", e, "--faces", faces, "-o", out)
        segs = json.loads(out.read_text())["segments"]
        self.assertEqual([(s["start"], s["end"]) for s in segs], [(0.0, 3.0), (3.0, 6.0), (6.0, 8.0)])
        self.assertLess(segs[0]["focus"][0], 0.3)
        self.assertGreater(segs[1]["focus"][0], 0.7)
        self.assertEqual(len(segs[2]["split"]), 2)
        video = self.tmp / "podv.mp4"
        self.vs("render", out, "-o", video, "--aspect", "9:16", "--since", "none")
        self.assertEqual(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=height",
                                                    "-of", "json", str(video)], capture_output=True,
                                                   text=True).stdout)["streams"][0]["height"], 1920)


class OfferTest(Base):
    def test_facts_are_derived_and_cards_replace_themselves(self):
        spec = self.edl("offer", {"currency": "$", "price": 49, "discount_pct": 30, "code": "GLOW30",
                                  "ends": "2026-12-12", "url": "example.com",
                                  "cards": [{"type": "price-drop", "at": 0.2, "dur": 1.4},
                                            {"type": "countdown", "at": 1.6, "dur": 0.6},
                                            {"type": "end-card", "dur": 1.0}]})
        f = json.loads(self.vs("offer", "check", spec, "--today", "2026-12-08").stdout)
        self.assertEqual((f["sale_text"], f["saving_text"], f["countdown_text"]), ("$34.30", "$14.70", "Ends in 4 days"))
        e = self.edl("oe", {"segments": [{"src": str(self.clip), "start": 0, "end": 3}],
                            "texts": [{"text": "Mine", "start": 0, "end": 1}]})
        out = self.tmp / "oe2.json"
        self.vs("offer", "apply", spec, e, "-o", out, "--today", "2026-12-08")
        self.vs("offer", "apply", spec, out, "-o", out, "--today", "2026-12-08")
        texts = json.loads(out.read_text())["texts"]
        self.assertEqual(sum(1 for t in texts if t.get("source") == "offer"), 4)
        self.assertIn("Mine", [t["text"] for t in texts])
        self.assertIn("Now $34.30  -30%", [t["text"] for t in texts])
        self.assertEqual(texts[-1]["end"], 3.0)
        self.vs("render", out, "-o", self.tmp / "oe.mp4", "--since", "none")

    def test_inconsistent_spec_is_refused(self):
        bad = self.edl("bad", {"price": 49, "discount_pct": 30, "sale_price": 40, "cards": [{"type": "code"}]})
        p = self.vs("offer", "check", bad, ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("18.4% off", p.stderr)
        self.assertIn("needs \"code\"", p.stderr)

    def test_price_drop_without_discount_is_refused(self):
        spec = self.edl("nodisc", {"price": 49, "cards": [{"type": "price-drop", "at": 0}, {"type": "saving", "at": 1}]})
        p = self.vs("offer", "check", spec, ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("price-drop card needs a discount", p.stderr)
        self.assertIn("saving card needs a discount", p.stderr)

    def test_card_past_the_end_is_reported_and_bad_today_is_clear(self):
        spec = self.edl("late", {"price": 49, "discount_pct": 30, "code": "X", "cards": [{"type": "code", "at": 20}]})
        e = self.edl("short", {"segments": [{"src": str(self.clip), "start": 0, "end": 3}]})
        p = self.vs("offer", "apply", spec, e, "-o", self.tmp / "late.json")
        self.assertIn("past the end of the edit", p.stderr)
        p = self.vs("offer", "check", spec, "--today", "12/10/2026", ok=False)
        self.assertIn("use YYYY-MM-DD", p.stderr)
        self.assertNotIn("Traceback", p.stderr)


class FollowTest(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.mov = cls.tmp / "mov.mp4"
        ff("-f", "lavfi", "-i", "color=c=0x305070:s=640x360:r=25:d=3", "-f", "lavfi", "-i", "testsrc=s=40x40:r=25:d=3",
           "-filter_complex", "[0][1]overlay=x='50+t*150':y='100+t*40'", "-c:v", "libx264", "-pix_fmt", "yuv420p", cls.mov)

    def test_track_follows_the_object_both_ways(self):
        out = self.tmp / "tr.json"
        self.vs("follow", self.mov, "--box", "0.42,0.45,0.0625,0.111", "--at", "1.5", "--from", "0", "--to", "3", "-o", out)
        d = json.loads(out.read_text())
        self.assertLess(d["drift"], 0.02)
        for t, x, y, score in d["points"][::6]:
            self.assertAlmostEqual(x, (70 + t * 150) / 640, delta=0.02)
            self.assertAlmostEqual(y, (120 + t * 40) / 360, delta=0.03)
            self.assertGreater(score, 0.8)

    def test_pin_overlay_and_punch_in(self):
        dot = self.tmp / "dot.png"
        ff("-f", "lavfi", "-i", "color=c=red:s=80x80", "-frames:v", "1", dot)
        e = self.edl("fe", {"segments": [{"src": str(self.mov), "start": 0, "end": 3}],
                            "overlays": [{"file": str(dot), "start": 0.5, "end": 2.5, "w": 60}]})
        out = self.tmp / "fe2.json"
        self.vs("follow", e, "--seg", "1", "--box", "0.078,0.278,0.0625,0.111", "--at", "0", "--overlay", "0", "-o", out)
        self.vs("follow", out, "--seg", "1", "--box", "0.078,0.278,0.0625,0.111", "--at", "0", "--punch", "-o", out)
        d = json.loads(out.read_text())
        xs = d["overlays"][0]["kf"]["x"]
        self.assertAlmostEqual(xs[0][1], (70 + 0.5 * 150) - 30, delta=15)     # 640 px frame: object centre - w/2
        self.assertGreater(xs[-1][1], xs[0][1] + 200)
        self.assertIn("x", d["segments"][0]["kf"])
        self.vs("render", out, "-o", self.tmp / "fe.mp4", "--since", "none")


class ExportTest(Base):
    def test_otio_xml_and_capcut_share_frame_exact_cuts(self):
        import xml.dom.minidom
        e = self.edl("ex", {"segments": [{"src": str(self.clip), "start": 0, "end": 1.5},
                                         {"src": str(self.clip), "start": 2.0, "end": 3.3, "speed": 2.0}]})
        out = self.tmp / "exp" / "cut"
        self.vs("export", e, "-o", out, "--formats", "otio,xml,capcut")
        self.assertFalse(out.with_suffix(".edl").exists())
        o = json.loads(out.with_suffix(".otio").read_text())
        clips = o["tracks"]["children"][0]["children"]
        self.assertEqual([c["source_range"]["duration"]["value"] for c in clips], [38.0, 16.0])  # 25 fps, 1.3 s at 2x
        self.assertEqual(clips[1]["effects"][0]["time_scalar"], 2.0)
        doc = xml.dom.minidom.parse(str(out.with_suffix(".xml")))
        items = doc.getElementsByTagName("video")[0].getElementsByTagName("clipitem")
        ends = [(int(i.getElementsByTagName("start")[0].firstChild.data), int(i.getElementsByTagName("end")[0].firstChild.data))
                for i in items]
        self.assertEqual(ends[0][1], ends[1][0])          # back to back: one shared cut
        draft = json.loads((out.parent / "cut_capcut" / "draft_content.json").read_text())
        segs = draft["tracks"][0]["segments"]
        self.assertEqual(segs[0]["target_timerange"]["start"] + segs[0]["target_timerange"]["duration"],
                         segs[1]["target_timerange"]["start"])
        self.assertEqual(segs[1]["speed"], 2.0)
        self.assertTrue((out.parent / "cut_capcut" / "draft_meta_info.json").exists())

    def test_cmx_and_fcpxml_follow_speed_changes(self):
        # a 2x shot is half as long on the timeline: the clips after it must land where the render has them
        import xml.dom.minidom
        e = self.edl("exs", {"segments": [{"src": str(self.clip), "start": 0, "end": 2.0, "speed": 2.0},
                                          {"src": str(self.clip), "start": 2.0, "end": 3.0}]})
        out = self.tmp / "exs" / "cut"
        self.vs("export", e, "-o", out, "--formats", "edl,fcpxml")
        cmx = out.with_suffix(".edl").read_text().splitlines()
        ev = [x.split() for x in cmx if x[:3].isdigit()]
        self.assertEqual(ev[0][4:8], ["00:00:00:00", "00:00:02:00", "00:00:00:00", "00:00:01:00"])  # 25 fps
        self.assertEqual(ev[1][6:8], ["00:00:01:00", "00:00:02:00"])
        self.assertIn("M2   AX01", "\n".join(cmx))
        clips = xml.dom.minidom.parse(str(out.with_suffix(".fcpxml"))).getElementsByTagName("asset-clip")
        self.assertEqual(clips[0].getAttribute("duration"), "2500/2500s")
        self.assertEqual(clips[1].getAttribute("offset"), "2500/2500s")
        self.assertTrue(clips[0].getElementsByTagName("timeMap"))


class MulticamTest(Base):
    def test_a_camera_that_rolled_late_is_never_cut_before_it_starts(self):
        camb, mica, micb = self.tmp / "camB.mp4", self.tmp / "micA.wav", self.tmp / "micB.wav"
        ff("-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=3", "-f", "lavfi", "-i", "sine=f=300:d=3", "-shortest",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", camb)
        # speaker B talks first (0-2 s), speaker A after; camera B only started at 1.0 s
        ff("-f", "lavfi", "-i", "aevalsrc='if(lt(t,2),0.5*sin(2*PI*200*t),0.001*sin(2*PI*200*t))':d=4:s=16000", micb)
        ff("-f", "lavfi", "-i", "aevalsrc='if(lt(t,2),0.001*sin(2*PI*200*t),0.5*sin(2*PI*200*t))':d=4:s=16000", mica)
        sync = self.edl("mc_sync", {"files": {str(self.clip): {"offset": 0.0}, str(camb): {"offset": 1.0},
                                              str(mica): {"offset": 0.0}, str(micb): {"offset": 0.0}}})
        out = self.tmp / "mc.json"
        self.vs("multicam", "--sync", sync, "--angle", f"{self.clip}={mica}", "--angle", f"{camb}={micb}",
                "--mix", self.clip, "--end", 4, "--min-shot", 0.5, "-o", out)
        segs = json.loads(out.read_text())["segments"]
        self.assertTrue(all(s["start"] >= 0 for s in segs), segs)
        self.assertEqual(segs[0]["src"], str(self.clip))           # A covers 0-1 s while B was not rolling
        self.assertTrue(any(s["src"] == str(camb) for s in segs))   # then B, while B speaks
        self.assertEqual(self.vs("edl", "lint", out).returncode, 0)


class NewProjectTest(Base):
    def test_project_name_with_ampersand_or_slash(self):
        name = "R&D promo"
        self.vs("new", name)
        md = self.tmp / "video-studio" / "projects" / name / "project.md"
        self.assertEqual(md.read_text().splitlines()[0], f"# Project: {name}")
        # a slash would make a nested folder: refused with a usage line, nothing half-made
        p = self.vs("new", "client/ad 1", ok=False)
        self.assertEqual(p.returncode, 2)
        self.assertFalse((self.tmp / "video-studio" / "projects" / "client").exists())


class ThumbsTest(Base):
    def test_titled_thumbnail_into_a_folder(self):
        # `vs help` shows `thumbs <video> -o work/thumbs [--at 12.4 --title ...]`: a folder, not a .jpg
        self.vs("thumbs", self.clip, "-o", self.tmp / "th", "--at", "1", "--title", "Hi", "--size", "320x180")
        self.assertTrue((self.tmp / "th" / "thumb.jpg").stat().st_size > 1000)


class ConvertTest(Base):
    def test_audio_only_from_a_silent_video_says_why(self):
        mute = self.tmp / "mute.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=160x120:r=25:d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", mute)
        p = self.vs("convert", mute, "-o", self.tmp / "mute.mp3", ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no audio track", p.stderr)


class MergeTest(Base):
    def test_three_way_merge_person_wins_conflicts_and_is_undoable(self):
        d = self.tmp / "mg"
        d.mkdir(exist_ok=True)
        e = d / "edl.json"
        e.write_text(json.dumps({"source": str(self.clip), "grade": "natural",
                                 "segments": [{"start": 0, "end": 1}, {"start": 1, "end": 2}, {"start": 2, "end": 3}],
                                 "texts": [{"text": "Hi", "start": 0, "end": 1}]}))
        self.vs("edl", "ids", e)                        # v1: the version the person starts from
        person = json.loads(e.read_text())
        self.vs("edl", "set", e, "2", "zoom=1.2")        # the agent works on
        self.vs("edl", "set", e, "3", "mute=true")
        self.vs("edl", "insert", e, "--after", "3", "--src", str(self.clip), "--start", "3", "--end", "3.5")
        person["segments"][1]["zoom"] = 1.4              # same field, different value: conflict
        person["segments"][0]["end"] = 0.8               # the person trims shot 1
        del person["segments"][2]                        # and deletes the shot the agent muted
        person["texts"][0]["text"] = "Hello"
        person["grade"] = "warm"
        pf = d / "person.json"
        pf.write_text(json.dumps(person))
        p = self.vs("edl", "merge", e, "--base", "v1", "--person", pf)
        self.assertIn("2 conflict(s)", p.stdout)
        m = json.loads(e.read_text())
        self.assertEqual([(s["start"], s["end"], s.get("zoom")) for s in m["segments"]],
                         [(0, 0.8, None), (1, 2, 1.4), (3.0, 3.5, None)])   # agent's new shot kept, in place
        self.assertEqual((m["texts"][0]["text"], m["grade"]), ("Hello", "warm"))
        self.vs("edl", "undo", e)
        self.assertEqual(len(json.loads(e.read_text())["segments"]), 4)


class ColourMatchTest(Base):
    def test_lut_from_many_frames_moves_the_draft_to_the_reference_look(self):
        dull = self.tmp / "dull.mp4"
        ff("-i", self.clip, "-vf", "eq=saturation=0.4:brightness=-0.1,colorbalance=rs=0.2", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-an", dull)
        lut = self.tmp / "m.cube"
        p = self.vs("match", self.clip, dull, "--lut", lut, "--strength", "1", "-o", self.tmp / "m1.json")
        self.assertIn("colour: LUT", p.stdout)
        before = json.loads((self.tmp / "m1.json").read_text())["scores"]["look"]
        e = self.edl("lutted", {"segments": [{"src": str(dull), "start": 0, "end": 4}], "lut": str(lut)})
        fixed = self.tmp / "fixed.mp4"
        self.vs("render", e, "-o", fixed, "--since", "none")
        self.vs("match", self.clip, fixed, "-o", self.tmp / "m2.json")
        after = json.loads((self.tmp / "m2.json").read_text())["scores"]["look"]
        self.assertGreater(after, before + 20)


class WordCapsTest(Base):
    def files(self):
        words = "Find roads worth driving this weekend with friends".split()
        tx = self.edl("wtx", {"source": str(self.clip), "duration": 4,
                              "words": [{"w": w, "s": 0.2 + i * 0.4, "e": 0.55 + i * 0.4} for i, w in enumerate(words)]})
        e = self.edl("wc", {"source": str(self.clip), "segments": [{"start": 0, "end": 4}]})
        return tx, e

    def test_ass_styles_render(self):
        tx, e = self.files()
        for style in ("highlight", "rise", "glow"):
            out = self.tmp / f"wc_{style}"
            p = self.vs("wordcaps", tx, e, "-o", out, "--style", style, "--engine", "ass", "--aspect", "9:16")
            self.assertIn(f"engine: ass ({style})", p.stdout)
            ass = out.with_suffix(".ass").read_text()
            self.assertIn({"highlight": "\\bord", "rise": "\\t(", "glow": "\\blur"}[style], ass)
            self.vs("render", e, "-o", self.tmp / f"wc_{style}.mp4", "--aspect", "9:16", "--captions",
                    out.with_suffix(".ass"), "--since", "none")

    def test_fframes_engine_when_the_sidecar_is_installed(self):
        import wordcaps
        b = wordcaps.vsfx_bin()
        if not b:
            self.skipTest("vs-fx sidecar not built")
        tx, e = self.files()
        out = self.tmp / "wcff"
        self.vs("wordcaps", tx, e, "-o", out, "--engine", "fframes", "--aspect", "9:16", "--edl-out", self.tmp / "wcff.json")
        self.assertTrue(out.with_suffix(".mov").exists())
        ov = json.loads((self.tmp / "wcff.json").read_text())["overlays"][-1]
        self.assertEqual(ov["source"], "wordcaps")
        track = json.loads((self.tmp / "wcff_fx" / "captions.json").read_text())
        self.assertTrue(all(w["end"] <= nxt["start"] for c in track["cues"] for w, nxt in zip(c["words"], c["words"][1:])))


if __name__ == "__main__":
    unittest.main()
